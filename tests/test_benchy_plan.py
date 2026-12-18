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

    def test_limits_and_invalid_inputs_fail_closed(self):
        for categories, limit in ((("chat",), 15), (("chat", "chat"), 100),
                                  (("unknown",), 100), (["chat"], 100), (("chat",), True)):
            with self.subTest(categories=categories), self.assertRaises(ValueError):
                build_plan(self.models[:2], categories, call_limit=limit)
        with self.assertRaises(ValueError):
            build_plan((replace(self.models[0], output_limit=100),), ("chat",), call_limit=100)
