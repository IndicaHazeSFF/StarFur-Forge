import subprocess
import sys
import unittest

from scripts.fundraiser_memory_demo import run_rehearsal


class FundraiserMemoryDemoTests(unittest.TestCase):
    def test_fresh_processes_capture_exact_visible_context_without_writing(self):
        receipts = run_rehearsal()
        self.assertTrue(all(receipt["fresh_process"] for receipt in receipts.values()))
        then, now, baseline, withdrawn = (receipts[name] for name in
                                          ("then", "now", "no-history", "withdrawn"))
        self.assertEqual(then["evidence_ids"], ("backup-request", "felt-doubted"))
        self.assertEqual(now["evidence_ids"], ("backup-request", "appreciates-backup", "backup-saved-work"))
        self.assertEqual(baseline["evidence_ids"], ())
        self.assertEqual(withdrawn, {"fresh_process": True, "messages": (), "evidence_ids": ()})
        for receipt in (then, now, baseline):
            self.assertNotIn("assistant", {message["role"] for message in receipt["messages"]})
        self.assertEqual(then["messages"][-1], baseline["messages"][-1])
        historical = str(then["messages"])
        current = str(now["messages"])
        self.assertIn("I felt doubted.", historical)
        self.assertNotIn("backup-saved-work", historical)
        self.assertNotIn("appreciates-backup", historical)
        self.assertIn("The backup recovered the work after an edit failed.", current)
        self.assertNotIn("felt-doubted", current)
        self.assertEqual(len(baseline["messages"]), 2)

    def test_cli_does_not_accept_arbitrary_input_or_paths(self):
        result = subprocess.run(
            [sys.executable, "-B", "-m", "scripts.fundraiser_memory_demo", "--db", "unexpected.sqlite"],
            capture_output=True, text=True, timeout=8,
        )
        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout, "")
