from contextlib import closing
from dataclasses import replace
from datetime import datetime, timezone
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import patch

from pipeline.memory_history_compat import UndatedMemoryRef
from pipeline.memory_legacy_binding_store import LegacyBindingTimelineStore
from pipeline.memory_legacy_link import LegacyReviewSource, propose_legacy_link
from pipeline.memory_local_owner import EnrollmentSession, LocalOwnerIdentity
from pipeline.memory_schema_enablement import SchemaEnableRequest, enable_fixture_schema, schema_readiness
from pipeline.memory_timeline_authority import TimelineWrite


class MemorySchemaEnablementTests(unittest.TestCase):
    def setUp(self):
        root = Path(self.enterContext(tempfile.TemporaryDirectory(prefix="sf-m09-")))
        self.path = root / "schema-fixture.sqlite"
        self.db = self.enterContext(closing(sqlite3.connect(self.path, isolation_level=None)))
        self.db.execute("CREATE TABLE legacy (id INTEGER PRIMARY KEY, source TEXT, revision TEXT)")
        self.db.executemany("INSERT INTO legacy VALUES (?, ?, ?)", [(17, "fixture:old", "v1"),
                                                                  (21, "fixture:untouched", "v1")])
        identity = LocalOwnerIdentity("wsl", "fixture-distro", "fixture-owner", "fixture-install", "fixture-store")
        self.request = SchemaEnableRequest(EnrollmentSession(identity, 1, "fixture-session"), "policy-1", "op-1")
        self.current = self.request
        self.now = datetime(2042, 3, 5, tzinfo=timezone.utc)
        self.store = LegacyBindingTimelineStore(self.db, load_source=self.load_source,
                                                authorize=lambda *_: True, clock=lambda: self.now)

    @staticmethod
    def load_source(connection, namespace, key):
        row = connection.execute("SELECT id, source, revision FROM legacy WHERE id=?", (key,)).fetchone()
        if row:
            return LegacyReviewSource(namespace, UndatedMemoryRef(row[0], row[1]), row[2], True)
        return None

    def check_eligible(self, db, request):
        self.assertIs(db, self.db)
        self.assertTrue(db.in_transaction)
        return request == self.current

    def enable(self, confirmed=None):
        return enable_fixture_schema(self.store, self.request,
                                     confirmed=confirmed, currently_eligible=self.check_eligible)

    def test_startup_is_read_only_and_enable_requires_exact_current_confirmation(self):
        before = self.path.read_bytes()
        with closing(sqlite3.connect(self.path.as_uri() + "?mode=ro", uri=True)) as reader:
            self.assertEqual(schema_readiness(reader), "disabled")
        self.assertEqual(self.path.read_bytes(), before)
        self.assertEqual(self.enable(), "denied")
        self.assertEqual(self.enable(replace(self.request, operation="other")), "denied")
        self.current = replace(self.request, policy_revision="policy-2")
        self.assertEqual(self.enable(self.request), "denied")
        self.assertEqual(schema_readiness(self.db), "disabled")
        self.current = self.request
        self.assertEqual(self.enable(self.request), "enabled")
        self.assertEqual(self.enable(self.request), "denied")
        with closing(sqlite3.connect(self.path.as_uri() + "?mode=ro", uri=True)) as reader:
            self.assertEqual(schema_readiness(reader), "ready")

    def test_interrupted_second_schema_write_rolls_back_first_and_keeps_legacy(self):
        old = self.db.execute("SELECT * FROM legacy ORDER BY id").fetchall()
        with patch.object(self.store, "_initialize_bindings_in_transaction", side_effect=InterruptedError):
            with self.assertRaises(InterruptedError):
                self.enable(self.request)
        self.assertEqual(schema_readiness(self.db), "disabled")
        self.assertEqual(self.db.execute("SELECT * FROM legacy ORDER BY id").fetchall(), old)
        self.assertFalse(self.db.in_transaction)

    def test_schema_drift_and_shadowing_are_not_repaired(self):
        self.db.execute("CREATE TEMP TABLE memory_timeline_evidence_v1 (bad TEXT)")
        self.assertEqual(schema_readiness(self.db), "unsupported")
        self.db.execute("DROP TABLE temp.memory_timeline_evidence_v1")
        self.db.execute("CREATE TABLE memory_timeline_evidence_v1 (bad TEXT)")
        self.assertEqual(schema_readiness(self.db), "unsupported")
        self.assertEqual(self.enable(self.request), "denied")
        self.assertEqual(self.db.execute("PRAGMA table_info(memory_timeline_evidence_v1)").fetchone()[1], "bad")

    def test_enable_does_not_backfill_and_one_reviewed_link_never_replays_hidden_evidence(self):
        old = self.db.execute("SELECT * FROM legacy ORDER BY id").fetchall()
        self.assertEqual(self.enable(self.request), "enabled")
        criteria = {"effective_as_of": self.now, "known_as_of": self.now}
        namespace, fact = "project:starfur", "hatch-review"
        self.assertIsNone(self.store.select_legacy(namespace, 17, historical=True, **criteria))
        self.assertEqual(self.store.select_legacy(namespace, 17, historical=False, **criteria).evidence,
                         UndatedMemoryRef(17, "fixture:old"))
        write = TimelineWrite("fixture-owner", "fixture-session", namespace, fact, "op-link",
                              "append", "E-1", self.now, "fixture:explicit-dated-observation")
        review = propose_legacy_link(self.load_source(self.db, namespace, 17), trigger="recalled", write=write)
        self.store.link(review, confirmed=review)
        self.assertEqual(self.db.execute("SELECT count(*) FROM memory_timeline_legacy_bindings_v1").fetchone(), (1,))
        self.assertEqual(self.db.execute("SELECT * FROM legacy ORDER BY id").fetchall(), old)
        self.assertEqual(self.store.select_legacy(namespace, 17, historical=True, **criteria).kind, "timeline")
        self.store.forget(namespace, fact)
        self.assertIsNone(self.store.select_legacy(namespace, 17, historical=False, **criteria))
        self.assertEqual(self.store.select_legacy(namespace, 21, historical=False, **criteria).evidence,
                         UndatedMemoryRef(21, "fixture:untouched"))
