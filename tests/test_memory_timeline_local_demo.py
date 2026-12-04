from contextlib import redirect_stderr
import io
import unittest
from unittest.mock import patch

from scripts.memory_timeline_local_demo import main, run_demo


class TimelineLocalDemoTests(unittest.TestCase):
    def test_exact_confirmation_works_for_all_synthetic_actions(self):
        for action in ("append", "correct", "forget"):
            with self.subTest(action=action):
                output = []
                self.assertEqual(run_demo(action, lambda: "CONFIRM preview-001\n", output.append), 0)
                self.assertIn(f"Action: {action}", "\n".join(output))
                self.assertIn("discarded on exit", output[-1])
                if action == "correct":
                    self.assertIn("Corrects: E-original", "\n".join(output))

    def test_refusal_and_compound_input_never_reach_authority_bridge(self):
        for answer in ("", "y", " CONFIRM preview-001", "CONFIRM preview-001 extra",
                       "CONFIRM preview-001\nappend another"):
            with self.subTest(answer=answer), patch(
                "scripts.memory_timeline_local_demo.LocalTimelineWriteBridge.confirm"
            ) as confirm:
                output = []
                self.assertEqual(run_demo("append", lambda: answer, output.append), 1)
                confirm.assert_not_called()
                self.assertIn("Cancelled", output[-1])

    def test_cancelled_input_never_issues_confirmation(self):
        with patch("scripts.memory_timeline_local_demo.LocalTimelineWriteBridge.confirm") as confirm:
            def interrupted():
                raise KeyboardInterrupt

            self.assertEqual(run_demo("forget", interrupted, lambda line: None), 1)
            confirm.assert_not_called()

    def test_main_refuses_piped_confirmation(self):
        with patch("sys.stdin", io.StringIO("CONFIRM preview-001\n")), redirect_stderr(io.StringIO()) as err:
            with self.assertRaises(SystemExit) as result:
                main(["append"])
            self.assertEqual(result.exception.code, 2)
        self.assertIn("interactive local terminal", err.getvalue())
