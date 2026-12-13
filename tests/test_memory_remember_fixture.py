from contextlib import closing
from dataclasses import replace
from datetime import datetime, timezone
from pathlib import Path
import sqlite3
import tempfile
import unittest

from pipeline.memory_local_owner import (
    LocalOwnerAttestation, LocalOwnerIdentity, OwnerEnrollment, begin_enrollment_session,
)
from pipeline.memory_remember_fixture import DisposableRememberWriter, RememberRequest
from pipeline.memory_timeline_authority import TimelineWrite
from pipeline.memory_timeline_store import MemoryTimelineStore


class MemoryRememberFixtureTests(unittest.TestCase):
    def setUp(self):
        root = Path(self.enterContext(tempfile.TemporaryDirectory(prefix="sf-m10-")))
        self.path = root / "remember-only-fixture.sqlite"
        self.conn = self.connection()
        self.now = datetime(2042, 3, 5, tzinfo=timezone.utc)
        self.seconds = 0
        self.identity = LocalOwnerIdentity("wsl", "fixture-distro", "owner", "install", "store")
        self.enrollment = OwnerEnrollment(self.identity, 1, True)
        self.allow_read = True
        self.conn.execute("CREATE TABLE fixture_policy (revision TEXT)")
        self.conn.execute("INSERT INTO fixture_policy VALUES ('policy-1')")
        self.writer = self.adapter(self.conn, "one", initialize=True)
        self.request = self.make_request("one")

    def connection(self):
        return self.enterContext(closing(sqlite3.connect(self.path, isolation_level=None, timeout=0)))

    def proof(self, session):
        return LocalOwnerAttestation(self.identity, session, "local_terminal", True, True, "enable_session")

    def make_request(self, session, *, policy="policy-1"):
        owner = begin_enrollment_session(self.enrollment, self.proof(session))
        write = TimelineWrite("owner", session, "project:starfur", "backup", "op-first",
                              "append", "E1", self.now, "fixture:reviewed-backup")
        return RememberRequest(owner, policy, write)

    def adapter(self, connection, session, *, initialize=False):
        store = MemoryTimelineStore(connection, authorize=lambda *_: True, clock=lambda: self.now)

        def read_authority(db, request, action):
            self.assertIs(db, connection)
            self.assertTrue(db.in_transaction)
            revision = db.execute("SELECT revision FROM fixture_policy").fetchone()[0]
            if action == "receipt" and not self.allow_read:
                revision = None
            return self.enrollment, self.proof(session), revision

        writer = DisposableRememberWriter(store, read_authority=read_authority, clock=lambda: self.seconds)
        if initialize:
            store.initialize()
            writer.initialize_fixture_receipts()
        return writer

    def counts(self):
        return tuple(self.conn.execute("SELECT count(*) FROM " + table).fetchone()[0] for table in (
            "memory_timeline_evidence_v1", "fixture_remember_receipts",
        ))

    def test_commit_receipt_and_lost_reply_reconcile_across_reopen(self):
        token = self.writer.preview(self.request)
        self.assertIsNotNone(token)
        # Discard the acknowledgement as if presentation disconnected.
        self.writer.confirm(token, self.request)
        fresh = self.adapter(self.connection(), "two")
        request = self.make_request("two")
        self.assertEqual(fresh.confirm(token, request), "denied")
        self.allow_read = False
        self.assertIsNone(fresh.read_receipt(request))
        self.allow_read = True
        self.assertEqual(fresh.read_receipt(request), "E1")
        self.assertEqual(self.counts(), (1, 1))

    def test_distinguishes_duplicate_and_conflict_without_repeating_effect(self):
        self.assertEqual(self.writer.confirm(self.writer.preview(self.request), self.request), "committed")
        self.assertEqual(self.writer.confirm(self.writer.preview(self.request), self.request), "already_committed")
        changed = replace(self.request, write=replace(self.request.write, evidence_ref="fixture:different"))
        self.assertEqual(self.writer.confirm(self.writer.preview(changed), changed), "conflict")
        self.assertIsNone(self.writer.read_receipt(changed))
        self.assertEqual(self.counts(), (1, 1))

    def test_busy_expired_changed_payload_and_policy_consume_the_confirmation(self):
        peer = self.connection()
        token = self.writer.preview(self.request)
        peer.execute("BEGIN IMMEDIATE")
        try:
            self.assertEqual(self.writer.confirm(token, self.request), "busy")
        finally:
            peer.execute("ROLLBACK")
        self.assertEqual(self.writer.confirm(token, self.request), "denied")
        token = self.writer.preview(self.request)
        self.seconds = 60
        self.assertEqual(self.writer.confirm(token, self.request), "denied")
        alternate = replace(self.request, write=replace(self.request.write, record_id="E2"))
        token = self.writer.preview(self.request)
        self.assertEqual(self.writer.confirm(token, alternate), "denied")
        self.assertEqual(self.writer.confirm(token, self.request), "denied")
        token = self.writer.preview(self.request)
        peer.execute("UPDATE fixture_policy SET revision='policy-2'")
        self.assertEqual(self.writer.confirm(token, self.request), "denied")
        self.assertEqual(self.counts(), (0, 0))

    def test_receipt_insert_failure_rolls_back_the_evidence_without_retry(self):
        self.conn.execute("""CREATE TRIGGER reject_fixture_receipt
            BEFORE INSERT ON fixture_remember_receipts BEGIN SELECT RAISE(ABORT, 'fixture'); END""")
        token = self.writer.preview(self.request)
        self.assertEqual(self.writer.confirm(token, self.request), "uncertain")
        self.assertEqual(self.counts(), (0, 0))
        self.assertIsNone(self.writer.read_receipt(self.request))
        self.assertEqual(self.writer.confirm(token, self.request), "denied")

    def test_previous_policy_or_revoked_enrollment_cannot_read_receipt(self):
        self.assertEqual(self.writer.confirm(self.writer.preview(self.request), self.request), "committed")
        self.conn.execute("UPDATE fixture_policy SET revision='policy-2'")
        self.assertIsNone(self.writer.read_receipt(self.request))
        request = self.make_request("one", policy="policy-2")
        self.assertEqual(self.writer.read_receipt(request), "E1")
        self.enrollment = replace(self.enrollment, revision=2, active=False)
        self.assertIsNone(self.writer.read_receipt(request))
        self.assertIsNone(self.writer.preview(request))
