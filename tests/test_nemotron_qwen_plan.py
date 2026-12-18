"""Provider-free checks for the benchmark schedule, not a model evaluation."""
import unittest

from pipeline.nemotron_qwen_plan import Cell, MAIN_STAGES, MODELS, adventure_input, chat_messages, document_input, main_cells, memory_inputs
from pipeline.adventure_turn_candidates import adventure_turn_candidate_json_schema
from pipeline.adventure_turn_mutation_candidates import adventure_turn_mutation_candidate_json_schema


class BenchmarkScheduleTests(unittest.TestCase):
    def test_fixed_matrix_and_caps(self):
        cells = main_cells()
        self.assertEqual(len(cells), 76)
        self.assertEqual(len(set(cells)), 76)
        for pack in (1, 2):
            for stage, count, cap in MAIN_STAGES:
                subset = [c for c in cells if c.pack == pack and c.stage == stage]
                order = MODELS if pack == 1 else tuple(reversed(MODELS))
                self.assertEqual([c.model for c in subset],
                                 [model for model in order for _ in range(count)])
                for model in MODELS:
                    actual = [c for c in subset if c.model == model]
                    self.assertEqual([c.case for c in actual], list(range(1, count + 1)))
                    self.assertTrue(all(c.output_cap == cap for c in actual))

    def test_deterministic_and_immutable(self):
        self.assertEqual(main_cells(), main_cells())
        with self.assertRaises(AttributeError):
            main_cells()[0].case = 99

    def test_chat_prompts_are_model_independent_and_frozen(self):
        cells = [c for c in main_cells() if c.stage == "NQ1"]
        for pack in (1, 2):
            for case in range(1, 5):
                a, b = [chat_messages(c) for c in cells if c.pack == pack and c.case == case]
                self.assertEqual(a, b)
                self.assertEqual([role for role, _ in a], ["system", "user"])
                self.assertEqual(len(a), 2)
        self.assertIn("Zeta, Ash, Moss", chat_messages(cells[2])[1][1])
        self.assertIn("Pine, Birch, Elm", chat_messages(
            next(c for c in cells if c.pack == 2 and c.case == 3))[1][1])

    def test_chat_builder_rejects_non_schedule_cells(self):
        for cell in (Cell(1, "NQ2", MODELS[0], 1, 256),
                     Cell(1, "NQ1", "other", 1, 192),
                     Cell(0, "NQ1", MODELS[0], 1, 192),
                     Cell(1, "NQ1", MODELS[0], 0, 192),
                     Cell(1, "NQ1", MODELS[0], 1, 999), None):
            with self.subTest(cell=cell), self.assertRaises(ValueError):
                chat_messages(cell)

    def test_adventure_requests_are_paired_and_use_core_schemas(self):
        cells = [c for c in main_cells() if c.stage == "NQ2"]
        for pack in (1, 2):
            for case in range(1, 5):
                a, b = [adventure_input(c) for c in cells if c.pack == pack and c.case == case]
                self.assertEqual(a, b)
                messages, schema = a
                self.assertEqual([m["role"] for m in messages], ["system", "user"])
                expected = adventure_turn_candidate_json_schema if case <= 2 else adventure_turn_mutation_candidate_json_schema
                self.assertEqual(schema, expected())
                self.assertIn("engine room", messages[1]["content"])
        self.assertIn("silver compass", adventure_input(
            next(c for c in cells if c.pack == 2 and c.case == 1))[0][1]["content"])

    def test_adventure_rejects_wrong_cells_and_returns_fresh_schemas(self):
        for cell in (None, Cell(1, "NQ1", MODELS[0], 1, 192),
                     Cell(1, "NQ2", "other", 1, 256),
                     Cell(2, "NQ2", MODELS[0], 5, 256)):
            with self.subTest(cell=cell), self.assertRaises(ValueError):
                adventure_input(cell)
        cell = next(c for c in main_cells() if c.stage == "NQ2")
        schema = adventure_input(cell)[1]
        schema.clear()
        self.assertTrue(adventure_input(cell)[1])

    def test_document_fixture_hashes_and_paired_messages(self):
        cells = [c for c in main_cells() if c.stage == "NQ4"]
        expected = ("eadcb3c0773ace7bc451386923f9913c4c622c5af76c2d1ca0ee9d05cb7e1b6b",
                    "a69b85c1f420f60fe91287d89e0fa548e4543c2e031a148704da5f0c3067741d")
        for pack in (1, 2):
            for case in (1, 2):
                a, b = [document_input(c) for c in cells if c.pack == pack and c.case == case]
                self.assertEqual(a, b)
                self.assertEqual(a[0].content_hash, expected[pack - 1])
                self.assertEqual(a[1], a[0].chunks[case - 1])
                self.assertEqual(len(a[0].chunks), 2)

    def test_document_rejects_other_cells(self):
        for cell in (None, Cell(1, "NQ3", MODELS[0], 1, 192),
                     Cell(1, "NQ4", MODELS[0], 3, 1024),
                     Cell(1, "NQ4", "other", 1, 1024)):
            with self.subTest(cell=cell), self.assertRaises(ValueError):
                document_input(cell)

    def test_fictional_memory_inputs_use_fresh_rehearsal_and_counterbalanced_questions(self):
        cases = memory_inputs()
        self.assertEqual(len(cases), 6)
        for pack in (1, 2):
            then, now, empty = [item for item in cases if item.pack == pack]
            self.assertEqual(then.evidence_ids, ("backup-request", "felt-doubted"))
            self.assertEqual(now.evidence_ids,
                             ("backup-request", "appreciates-backup", "backup-saved-work"))
            self.assertEqual(empty.evidence_ids, ())
            self.assertNotIn("backup-saved-work", str(then.messages))
            self.assertNotIn("felt-doubted", str(now.messages))
            self.assertEqual(len(empty.messages), 2)
            self.assertNotIn("assistant", [role for role, _ in now.messages])
        for case in (1, 2, 3):
            first, second = [item for item in cases if item.case == case]
            self.assertEqual(first.messages[:-1], second.messages[:-1])
            self.assertNotEqual(first.messages[-1], second.messages[-1])
