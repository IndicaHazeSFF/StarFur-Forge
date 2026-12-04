"""Test-owned transaction composition; not a production linking adapter."""

from contextlib import closing, contextmanager
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from pathlib import Path
import sqlite3
import tempfile
import unittest

from pipeline.memory_history_compat import UndatedMemoryRef
from pipeline.memory_legacy_link import LegacyReviewSource, propose_legacy_link, verify_legacy_link
from pipeline.memory_timeline_authority import TimelineWrite
from pipeline.memory_timeline_store import MemoryTimelineStore, TimelineDenied


class FixtureBorrowedTransactionStore(MemoryTimelineStore):
    @contextmanager
    def _transaction(self, *, write):
        if not write or not self._connection.in_transaction:
            raise AssertionError("fixture must own the write transaction")
        yield


class LegacyLinkAtomicFixtureTests(unittest.TestCase):
    def setUp(self):
        self.path = Path(self.enterContext(tempfile.TemporaryDirectory())) / "link.sqlite"
        self.db = self.enterContext(closing(sqlite3.connect(self.path, isolation_level=None)))
        self.at = datetime(2042, 1, 1, tzinfo=timezone.utc)
        self.learned = self.at + timedelta(days=1)
        self.scope = ("project:starfur", "hatch-review")
        authority = lambda action, *scope: scope == self.scope
        MemoryTimelineStore(self.db, authorize=authority, clock=lambda: self.learned).initialize()
        self.store = FixtureBorrowedTransactionStore(self.db, authorize=authority, clock=lambda: self.learned)
        self.db.executescript("""
            CREATE TABLE fixture_legacy (
                namespace TEXT, id INTEGER, source TEXT, revision TEXT, active INTEGER,
                PRIMARY KEY (namespace, id)
            );
            CREATE TABLE fixture_links (
                namespace TEXT, legacy INTEGER, fact TEXT, evidence TEXT,
                PRIMARY KEY (namespace, legacy), UNIQUE(namespace, fact)
            );
            INSERT INTO fixture_legacy VALUES ('project:starfur', 8, 'fixture:prior', 'rev1', 1);
        """)
        write = TimelineWrite("operator", "fixture-cli", *self.scope, "op1", "append",
                              "E1", self.at, "fixture:starfur-reviewed-hatch")
        self.review = propose_legacy_link(self.current(), trigger="recalled", write=write)

    def current(self):
        namespace, key, source, revision, active = self.db.execute(
            "SELECT namespace, id, source, revision, active FROM fixture_legacy WHERE namespace=? AND id=?",
            (self.scope[0], 8),
        ).fetchone()
        return LegacyReviewSource(namespace, UndatedMemoryRef(key, source), revision, bool(active))

    def commit_fixture(self, confirmed):
        self.db.execute("BEGIN IMMEDIATE")
        try:
            write = self.review.write
            # The store borrows this transaction instead of committing halfway.
            record = self.store.append(
                write.namespace, write.fact, operation=write.operation, record_id=write.record_id,
                effective_at=write.effective_at, evidence_ref=write.evidence_ref,
            )
            verify_legacy_link(self.review, current=self.current(), confirmed=confirmed,
                               committed_write=write, receipt=record, learned_at=self.learned)
            self.db.execute("INSERT INTO fixture_links VALUES (?, ?, ?, ?)",
                            (write.namespace, self.review.source.evidence.memory_id, write.fact, record.record_id))
            self.db.execute("COMMIT")
        except BaseException:
            self.db.execute("ROLLBACK")
            raise

    def counts_on_reopen(self):
        with closing(sqlite3.connect(self.path)) as reopened:
            return tuple(reopened.execute(query).fetchone()[0] for query in (
                "SELECT count(*) FROM memory_timeline_evidence_v1",
                "SELECT count(*) FROM fixture_links",
            ))

    def test_confirmed_pair_survives_reopen_without_rewriting_legacy(self):
        original = self.current()
        self.commit_fixture(self.review)
        self.assertEqual(self.counts_on_reopen(), (1, 1))
        self.assertEqual(self.current(), original)

    def test_binding_failure_rolls_back_evidence_and_operation_receipt(self):
        self.db.executescript("""
            CREATE TRIGGER refuse_binding BEFORE INSERT ON fixture_links
            BEGIN SELECT RAISE(ABORT, 'synthetic binding failure'); END;
        """)
        with self.assertRaisesRegex(sqlite3.IntegrityError, "synthetic binding failure"):
            self.commit_fixture(self.review)
        self.assertEqual(self.counts_on_reopen(), (0, 0))
        self.db.execute("DROP TRIGGER refuse_binding")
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
