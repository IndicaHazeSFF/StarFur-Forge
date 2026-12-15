import subprocess
import sys
import unittest
from unittest.mock import patch

from scripts import protected_recall_rehearsal as rehearsal


class ProtectedRecallRehearsalTests(unittest.TestCase):
    def test_chat_persona_and_return_to_same_persona_cannot_inherit_reply(self):
        for case, status, sends in (
            ("chat-swap", "send_denied", 0),
            ("persona-swap", "send_denied", 0),
            ("reselect-after-send", "release_denied", 1),
        ):
            with self.subTest(case=case):
                output = []
                self.assertEqual(rehearsal.run_rehearsal(case, output.append), 0)
                self.assertEqual(output, [
                    "Disposable protected recall rehearsal. Fictional data and fake transport only.",
                    f"Case: {case} | Outcome: {status} | Fake submissions: {sends}",
                    "No protected reply displayed.",
                ])

    def test_then_now_and_refusals_through_exact_fake_gate(self):
        for case, expected in rehearsal._CASES.items():
            with self.subTest(case=case):
                output = []
                self.assertEqual(rehearsal.run_rehearsal(case, output.append), 0, output)
                status, count = expected
                self.assertEqual(output[1], f"Case: {case} | Outcome: {status} | Fake submissions: {count}")
                if case == "then":
                    self.assertEqual(output[-1], "Fictional reply: I felt doubted.")
                elif case == "now":
                    self.assertEqual(output[-1], "Fictional reply: I appreciate having a way back. "
                                                 "The backup saved the work after the edit failed.")
                else:
                    self.assertEqual(output[-1], "No protected reply displayed.")
                self.assertNotIn("fixture-owner", "\n".join(output))
                self.assertNotIn("fixture-route", "\n".join(output))

    def test_without_explicit_opt_in_or_tty_never_starts_fixture(self):
        with patch.object(rehearsal, "run_rehearsal") as run, patch("sys.stderr"):
            for argv, tty in ((["then"], True), (["--enable-disposable", "then"], False)):
                with self.subTest(argv=argv, tty=tty), patch("sys.stdin.isatty", return_value=tty), patch(
                    "sys.stdout.isatty", return_value=tty,
                ):
                    with self.assertRaises(SystemExit) as denied:
                        rehearsal.main(argv)
                    self.assertEqual(denied.exception.code, 2)
            run.assert_not_called()

    def test_rejects_configuration_options_and_piped_terminal(self):
        for arguments in (["--enable-disposable", "then"],
                          ["--enable-disposable", "then", "--db", "never-open.sqlite"],
                          ["--enable-disposable", "unbounded question"]):
            with self.subTest(arguments=arguments):
                proc = subprocess.run(
                    [sys.executable, "-B", "-m", "scripts.protected_recall_rehearsal", *arguments],
                    stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=10,
                )
                self.assertEqual(proc.returncode, 2)
                self.assertEqual(proc.stdout, "")
