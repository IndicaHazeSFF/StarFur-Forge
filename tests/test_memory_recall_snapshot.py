from contextlib import closing
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import unittest

from pipeline.memory_reappraisal_context import (
    HistoricalRecallIntent, ReadBinding, ReadState, decide_historical_recall,
)
from pipeline.memory_recall_snapshot import PinnedRecallRoute, persona_namespace, resolve_fixture_recall
from pipeline.memory_timeline import MAX_TIMELINE_RECORDS
from pipeline.memory_timeline_store import MemoryTimelineStore


_THEN = datetime(2042, 4, 6, tzinfo=timezone.utc)
_NOW = _THEN + timedelta(days=4)
_ROUTE = PinnedRecallRoute("ollama", "fixture-model", "route-1", True, True, True)
_GRANT = ReadBinding("owner", "session", "murr", "backup", "policy-1", _ROUTE.key())
_SCOPE = (_GRANT.owner, _GRANT.persona, _GRANT.timeline)
_NAMESPACE = persona_namespace(*_SCOPE[:2])


def _store(db, clock=lambda: _NOW):
    return MemoryTimelineStore(db, authorize=lambda *_: True, clock=clock)


def _state(db, grant):
    revision = db.execute("SELECT revision FROM fixture_recall_policy").fetchone()[0]
    return ReadState(replace(grant, policy_revision=revision), "local_terminal", True, True, True, True)


def _read(db, at=_NOW, *, route=lambda *_: _ROUTE, grant=_GRANT):
    return resolve_fixture_recall(_store(db), HistoricalRecallIntent(at, at),
                                  grant=grant, read_state=_state, read_route=route)


def read_new_process(path):
    with closing(sqlite3.connect(Path(path).as_uri() + "?mode=ro", uri=True)) as reader:
        snapshot = _read(reader)
        return (snapshot.reading.evidence_id, snapshot.event.evidence_id, snapshot.trigger.evidence_id)


