"""Disposable SQLite lifecycle fixture, not a production persistence adapter."""

from contextlib import closing
import json
from pathlib import Path
import sqlite3
import tempfile
import unittest

from pipeline.memory_timeline import MemoryTimelineRecord, select_memory_at
from pipeline.memory_timeline_store import MemoryTimelineStore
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


class GuiBackupReappraisalFixtureTests(unittest.TestCase):
    """Synthetic reading/provenance proof; no chat or installed storage."""

    MONDAY = timestamp("2042-01-06T10:00:00Z")
    FRIDAY = timestamp("2042-01-10T10:00:00Z")
    SCOPE = ("persona:murr", "gui-backup-reading")

    def setUp(self):
        self.path = Path(self.enterContext(tempfile.TemporaryDirectory())) / "gui-backup.sqlite"
        clock = self.MONDAY
        with closing(sqlite3.connect(self.path, isolation_level=None)) as writer:
            store = MemoryTimelineStore(writer, authorize=lambda *_: True, clock=lambda: clock)
            store.initialize()
            writer.executescript("""
                PRAGMA foreign_keys = ON;
                CREATE TABLE fixture_events (
                    id TEXT PRIMARY KEY, owner TEXT NOT NULL, observed TEXT NOT NULL,
                    activity TEXT NOT NULL, visible INTEGER NOT NULL
                );
                CREATE TABLE fixture_readings (
                    id TEXT PRIMARY KEY, subject TEXT NOT NULL REFERENCES fixture_events(id),
                    trigger TEXT REFERENCES fixture_events(id), reading TEXT NOT NULL
                );
            """)
            writer.executemany("INSERT INTO fixture_events VALUES (?, ?, ?, ?, 1)", [
                ("backup-request", "persona:murr", self.MONDAY.isoformat(),
                 "Roger asked for a backup before editing the GUI."),
                ("backup-saved-work", "persona:murr", self.FRIDAY.isoformat(),
                 "The backup recovered the work after an edit failed."),
            ])
            writer.executemany("INSERT INTO fixture_readings VALUES (?, ?, ?, ?)", [
                ("felt-doubted", "backup-request", None, "I felt doubted."),
                ("appreciates-backup", "backup-request", "backup-saved-work",
                 "I appreciate having a way back."),
            ])
            for record_id, learned in (("felt-doubted", self.MONDAY),
                                       ("appreciates-backup", self.FRIDAY)):
                clock = learned
                store.append(
                    *self.SCOPE, operation="review-" + record_id, record_id=record_id,
                    effective_at=learned, evidence_ref="fixture:" + record_id,
                )

    def reopen_read(self, cutoff, *, viewer="persona:murr"):
        with closing(sqlite3.connect(self.path.as_uri() + "?mode=ro", uri=True,
                                     isolation_level=None)) as db:
            store = MemoryTimelineStore(
                db, authorize=lambda mode, owner, _: mode == "read" and owner == viewer,
                clock=lambda: self.FRIDAY,
            )
            # Select and resolve links in one snapshot. An unavailable source
            # suppresses this view, not just the source text or the link.
            with store._transaction(write=False):
                selected = store._select_in_transaction(
                    self.SCOPE, effective_as_of=cutoff, known_as_of=cutoff,
                )
                if selected is None:
                    return None
                return db.execute("""
                    SELECT r.reading, original.activity, reason.activity
                    FROM fixture_readings r
                    JOIN fixture_events original ON original.id = r.subject
                    LEFT JOIN fixture_events reason ON reason.id = r.trigger
                    WHERE r.id = ? AND original.owner = ? AND original.visible = 1
                      AND original.observed <= ?
                      AND (r.trigger IS NULL OR
                           (reason.owner = ? AND reason.visible = 1 AND reason.observed <= ?))
                """, (selected.record_id, viewer, cutoff.isoformat(), viewer, cutoff.isoformat())).fetchone()

    def test_reopen_keeps_same_event_and_different_readings_without_writing(self):
        original = "Roger asked for a backup before editing the GUI."
        before = self.path.read_bytes()
        self.assertEqual(self.reopen_read(self.MONDAY), ("I felt doubted.", original, None))
        current = ("I appreciate having a way back.", original,
                   "The backup recovered the work after an edit failed.")
        self.assertEqual(self.reopen_read(self.FRIDAY), current)
        self.assertEqual(self.reopen_read(self.FRIDAY), current)
        self.assertEqual(self.path.read_bytes(), before)

    def test_other_persona_and_revoked_evidence_do_not_leak(self):
        self.assertIsNone(self.reopen_read(self.FRIDAY, viewer="persona:other"))
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("UPDATE fixture_events SET visible=0 WHERE id='backup-saved-work'")
        self.assertIsNone(self.reopen_read(self.FRIDAY))
        self.assertEqual(self.reopen_read(self.MONDAY)[0], "I felt doubted.")
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("UPDATE fixture_events SET visible=0 WHERE id='backup-request'")
        self.assertIsNone(self.reopen_read(self.MONDAY))
