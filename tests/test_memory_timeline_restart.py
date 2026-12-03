"""Disposable SQLite lifecycle fixture, not a production persistence adapter."""

from contextlib import closing
import json
from pathlib import Path
import sqlite3
import tempfile
import unittest

from pipeline.memory_timeline import MemoryTimelineRecord, select_memory_at
from tests.test_living_memory_history_fixture import FIXTURE, timestamp


class MemoryTimelineRestartTests(unittest.TestCase):
    def setUp(self):
        self.fixture = json.loads(FIXTURE.read_text(encoding="utf-8"))
        self.path = Path(self.enterContext(tempfile.TemporaryDirectory())) / "history.sqlite"
        with closing(sqlite3.connect(self.path)) as writer, writer:
            writer.executescript("""
                PRAGMA foreign_keys = ON;
                CREATE TABLE timelines (
                    owner TEXT NOT NULL, fact TEXT NOT NULL, visible INTEGER NOT NULL,
                    forgotten INTEGER NOT NULL DEFAULT 0, PRIMARY KEY (owner, fact)
                );
                CREATE TABLE evidence (
                    owner TEXT NOT NULL, fact TEXT NOT NULL, id TEXT NOT NULL,
                    effective_at TEXT NOT NULL, learned_at TEXT NOT NULL, corrects TEXT,
                    PRIMARY KEY (owner, fact, id),
                    FOREIGN KEY (owner, fact) REFERENCES timelines (owner, fact),
                    FOREIGN KEY (owner, fact, corrects) REFERENCES evidence (owner, fact, id)
                );
            """)
            writer.executemany(
                "INSERT INTO timelines (owner, fact, visible) VALUES (?, ?, ?)",
                [("murr", "token", 1), ("other", "token", 1)],
            )
            writer.executemany(
                "INSERT INTO evidence VALUES (?, ?, ?, ?, ?, ?)",
                [
                    ("murr", "token", item["id"], item["effective_at"], item["learned_at"], item["corrects"])
                    for item in self.fixture["events"]
                ] + [("other", "token", "E-001", "2042-01-01T09:00:00Z", "2042-01-01T09:00:00Z", None)],
            )

    def reopen_and_select(self, case, *, actor="murr", owner="murr"):
        # Test-owned authorization policy: a current owner and whole-timeline
        # visibility gate. An historical cutoff never rewinds this gate.
        with closing(sqlite3.connect(self.path.as_uri() + "?mode=ro", uri=True)) as reader:
            rows = reader.execute("""
                SELECT e.id, e.effective_at, e.learned_at, e.corrects
                FROM evidence e JOIN timelines t USING (owner, fact)
                WHERE e.owner = ? AND e.owner = ? AND e.fact = ?
                  AND t.visible = 1 AND t.forgotten = 0
                ORDER BY e.id DESC
            """, (actor, owner, "token")).fetchall()
        return select_memory_at(
            (MemoryTimelineRecord(key, timestamp(effective), timestamp(learned), corrects)
             for key, effective, learned, corrects in rows),
            effective_as_of=timestamp(case["effective_as_of"]),
            known_as_of=timestamp(case["known_as_of"]),
        )

    def update_policy(self, *, visible, forgotten):
        with closing(sqlite3.connect(self.path)) as writer, writer:
            writer.execute("UPDATE timelines SET visible = ?, forgotten = ? WHERE owner = ? AND fact = ?",
                           (visible, forgotten, "murr", "token"))

    def test_reopened_timeline_preserves_pinned_answers_and_correction_lineage(self):
        for case in self.fixture["questions"]:
            with self.subTest(case=case["id"]):
                record = self.reopen_and_select(case)
                self.assertEqual(record.record_id if record else None, case["expected_evidence"])
                if case["id"] == "past-reconstructed-after-correction":
                    self.assertEqual(record.corrects, "E-001")

    def test_other_owner_cannot_query_murr_and_same_ids_do_not_collide(self):
        current = self.fixture["questions"][-1]
        self.assertIsNone(self.reopen_and_select(current, actor="other"))
        self.assertEqual(self.reopen_and_select(current, actor="other", owner="other").record_id, "E-001")
        self.assertEqual(self.reopen_and_select(current).record_id, "E-003")

    def test_current_policy_applies_to_every_cutoff_after_reopen(self):
        historical = self.fixture["questions"][1]
        self.assertEqual(self.reopen_and_select(historical).record_id, "E-001")
        self.update_policy(visible=0, forgotten=0)
        for case in self.fixture["questions"]:
            self.assertIsNone(self.reopen_and_select(case))
        self.update_policy(visible=1, forgotten=0)
        self.assertEqual(self.reopen_and_select(historical).record_id, "E-001")
        self.update_policy(visible=1, forgotten=1)
        for case in self.fixture["questions"]:
            self.assertIsNone(self.reopen_and_select(case))
