from dataclasses import replace
from datetime import datetime, timezone
import json
import unittest

from pipeline.memory_reappraisal_context import (
    Evidence, ReadBinding, ReadState, ReappraisalSnapshot, project_reappraisal,
)


class ReappraisalContextTests(unittest.TestCase):
    def setUp(self):
        self.monday = datetime(2042, 1, 6, tzinfo=timezone.utc)
        self.friday = datetime(2042, 1, 10, tzinfo=timezone.utc)
        self.grant = ReadBinding("owner-1", "session-1", "murr", "backup", "policy-1", "route-1")
        self.state = ReadState(self.grant, "local_terminal", True, True, True, True)
        self.event = Evidence("request", self.monday, self.monday, "A backup was requested.", True)
        self.reading = Evidence("reappraised", self.friday, self.friday, 'I now value the "backup".', True)
        self.trigger = Evidence("rescue", self.friday, self.friday, "The backup restored the edit.", True)
        self.snapshot = ReappraisalSnapshot(1, self.grant, self.friday, self.friday,
                                          self.event, self.reading, self.trigger, "request", "rescue", False)

    def project(self, **changes):
        return project_reappraisal(self.grant, **({
            "at_read": self.state, "before_submit": self.state, "snapshot": self.snapshot,
            "effective_as_of": self.friday, "known_as_of": self.friday,
        } | changes))

    def test_projection_labels_sources_and_declares_non_replay_controls(self):
        packet = self.project()
        data = json.loads(packet.data)
        self.assertEqual(data["observed_event"]["id"], "request")
        self.assertEqual(data["subjective_reading"]["text"], self.reading.text)
        self.assertEqual(data["later_observed_event"]["id"], "rescue")
        self.assertNotIn("owner-1", packet.data)
        self.assertNotIn("backup", repr(packet))
        self.assertTrue(packet.buffer_reply)
        self.assertFalse(packet.replay_exchange or packet.extract_proposal or packet.trace_content
                         or packet.allow_fallback_or_retry)

    def test_each_ingress_and_scope_transition_denies_at_both_checks(self):
        for field, value in (
            ("ingress", "shared_api"), ("enrolled", False), ("opted_in", False),
            ("ordinary_chat", False), ("local_route_attested", False), ("enrolled", 1),
        ):
            for check in ("at_read", "before_submit"):
                with self.subTest(field=field, check=check):
                    self.assertIsNone(self.project(**{check: replace(self.state, **{field: value})}))
        for field in ("owner", "session", "persona", "timeline", "policy_revision", "route_revision"):
            with self.subTest(field=field):
                changed = replace(self.grant, **{field: "changed"})
                self.assertIsNone(self.project(before_submit=replace(self.state, binding=changed)))
                self.assertIsNone(self.project(snapshot=replace(self.snapshot, binding=changed)))

    def test_independent_cutoffs_and_historical_reading(self):
        for field in ("effective_as_of", "known_as_of"):
            with self.subTest(field=field):
                cutoff = {field: self.monday}
                self.assertIsNone(self.project(snapshot=replace(self.snapshot, **cutoff), **cutoff))
        historical = replace(self.snapshot, effective_as_of=self.monday, known_as_of=self.monday,
                             reading=Evidence("first", self.monday, self.monday, "I felt doubted.", True),
                             trigger=None, trigger_ref=None)
        result = self.project(snapshot=historical, effective_as_of=self.monday, known_as_of=self.monday)
        self.assertEqual(json.loads(result.data)["subjective_reading"]["id"], "first")
        self.assertNotIn("rescue", result.data)

    def test_missing_revoked_forgotten_or_malformed_never_returns_partial_content(self):
        for snapshot in (
            None, replace(self.snapshot, forgotten=True), replace(self.snapshot, version=True),
            replace(self.snapshot, version=2), replace(self.snapshot, trigger=None),
            replace(self.snapshot, trigger_ref="wrong"), replace(self.snapshot, event_ref="wrong"),
            replace(self.snapshot, reading=replace(self.reading, text="bad\ncontrol")),
            replace(self.snapshot, reading=replace(self.reading, text="é" * 400)),
        ):
            with self.subTest(kind=type(snapshot).__name__):
                self.assertIsNone(self.project(snapshot=snapshot))
        for field in ("event", "reading", "trigger"):
            with self.subTest(withdrawn=field):
                denied = replace(getattr(self.snapshot, field), visible=False)
                self.assertIsNone(self.project(snapshot=replace(self.snapshot, **{field: denied})))
