import sys
import unittest
from unittest.mock import patch

from scripts import memory_reappraisal_demo as demo


class ReappraisalDemoTests(unittest.TestCase):
    def test_success_cases_show_only_the_matching_reply(self):
        for case, expected, excluded in (
            ("then", "I felt doubted.", "rescued"),
            ("now", "I appreciate having a way back. The backup rescued a failed edit.", "doubted"),
        ):
            with self.subTest(case=case):
                output = []
                self.assertEqual(demo.run_demo(case, output.append), 0)
                self.assertIn("Fake reply: " + expected, output)
                self.assertIn("Status: completed | Fake submissions: 1", output[1])
                self.assertNotIn(excluded, "\n".join(output))

    def test_denial_and_interruption_do_not_print_protected_text(self):
        for case, status, submissions in (("revoked", "unavailable", 0), ("interrupted", "interrupted", 1)):
            with self.subTest(case=case):
                output = []
                self.assertEqual(demo.run_demo(case, output.append), 0)
                self.assertIn(f"Status: {status} | Fake submissions: {submissions}", output[1])
                self.assertEqual(output[-1], "No reply displayed.")
                self.assertNotIn("appreciate", "\n".join(output))

    def test_cli_demands_explicit_case_and_interactive_terminal(self):
        with patch.object(demo, "run_demo") as run, patch.object(sys.stderr, "write"), \
             patch.object(sys.stdin, "isatty", return_value=False):
            for args in ([], ["now"], ["now", "--model", "ollama"], ["free text"]):
                with self.subTest(args=args), self.assertRaises(SystemExit) as exc:
                    demo.main(args)
                self.assertEqual(exc.exception.code, 2)
            run.assert_not_called()
