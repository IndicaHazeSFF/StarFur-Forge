from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from dataclasses import replace
from datetime import datetime, timezone
import sqlite3
from threading import Event
import unittest

from pipeline.memory_timeline_authority import LocalTimelineWriteBridge, TimelineWrite
from pipeline.memory_timeline_store import MemoryTimelineStore, TimelineDenied


class TimelineAuthorityTests(unittest.TestCase):
    def setUp(self):
        self.db = self.enterContext(closing(sqlite3.connect(":memory:", check_same_thread=False)))
        self.now = 0
        self.at = datetime(2042, 1, 1, tzinfo=timezone.utc)
        self.entered = Event()
        self.release = Event()
        self.pause_write = False
        self.store = MemoryTimelineStore(self.db, authorize=self.allow, clock=lambda: self.at)
        self.store.initialize()
        self.bridge = LocalTimelineWriteBridge(
            self.store, principal="operator", session="cli-1", namespace="murr", fact="token",
            clock=lambda: self.now,
        )
        self.write = TimelineWrite("operator", "cli-1", "murr", "token", "op1", "append",
                                   "E-1", self.at, "fixture:source")

    def allow(self, action, namespace, fact):
        if self.pause_write and action == "append":
            self.entered.set()
            if not self.release.wait(5):
                raise TimeoutError("fixture did not release the writer")
        return namespace == "murr" and fact == "token"

    def count(self):
        return self.db.execute("SELECT count(*) FROM memory_timeline_evidence_v1").fetchone()[0]

    def test_exact_binding_and_replay_check(self):
        token = self.bridge.confirm(self.write)
        for field, changed in (("principal", "other"), ("session", "cli-2"),
                               ("namespace", "other"), ("fact", "key"),
                               ("operation", "op2"), ("evidence_ref", "fixture:tampered")):
            with self.subTest(field=field), self.assertRaises(TimelineDenied):
                self.bridge.execute(token, replace(self.write, **{field: changed}))
        self.assertEqual(self.count(), 0)
        self.assertEqual(self.bridge.execute(token, self.write), self.bridge.execute(token, self.write))
        self.assertEqual(self.count(), 1)
        self.bridge.revoke()
        with self.assertRaises(TimelineDenied):
            self.bridge.execute(token, self.write)

    def test_expired_confirmation_and_revoke_before_commit_never_write(self):
        expired = self.bridge.confirm(self.write)
        self.now = 120
        with self.assertRaises(TimelineDenied):
            self.bridge.execute(expired, self.write)
        fresh = self.bridge.confirm(self.write)
        self.bridge.revoke()
        with self.assertRaises(TimelineDenied):
            self.bridge.execute(fresh, self.write)
        self.assertEqual(self.count(), 0)

    def test_commit_then_revoke_orders_both_while_writer_is_in_transaction(self):
        self.pause_write = True
        token = self.bridge.confirm(self.write)
        revoking = Event()

        def revoke():
            revoking.set()
            self.bridge.revoke()

        with ThreadPoolExecutor(max_workers=2) as pool:
            saved = pool.submit(self.bridge.execute, token, self.write)
            try:
                self.assertTrue(self.entered.wait(5))
                revoked = pool.submit(revoke)
                self.assertTrue(revoking.wait(5))
                self.assertFalse(revoked.done())
            finally:
                self.release.set()
            self.assertEqual(saved.result(timeout=5).record_id, "E-1")
            revoked.result(timeout=5)
        self.assertEqual(self.count(), 1)
        with self.assertRaises(TimelineDenied):
            self.bridge.execute(token, self.write)

    def test_forget_needs_its_own_confirmation_and_denies_old_append_replay(self):
        token = self.bridge.confirm(self.write)
        self.bridge.execute(token, self.write)
        forget = TimelineWrite("operator", "cli-1", "murr", "token", "op2", "forget")
        with self.assertRaises(TimelineDenied):
            self.bridge.execute(token, forget)
        self.bridge.execute(self.bridge.confirm(forget), forget)
        with self.assertRaises(TimelineDenied):
            self.bridge.execute(token, self.write)
