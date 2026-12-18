import unittest
from dataclasses import replace
from unittest.mock import patch

from pipeline.benchy_plan import build_plan
from tests.test_benchy_catalog import declaration


class PlannerTests(unittest.TestCase):
    def setUp(self):
        self.models = tuple(declaration(i) for i in (1, 2, 3))

    def test_two_model_original_main_schedule_and_blocked_replay(self):
        models = self.models[:2]
        with patch("socket.socket", side_effect=AssertionError):
            cells = build_plan(models, ("chat", "adventure", "interpretation",
                                       "document", "replay", "equal-evidence"), call_limit=76)
        self.assertEqual(76, len(cells))
        self.assertEqual(["model1"]*4 + ["model2"]*4,
                         [c.model_id for c in cells if c.pack == 1 and c.category == "chat"])
        self.assertEqual(["model2"]*4 + ["model1"]*4,
                         [c.model_id for c in cells if c.pack == 2 and c.category == "chat"])
        self.assertTrue(all(c.status == "blocked" for c in cells if c.category == "replay"))
        self.assertTrue(all(c.status == "planned" for c in cells if c.category != "replay"))

    def test_three_profiles_rotate_without_adding_any_models(self):
        cells = build_plan(self.models, ("interpretation",), call_limit=18)
        self.assertEqual(["model1", "model2", "model3"],
                         [c.model_id for c in cells if c.pack == 1 and c.case == 1])
        self.assertEqual(["model2", "model3", "model1"],
                         [c.model_id for c in cells if c.pack == 2 and c.case == 1])
        with self.assertRaises(Exception):
            cells[0].status = "approved"

    def test_original_full_matrix_order_including_diagnostics(self):
        categories = ("chat", "adventure", "interpretation", "document",
                      "replay", "equal-evidence", "document-probe", "burst")
        cells = build_plan(self.models[:2], categories, call_limit=92)
        expected = []
        for phase, modes in ((0, ("NQ1", "NQ2", "NQ3", "NQ4", "recall")),
                             (1, ("suffix", "burst"))):
            for pack in (1, 2):
                order = ("model1", "model2") if pack == 1 else ("model2", "model1")
                for mode in modes:
                    cases = {"NQ1": range(1, 5), "NQ2": range(1, 5), "NQ3": range(1, 4),
                             "NQ4": range(1, 3), "recall": range(1, 7),
                             "suffix": range(1, 3), "burst": (1, 3)}[mode]
                    for model in order:
                        expected.extend((pack, mode, model, case) for case in cases)
        self.assertEqual(expected, [(c.pack, c.mode, c.model_id, c.case) for c in cells])

    def test_limits_and_invalid_inputs_fail_closed(self):
        for categories, limit in ((("chat",), 15), (("chat", "chat"), 100),
                                  (("unknown",), 100), (["chat"], 100), (("chat",), True)):
            with self.subTest(categories=categories), self.assertRaises(ValueError):
                build_plan(self.models[:2], categories, call_limit=limit)
        with self.assertRaises(ValueError):
            build_plan((replace(self.models[0], output_limit=100),), ("chat",), call_limit=100)

    def test_missing_request_controls_are_rejected_without_host_access(self):
        model = self.models[0]
        profile = replace(model.profile, context_size=2048)
        for candidate, category in (
                (replace(model, profile=profile), "chat"),
                (replace(model, thinking_modes=("on",)), "chat"),
                (replace(model, structured=False), "adventure")):
            with self.subTest(category=category), patch("socket.socket", side_effect=AssertionError):
                with self.assertRaises(ValueError):
                    build_plan((candidate,), (category,), call_limit=100)
        # Unstructured chat need not require a structured decoder.
        self.assertEqual(8, len(build_plan((replace(model, structured=False),), ("chat",), call_limit=8)))
