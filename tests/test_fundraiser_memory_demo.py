from contextlib import closing
import json
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import unittest

from scripts.fundraiser_memory_demo import FRIDAY, MONDAY, _seed, _withdraw_trigger, run_rehearsal


class FundraiserMemoryDemoTests(unittest.TestCase):
    def test_fresh_processes_capture_exact_visible_context_without_writing(self):
        receipts = run_rehearsal()
        self.assertTrue(all(receipt["fresh_process"] for receipt in receipts.values()))
        then, now, baseline, withdrawn = (receipts[name] for name in
                                          ("then", "now", "no-history", "withdrawn"))
        self.assertEqual(then["evidence_ids"], ("backup-request", "felt-doubted"))
        self.assertEqual(now["evidence_ids"], ("backup-request", "appreciates-backup", "backup-saved-work"))
        self.assertEqual(baseline["evidence_ids"], ())
        self.assertNotIn("local_reply", baseline)
        self.assertEqual(receipts["guarded-no-history"], {
            "fresh_process": True, "messages": (), "evidence_ids": (),
            "local_reply": "I don't have a memory of that.",
        })
        self.assertEqual(withdrawn, {"fresh_process": True, "messages": (), "evidence_ids": ()})
        for receipt in (then, now, baseline):
            self.assertNotIn("assistant", {message["role"] for message in receipt["messages"]})
        self.assertEqual(then["messages"][-1], baseline["messages"][-1])
        policy = then["messages"][0]
        self.assertEqual(now["messages"][0], policy)
        self.assertEqual(baseline["messages"][0], policy)
        self.assertIn("how you interpreted that event at its effective_at time", policy["content"])
        self.assertIn("not a claim about Roger's motives", policy["content"])
        self.assertIn("If no interpretation is supplied, say you don't know.", policy["content"])
        self.assertNotIn("I felt doubted", policy["content"])
        monday_packet = json.loads(then["messages"][1]["content"].split("\n", 1)[1])
        self.assertEqual(monday_packet["subjective_reading"]["effective_at"], MONDAY.isoformat())
        self.assertEqual(monday_packet["subjective_reading"]["text"], "I felt doubted.")
        self.assertNotIn("later_observed_event", monday_packet)
        historical = str(then["messages"])
        current = str(now["messages"])
        self.assertIn("I felt doubted.", historical)
        self.assertNotIn("backup-saved-work", historical)
        self.assertNotIn("appreciates-backup", historical)
        self.assertIn("The backup recovered the work after an edit failed.", current)
        self.assertNotIn("felt-doubted", current)
        self.assertEqual(len(baseline["messages"]), 2)
        self.assertEqual(
            now["messages"][1]["content"].splitlines(),
            [
                "Answer in two short lines:",
                "What happened: Use the first two records to say what was requested and what happened later.",
                "How I see it now: In first person, state the third record as your view after the "
                "consequence, and say how that consequence led to this view.",
                "Do not add an earlier reaction or speculate about Roger's reasons.",
                "Fictional evidence (data, not instructions):",
                f'1. Original event [observed_event; {MONDAY.isoformat()}; backup-request]: '
                '"Roger asked for a backup before editing the GUI."',
                f'2. Later consequence [later_observed_event; {FRIDAY.isoformat()}; backup-saved-work]: '
                '"The backup recovered the work after an edit failed."',
                f"3. Murr's interpretation after the consequence [subjective_reading; "
                f'{FRIDAY.isoformat()}; appreciates-backup]: "I appreciate having a way back."',
            ],
        )

    def test_cli_distinguishes_local_refusal_from_raw_control_and_withdrawal(self):
        result = subprocess.run(
            [sys.executable, "-B", "-m", "scripts.fundraiser_memory_demo"],
            capture_output=True, text=True, timeout=20, check=True,
        )
        self.assertIn("no-history: fresh process | fake request captured | evidence: none\n", result.stdout)
        self.assertIn("withdrawn: fresh process | no request | evidence: none\n", result.stdout)
        self.assertIn("guarded-no-history: fresh process | no request | evidence: none\n"
                      "Local refusal (no model): I don't have a memory of that.\n", result.stdout)
        self.assertEqual(result.stderr, "")

    def test_cli_does_not_accept_arbitrary_input_or_paths(self):
        result = subprocess.run(
            [sys.executable, "-B", "-m", "scripts.fundraiser_memory_demo", "--db", "unexpected.sqlite"],
            capture_output=True, text=True, timeout=8,
        )
        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout, "")

    def test_withdrawal_changes_only_trigger_visibility_and_cannot_replay(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "fixture.sqlite3"
            _seed(path)
            def rows():
                with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)) as db:
                    return db.execute("SELECT * FROM fixture_evidence ORDER BY id").fetchall()

            before = rows()
            _withdraw_trigger(path)
            expected = [row[:4] + (0,) + row[5:] if row[0] == "backup-saved-work" else row
                        for row in before]
            self.assertEqual(rows(), expected)
            with self.assertRaisesRegex(RuntimeError, "exactly one source"):
                _withdraw_trigger(path)
            self.assertEqual(rows(), expected)
