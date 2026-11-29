import unittest

from pipeline.resident_action import ResidentAction
from pipeline.resident_routine import AmbientPresenceLease, ResidentRoutineCue, preview_resident_routine


class ResidentRoutineTests(unittest.TestCase):
    def test_activation_steps_expire_and_require_current_selection(self):
        lease = AmbientPresenceLease("selection", 10)
        minute = 60_000_000_000
        self.assertIsNone(lease.step(selection="other", now_ns=10))
        self.assertIsNone(lease.step(selection="selection", now_ns=9))
        self.assertEqual(lease.step(selection="selection", now_ns=10), 1)
        self.assertEqual(lease.step(selection="selection", now_ns=10 + minute), 2)
        self.assertEqual(lease.step(selection="selection", now_ns=9 + 15 * minute), 15)
        self.assertIsNone(lease.step(selection="selection", now_ns=10 + 15 * minute))

    def preview(self, action=None, **overrides):
        settings = {"slot": 1, "enabled": True, "quiet": False, "foreground_busy": False}
        return preview_resident_routine(action or ResidentAction.idle("murr"), **(settings | overrides))

    def test_deterministic_cycle_includes_silence_and_never_changes_action(self):
        idle = ResidentAction.idle("murr")
        expected = [None, ResidentRoutineCue("murr", "resting"), None, ResidentRoutineCue("murr", "reading")]
        for start in (0, 4, (1 << 32) - 4):
            self.assertEqual([self.preview(idle, slot=start + offset) for offset in range(4)], expected)
        self.assertEqual(idle, ResidentAction.idle("murr"))

    def test_cue_is_bound_to_exact_persona(self):
        self.assertEqual(self.preview(ResidentAction.idle("Nova")), ResidentRoutineCue("nova", "resting"))

    def test_explicit_or_nonidle_action_is_never_replaced(self):
        for action in (ResidentAction("murr", "idle", "explicit_core"),
                       ResidentAction("murr", "working", "explicit_core"),
                       ResidentAction("murr", "reading")):
            with self.subTest(action=action):
                self.assertIsNone(self.preview(action))

    def test_disabled_quiet_busy_and_unknown_posture_yield_no_cue(self):
        for options in ({"enabled": False}, {"quiet": True}, {"foreground_busy": True},
                        {"enabled": 1}, {"quiet": None}, {"foreground_busy": 0}):
            with self.subTest(options=options):
                self.assertIsNone(self.preview(**options))

    def test_slot_is_a_bounded_exact_integer(self):
        for slot in (-1, True, 1.0, None, 1 << 32):
            with self.subTest(slot=slot), self.assertRaisesRegex(ValueError, "slot"):
                self.preview(slot=slot)
        with self.assertRaisesRegex(TypeError, "ResidentAction"):
            self.preview("idle")
