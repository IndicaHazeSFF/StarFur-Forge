"""Exercise the isolated linking adapter against test-owned SQLite only."""

from contextlib import closing
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from pathlib import Path
import sqlite3
import tempfile
import unittest

from pipeline.memory_history_compat import UndatedMemoryRef
from pipeline.memory_legacy_binding_store import LegacyBindingTimelineStore
from pipeline.memory_legacy_link import LegacyReviewSource, propose_legacy_link
from pipeline.memory_timeline_authority import TimelineWrite
from pipeline.memory_timeline_store import TimelineDenied


class LegacyLinkAtomicFixtureTests(unittest.TestCase):
    def setUp(self):
        self.path = Path(self.enterContext(tempfile.TemporaryDirectory())) / "link.sqlite"
        self.db = self.enterContext(closing(sqlite3.connect(self.path, isolation_level=None)))
        self.at = datetime(2042, 1, 1, tzinfo=timezone.utc)
        self.learned = self.at + timedelta(days=1)
        self.scope = ("project:starfur", "hatch-review")
        self.read_allowed = True
        self.legacy_visible = True
        self.store = self.adapter(self.db)
        self.store.initialize()
        self.store.initialize_bindings()
        self.db.executescript("""
            CREATE TABLE fixture_legacy (
                namespace TEXT, id INTEGER, source TEXT, revision TEXT, active INTEGER,
                PRIMARY KEY (namespace, id)
            );
            INSERT INTO fixture_legacy VALUES ('project:starfur', 8, 'fixture:prior', 'rev1', 1);
        """)
        write = TimelineWrite("operator", "fixture-cli", *self.scope, "op1", "append",
                              "E1", self.at, "fixture:starfur-reviewed-hatch")
        self.review = propose_legacy_link(self.current(), trigger="recalled", write=write)

    def adapter(self, connection):
        return LegacyBindingTimelineStore(
            connection, load_source=self.load_source,
            authorize=lambda action, *scope: scope == self.scope and (action != "read" or self.read_allowed),
            clock=lambda: self.learned,
        )

    def load_source(self, connection, namespace, key):
        if not self.legacy_visible:
            return None
        row = connection.execute(
            "SELECT namespace, id, source, revision, active FROM fixture_legacy WHERE namespace=? AND id=?",
            (namespace, key),
        ).fetchone()
        if row is None:
            return None
        namespace, key, source, revision, active = row
        return LegacyReviewSource(namespace, UndatedMemoryRef(key, source), revision, bool(active))

    def current(self):
        return self.load_source(self.db, self.scope[0], 8)

    def commit_fixture(self, confirmed):
        return self.store.link(self.review, confirmed=confirmed)

    def counts_on_reopen(self):
        with closing(sqlite3.connect(self.path)) as reopened:
            return tuple(reopened.execute(query).fetchone()[0] for query in (
                "SELECT count(*) FROM memory_timeline_evidence_v1",
                "SELECT count(*) FROM memory_timeline_legacy_bindings_v1",
            ))

    def test_confirmed_pair_survives_reopen_without_rewriting_legacy(self):
        original = self.current()
        record = self.commit_fixture(self.review)
        self.assertEqual(self.commit_fixture(self.review), record)
        self.assertEqual(self.counts_on_reopen(), (1, 1))
        self.assertEqual(self.current(), original)

    def test_binding_failure_rolls_back_evidence_and_operation_receipt(self):
        self.db.executescript("""
            CREATE TRIGGER refuse_binding BEFORE INSERT ON memory_timeline_legacy_bindings_v1
            BEGIN SELECT RAISE(ABORT, 'synthetic binding failure'); END;
        """)
        with self.assertRaisesRegex(sqlite3.IntegrityError, "synthetic binding failure"):
            self.commit_fixture(self.review)
        self.assertEqual(self.counts_on_reopen(), (0, 0))
        self.db.execute("DROP TRIGGER refuse_binding")
        self.commit_fixture(self.review)
        self.assertEqual(self.counts_on_reopen(), (1, 1))

    def test_current_policy_and_forget_prevent_fallback_after_reopen(self):
        cutoffs = {"effective_as_of": self.at, "known_as_of": self.learned}
        self.assertEqual(self.store.select_legacy(
            self.scope[0], 8, historical=False, **cutoffs,
        ).kind, "legacy_undated")
        expected = self.commit_fixture(self.review)
        with closing(sqlite3.connect(self.path)) as connection:
            reopened = self.adapter(connection)
            self.assertEqual(reopened.select_legacy(
                self.scope[0], 8, historical=True, **cutoffs,
            ).evidence, expected)
            self.read_allowed = False
            self.assertIsNone(reopened.select_legacy(self.scope[0], 8, historical=False, **cutoffs))
            self.read_allowed, self.legacy_visible = True, False
            self.assertIsNone(reopened.select_legacy(self.scope[0], 8, historical=False, **cutoffs))
            self.legacy_visible = True
            reopened.forget(*self.scope)
            self.assertIsNone(reopened.select_legacy(self.scope[0], 8, historical=False, **cutoffs))

    def test_bound_legacy_revision_change_blocks_read_and_replay(self):
        self.commit_fixture(self.review)
        self.db.execute("UPDATE fixture_legacy SET revision='rev2'")
        self.assertIsNone(self.store.select_legacy(
            self.scope[0], 8, historical=False, effective_as_of=self.at, known_as_of=self.learned,
        ))
        with self.assertRaises(TimelineDenied):
            self.commit_fixture(self.review)
        self.assertEqual(self.counts_on_reopen(), (1, 1))

    def test_changed_source_or_confirmation_commits_neither(self):
        with self.assertRaises(TimelineDenied):
            self.commit_fixture(replace(self.review, trigger="reinforced"))
        self.assertEqual(self.counts_on_reopen(), (0, 0))
        self.db.execute("UPDATE fixture_legacy SET revision='rev2'")
        with self.assertRaises(TimelineDenied):
            self.commit_fixture(self.review)
        self.assertEqual(self.counts_on_reopen(), (0, 0))