class MemoryRecallSnapshotTests(unittest.TestCase):
    def setUp(self):
        root = Path(self.enterContext(tempfile.TemporaryDirectory(prefix="sf-m12-")))
        self.path = root / "recall-fixture.sqlite"
        self.writer = self.enterContext(closing(sqlite3.connect(self.path, isolation_level=None)))
        self.writer.execute("PRAGMA journal_mode=WAL")
        self.writer.executescript("""
            CREATE TABLE fixture_recall_policy (revision TEXT);
            INSERT INTO fixture_recall_policy VALUES ('policy-1');
            CREATE TABLE fixture_recall_sources (
                owner TEXT, persona TEXT, timeline TEXT, id TEXT, kind TEXT,
                effective_at TEXT, known_at TEXT, body TEXT, event_ref TEXT,
                trigger_ref TEXT, requires_trigger INTEGER, visible INTEGER,
                PRIMARY KEY (owner, persona, timeline, id)
            );
        """)
        self.now = _THEN
        w = _store(self.writer, clock=lambda: self.now)
        w.initialize()
        w.append(_NAMESPACE, "backup", operation="op-then", record_id="entry-then",
                 effective_at=_THEN, evidence_ref="reading-then")
        self.now = _NOW
        w.append(_NAMESPACE, "backup", operation="op-now", record_id="entry-now",
                 effective_at=_NOW, evidence_ref="reading-now")
        self.source(_SCOPE, "event", "event", _THEN, "Requested a backup.")
        self.source(_SCOPE, "reading-then", "reading", _THEN, "I felt doubted.", event="event")
        self.source(_SCOPE, "reading-now", "reading", _NOW, "I appreciate the backup.",
                    event="event", trigger="trigger")
        self.source(_SCOPE, "trigger", "trigger", _NOW, "The backup restored the work.")
        self.reader = self.enterContext(closing(sqlite3.connect(self.path.as_uri() + "?mode=ro", uri=True)))

    def source(self, scope, key, kind, at, body, *, event=None, trigger=None):
        self.writer.execute("INSERT INTO fixture_recall_sources VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1)",
                            (*scope, key, kind, at.isoformat(), at.isoformat(), body, event, trigger, int(trigger is not None)))

    def test_reopened_process_recovers_original_and_the_selected_reading(self):
        prior = _read(self.reader, _THEN)
        self.assertEqual((prior.reading.evidence_id, prior.event.evidence_id), ("reading-then", "event"))
        self.assertIsNone(prior.trigger)
        child = subprocess.run(
            [sys.executable, "-B", "-c",
             "import sys; from tests.test_memory_recall_snapshot import read_new_process; "
             "print(*read_new_process(sys.argv[1]))", str(self.path)],
            check=True, capture_output=True, text=True, timeout=10,
        )
        self.assertEqual(child.stdout.strip(), "reading-now event trigger")

    def test_required_trigger_does_not_resolve_across_owner_persona_or_timeline(self):
        self.writer.execute("DELETE FROM fixture_recall_sources WHERE id='trigger'")
        for scope in (("other-owner", "murr", "backup"), ("owner", "other-persona", "backup"),
                      ("owner", "murr", "other-timeline")):
            self.source(scope, "trigger", "trigger", _NOW, "Wrong-scope source.")
        self.assertIsNone(_read(self.reader))
        self.assertIsNone(_read(self.reader, grant=replace(_GRANT, owner="other-owner")))
        self.assertIsNotNone(_read(self.reader, _THEN))

    def test_same_revision_cannot_retarget_to_another_model_or_hosted_route(self):
        for route in (replace(_ROUTE, model="another"), replace(_ROUTE, provider="different"),
                      replace(_ROUTE, loopback_only=False), replace(_ROUTE, local_weights_only=False),
                      replace(_ROUTE, fallback_disabled=False)):
            with self.subTest(route=route):
                self.assertIsNone(_read(self.reader, route=lambda *_: route))

    def test_interleaved_withdrawal_has_one_read_snapshot_but_denies_current_dispatch(self):
        changes = []

        def withdraw_after_read(db, grant):
            self.assertTrue(db.in_transaction)
            self.writer.execute("BEGIN IMMEDIATE")
            try:
                self.writer.execute("UPDATE fixture_recall_sources SET visible=0 WHERE id='trigger'")
                self.writer.execute("UPDATE fixture_recall_policy SET revision='policy-2'")
                self.writer.execute("COMMIT")
            except BaseException:
                self.writer.execute("ROLLBACK")
                raise
            changes.append(True)
            return _ROUTE

        state = _state(self.reader, _GRANT)
        captured = _read(self.reader, route=withdraw_after_read)
        self.assertEqual(changes, [True])
        self.assertEqual(captured.trigger.evidence_id, "trigger")
        result = decide_historical_recall(
            HistoricalRecallIntent(_NOW, _NOW), grant=_GRANT, at_read=state,
            before_submit=_state(self.reader, _GRANT), snapshot=captured,
        )
        self.assertEqual((result.disposition, result.packet), ("no_evidence", None))
        self.assertIsNone(_read(self.reader))

    def test_invalid_lineage_and_excessive_timelines_fail_without_partial_output(self):
        self.writer.execute("UPDATE fixture_recall_sources SET event_ref='missing' WHERE id='reading-now'")
        self.assertIsNone(_read(self.reader))
        self.writer.execute("UPDATE fixture_recall_sources SET event_ref='event' WHERE id='reading-now'")
        self.writer.execute("UPDATE memory_timeline_evidence_v1 SET corrects='missing' WHERE id='entry-now'")
        self.assertIsNone(_read(self.reader))
        self.writer.execute("UPDATE memory_timeline_evidence_v1 SET corrects=NULL WHERE id='entry-now'")
        self.writer.executemany("INSERT INTO memory_timeline_evidence_v1 VALUES (?, ?, ?, ?, ?, ?, NULL, ?)",
                                [(_NAMESPACE, "backup", f"op-{n}", f"extra-{n}",
                                  (_NOW + timedelta(days=n+1)).isoformat(), _NOW.isoformat(), "reading-now")
                                 for n in range(MAX_TIMELINE_RECORDS)])
        self.assertIsNone(_read(self.reader))
