"""Provider-free checks for the benchmark schedule, not a model evaluation."""
import unittest

from pipeline.nemotron_qwen_plan import MAIN_STAGES, MODELS, main_cells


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
