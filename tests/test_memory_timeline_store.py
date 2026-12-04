from contextlib import closing
from datetime import datetime, timedelta, timezone
from pathlib import Path
import sqlite3
import tempfile
import unittest

from pipeline.memory_timeline_store import MemoryTimelineStore, TimelineDenied


class MemoryTimelineStoreTests(unittest.TestCase):
    def setUp(self):
        directory = self.enterContext(tempfile.TemporaryDirectory())
        self.path = Path(directory) / "fixture.sqlite"
        self.db = self.enterContext(closing(sqlite3.connect(self.path)))
        self.effective = datetime(2042, 1, 1, tzinfo=timezone.utc)
        self.now = self.effective + timedelta(days=1)
        self.allowed = {"append", "read", "forget"}
        self.store = self.adapter(self.db)
        self.store.initialize()

    def adapter(self, connection):
        return MemoryTimelineStore(
            connection, authorize=lambda action, namespace, fact:
                action in self.allowed and namespace == "murr",
            clock=lambda: self.now,
        )

    def append(self, key, *, corrects=None, store=None):
        return (store or self.store).append(
            "murr", "token", operation=key, record_id=key, effective_at=self.effective,
            evidence_ref=f"fixture:{key}", corrects=corrects,
        )

    def select(self, cutoff, store=None):
        return (store or self.store).select(
            "murr", "token", effective_as_of=self.effective, known_as_of=cutoff,
        )

    def test_reopen_correction_and_replay(self):
        first = self.append("original")
        self.now += timedelta(days=1)
        corrected = self.append("correction", corrects="original")
        with closing(sqlite3.connect(self.path)) as other:
            reopened = self.adapter(other)
            self.assertEqual(self.select(first.learned_at, reopened), first)
            self.assertEqual(self.select(self.now, reopened), corrected)
            self.assertEqual(self.append("correction", corrects="original", store=reopened), corrected)
            with self.assertRaisesRegex(ValueError, "conflicting"):
                self.append("correction", store=reopened)
            with self.assertRaisesRegex(ValueError, "competing"):
                self.append("fork", corrects="original", store=reopened)
        self.assertEqual(self.select(self.now), corrected)
        self.assertEqual(self.db.execute("SELECT count(*) FROM memory_timeline_evidence_v1").fetchone()[0], 2)

    def test_failed_insert_is_atomic_and_retryable(self):
        self.db.execute("""
            CREATE TRIGGER fixture_fail AFTER INSERT ON memory_timeline_evidence_v1
            BEGIN SELECT RAISE(ABORT, 'fixture insert failure'); END
        """)
        with self.assertRaises(sqlite3.IntegrityError):
            self.append("original")
        self.assertIsNone(self.select(self.now))
        self.db.execute("DROP TRIGGER fixture_fail")
        self.assertEqual(self.append("original").record_id, "original")

    def test_current_policy_and_forget_override_history_and_replay(self):
        record = self.append("original")
        self.allowed.clear()
        self.assertIsNone(self.select(record.learned_at))
        with self.assertRaises(TimelineDenied):
            self.append("original")
        self.allowed.update({"read", "forget", "append"})
        self.store.forget("murr", "token")
        with closing(sqlite3.connect(self.path)) as other:
            reopened = self.adapter(other)
            self.assertIsNone(self.select(record.learned_at, reopened))
            with self.assertRaises(TimelineDenied):
                self.append("original", store=reopened)
            self.assertIsNone(reopened.select(
                "other", "token", effective_as_of=self.effective, known_as_of=self.now,
            ))
