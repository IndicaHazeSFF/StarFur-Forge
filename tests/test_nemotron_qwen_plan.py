"""Provider-free checks for the benchmark schedule, not a model evaluation."""
import unittest

from pipeline.nemotron_qwen_plan import Cell, MAIN_STAGES, MODELS, chat_messages, main_cells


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
