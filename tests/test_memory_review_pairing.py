from contextlib import closing
from dataclasses import replace
from datetime import datetime, timezone
import sqlite3
import unittest

from pipeline.memory_review_pairing import SyntheticMemoryReviewPairing
from pipeline.memory_timeline_authority import LocalTimelineWriteBridge, TimelineWrite
from pipeline.memory_timeline_store import MemoryTimelineStore, TimelineDenied


class MemoryReviewPairingTests(unittest.TestCase):
    def setUp(self):
        self.db = self.enterContext(closing(sqlite3.connect(":memory:")))
        self.now = 0
        at = datetime(2042, 1, 1, tzinfo=timezone.utc)
        self.scope = ("demo-persona", "resource-schema")
        self.store = MemoryTimelineStore(
            self.db, authorize=lambda action, *scope: scope == self.scope, clock=lambda: at,
        )
        self.store.initialize()
        bridge = LocalTimelineWriteBridge(
            self.store, principal="operator", session="cli1", namespace=self.scope[0],
            fact=self.scope[1], clock=lambda: self.now,
        )
        self.request = TimelineWrite(
            "operator", "cli1", *self.scope, "op1", "append", "E1", at,
            "fixture:starfur-adventure-resource-schema-v2",
        )
        self.pairing = SyntheticMemoryReviewPairing(bridge, self.request, clock=lambda: self.now)

    def count(self):
        return self.db.execute("SELECT count(*) FROM memory_timeline_evidence_v1").fetchone()[0]

    def test_pair_and_preview_are_not_writes_and_apply_is_once_only(self):
        code = self.pairing.issue()
        cap = self.pairing.pair(code, client_instance="browser1")
        with self.assertRaises(TimelineDenied):
            self.pairing.pair(code, client_instance="browser2")
        with self.assertRaises(TimelineDenied):
            self.pairing.apply(cap, cap, self.request, client_instance="browser1")
        preview = self.pairing.preview(cap, client_instance="browser1")
        self.assertEqual(self.count(), 0)
        self.assertEqual(self.pairing.apply(cap, preview.ticket, preview.request,
                                          client_instance="browser1").record_id, "E1")
        with self.assertRaises(TimelineDenied):
            self.pairing.apply(cap, preview.ticket, preview.request, client_instance="browser1")
        self.assertEqual(self.count(), 1)

    def test_substitution_and_previous_preview_fail_before_write(self):
        cap = self.pairing.pair(self.pairing.issue(), client_instance="browser1")
        with self.assertRaises(TimelineDenied):
            self.pairing.preview(cap, client_instance="browser2")
        stale = self.pairing.preview(cap, client_instance="browser1")
        current = self.pairing.preview(cap, client_instance="browser1")
        for ticket, request in (
            (stale.ticket, self.request),
            (current.ticket, replace(self.request, evidence_ref="fixture:unreviewed")),
            (current.ticket, replace(self.request, fact="other")),
        ):
            with self.assertRaises(TimelineDenied):
                self.pairing.apply(cap, ticket, request, client_instance="browser1")
        self.assertEqual(self.count(), 0)

    def test_expiry_and_revocation(self):
        cap = self.pairing.pair(self.pairing.issue(), client_instance="browser1")
        preview = self.pairing.preview(cap, client_instance="browser1")
        self.now = 60
        with self.assertRaises(TimelineDenied):
            self.pairing.apply(cap, preview.ticket, self.request, client_instance="browser1")
        self.pairing.revoke()
        with self.assertRaises(TimelineDenied):
            self.pairing.issue()
        self.assertEqual(self.count(), 0)

    def test_expired_unclaimed_code_is_refused(self):
        code = self.pairing.issue()
        self.now = 60
        with self.assertRaises(TimelineDenied):
            self.pairing.pair(code, client_instance="browser1")
        self.assertEqual(self.count(), 0)

    def test_revoke_live_pair_blocks_unexpired_preview(self):
        cap = self.pairing.pair(self.pairing.issue(), client_instance="browser1")
        preview = self.pairing.preview(cap, client_instance="browser1")
        self.pairing.revoke()
        with self.assertRaises(TimelineDenied):
            self.pairing.apply(cap, preview.ticket, self.request, client_instance="browser1")
        self.assertEqual(self.count(), 0)
