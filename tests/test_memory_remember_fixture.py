from contextlib import closing
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from pathlib import Path
import sqlite3
import tempfile
import unittest

from pipeline.memory_local_owner import (
    LocalOwnerAttestation, LocalOwnerIdentity, OwnerEnrollment, begin_enrollment_session,
)
from pipeline.memory_remember_fixture import DisposableRememberWriter, RememberRequest
from pipeline.memory_restore_withdrawals import RestoreBinding, reconcile_fixture_withdrawals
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

    def test_explicit_correction_keeps_effective_time_and_rejects_competing_predecessor(self):
        self.assertEqual(self.writer.confirm(self.writer.preview(self.request), self.request), "committed")
        then = self.now
        self.now += timedelta(days=1)
        correction = replace(self.request, write=replace(
            self.request.write, operation="op-correct", record_id="E2", action="correct",
            corrects="E1", evidence_ref="fixture:new-reviewed-evidence",
        ))
        self.assertEqual(self.writer.confirm(self.writer.preview(correction), correction), "committed")
        store = self.writer._store
        scope = correction.write.namespace, correction.write.fact
        self.assertEqual(store.select(*scope, effective_as_of=then, known_as_of=then).record_id, "E1")
        self.assertEqual(store.select(*scope, effective_as_of=then, known_as_of=self.now).record_id, "E2")
        competing = replace(correction, write=replace(correction.write, operation="op-competing", record_id="E3"))
        other = self.adapter(self.connection(), "one")
        self.assertEqual(other.confirm(other.preview(competing), competing), "conflict")
        self.assertEqual(self.counts(), (2, 2))
        self.assertEqual(self.conn.execute("SELECT action FROM fixture_memory_invalidations").fetchall(),
                         [("correct",)])

    def test_ambiguous_or_changed_forget_scope_does_not_consume_any_memory(self):
        w = self.request.write
        forget = replace(self.request, write=TimelineWrite(
            w.principal, w.session, w.namespace, w.fact, "op-forget", "forget",
        ))
        one = [(w.namespace, w.fact)]

        def resolve(conn, _):
            self.assertTrue(conn.in_transaction)
            return tuple(one)

        self.assertIsNone(self.writer.preview(forget))
        token = self.writer.preview(forget, resolve_forget=resolve)
        self.assertIsNotNone(token)
        one.append((w.namespace, "confusable-fact"))
        self.assertEqual(self.writer.confirm(token, forget), "denied")
        self.assertIsNone(self.writer.preview(forget, resolve_forget=resolve))
        self.assertEqual(self.conn.execute("SELECT count(*) FROM memory_timeline_forgotten_v1").fetchone(), (0,))

    def test_restore_is_diagnostic_without_current_authority_and_cannot_resurrect_forget(self):
        self.assertEqual(self.writer.confirm(self.writer.preview(self.request), self.request), "committed")
        copy_path = self.path.with_name("restored-fixture.sqlite")
        copy = self.enterContext(closing(sqlite3.connect(copy_path, isolation_level=None)))
        self.conn.backup(copy)
        store = MemoryTimelineStore(copy, authorize=lambda *_: True, clock=lambda: self.now)
        w = self.request.write
        scope = w.namespace, w.fact
        forget = replace(self.request, write=TimelineWrite(
            w.principal, w.session, *scope, "op-forget", "forget",
        ))
        token = self.writer.preview(forget, resolve_forget=lambda *_: (scope,))
        self.assertEqual(self.writer.confirm(token, forget), "committed")
        current = self.adapter(self.connection(), "one")
        self.assertIsNone(current.read_receipt(self.request))
        self.assertEqual(current.read_receipt(forget), "forgotten")
        cutoff = dict(effective_as_of=self.now, known_as_of=self.now)
        self.assertIsNone(current._store.select(*scope, **cutoff))
        self.assertEqual(store.select(*scope, **cutoff).record_id, "E1")
        binding = RestoreBinding(self.identity, "restore-one")
        self.assertEqual(reconcile_fixture_withdrawals(
            current._store, store, binding=binding, attest_current=lambda *_: False,
        ), "diagnostic_only")

        def exact(authority, target, operation):
            return (authority is current._db and authority.in_transaction
                    and target is copy and operation is binding)

        self.assertEqual(reconcile_fixture_withdrawals(
            current._store, store, binding=binding, attest_current=exact,
        ), "reconciled_fixture")
        self.assertIsNone(store.select(*scope, **cutoff))
        self.assertEqual(self.conn.execute("SELECT action FROM fixture_memory_invalidations").fetchall(),
                         [("forget",)])
