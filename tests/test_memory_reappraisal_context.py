from contextlib import contextmanager
from dataclasses import replace
from datetime import datetime, timezone
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from pipeline.assistant import AssistantConfig, AssistantSession
from pipeline.roleplay import RoleplaySessionState
from pipeline.memory_reappraisal_context import (
    Evidence, HistoricalRecallIntent, ReadBinding, ReadState, ReappraisalSnapshot,
    decide_historical_recall, project_reappraisal,
)
from pipeline.memory_reappraisal_trial import ReplyEvent, run_reappraisal_trial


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

    def run_trial(self, transport, *, current=None):
        return run_reappraisal_trial(
            self.grant, at_read=self.state, current_state=current or (lambda: self.state),
            snapshot=self.snapshot, effective_as_of=self.friday, known_as_of=self.friday,
            open_reply=transport,
        )

    def decide(self, intent, **overrides):
        return decide_historical_recall(intent, **({
            "grant": self.grant, "at_read": self.state, "before_submit": self.state,
            "snapshot": self.snapshot,
        } | overrides))

    def test_only_explicit_intent_consumes_the_request(self):
        self.assertIsNone(self.decide(None))
        # Raw prose cannot turn itself into a protected read.
        raw = self.decide("How did you feel on Friday?")
        self.assertEqual((raw.disposition, raw.packet), ("no_evidence", None))

    def test_unresolved_cutoffs_clarify_without_a_packet_or_disclosure(self):
        for intent in (HistoricalRecallIntent(None, self.friday),
                       HistoricalRecallIntent(self.friday, None),
                       HistoricalRecallIntent(None, None)):
            result = self.decide(intent)
            self.assertEqual((result.disposition, result.packet), ("clarify", None))
            self.assertIn("Which point in time", result.local_reply)
            self.assertNotIn(self.event.text, result.local_reply)
        bad = self.decide(HistoricalRecallIntent(datetime(2042, 1, 10), None))
        self.assertEqual((bad.disposition, bad.packet), ("no_evidence", None))

    def test_resolved_intent_reuses_protected_projection(self):
        result = self.decide(HistoricalRecallIntent(self.friday, self.friday))
        self.assertEqual((result.disposition, result.packet), ("eligible_packet", self.project()))
        self.assertIsNone(result.local_reply)
        self.assertNotIn(self.event.text, repr(result))
        self.assertFalse(result.packet.allow_fallback_or_retry or result.packet.replay_exchange)

    def test_denied_stale_forgotten_and_empty_are_indistinguishable(self):
        intent = HistoricalRecallIntent(self.friday, self.friday)
        absent = self.decide(intent, snapshot=None)
        self.assertEqual((absent.disposition, absent.packet), ("no_evidence", None))
        self.assertIn("don't have available evidence", absent.local_reply)
        for reason, changes in (
            ("wrong owner", {"grant": replace(self.grant, owner="other-owner")}),
            ("revoked", {"before_submit": replace(self.state, opted_in=False)}),
            ("stale policy", {"before_submit": replace(
                self.state, binding=replace(self.grant, policy_revision="policy-2"))}),
            ("stale route", {"at_read": replace(
                self.state, binding=replace(self.grant, route_revision="route-0"))}),
            ("wrong cutoff", {"snapshot": replace(self.snapshot, known_as_of=self.monday)}),
            ("forgotten", {"snapshot": replace(self.snapshot, forgotten=True)}),
            ("withdrawn", {"snapshot": replace(self.snapshot, reading=replace(self.reading, visible=False))}),
        ):
            with self.subTest(reason=reason):
                self.assertEqual(self.decide(intent, **changes), absent)
        self.assertEqual(self.decide(HistoricalRecallIntent(None, None),
                                     at_read=replace(self.state, enrolled=False)), absent)

    def test_stale_policy_or_route_never_opens_transport(self):
        def forbidden(_):
            self.fail("sent a request on a stale route")

        for field in ("policy_revision", "route_revision", "session"):
            refreshed = replace(self.state, binding=replace(self.grant, **{field: "changed"}))
            submissions = []

            def opened(packet):
                submissions.append(packet)
                return forbidden(packet)

            result = self.run_trial(opened, current=lambda: refreshed)
            self.assertEqual(result.status, "unavailable")
            self.assertIsNone(result.reply)
            self.assertEqual(submissions, [])

    def test_completed_reply_visible_once_after_cleanup(self):
        operations = []

        @contextmanager
        def transport(packet):
            operations.append("open")
            self.assertIn("rescue", packet.data)
            self.assertFalse(packet.replay_exchange or packet.extract_proposal or packet.trace_content
                             or packet.allow_fallback_or_retry)
            try:
                yield iter((ReplyEvent("synthetic "), ReplyEvent("answer", finished=True)))
            finally:
                operations.append("closed")

        result = self.run_trial(transport)
        self.assertEqual(operations, ["open", "closed"])
        self.assertEqual((result.status, result.reply), ("completed", "synthetic answer"))
        self.assertNotIn("answer", repr(result))

    def test_partial_reply_not_released_after_interruption_timeout_or_cleanup_failure(self):
        for error, expected, fail_on_close in (
            (KeyboardInterrupt, "interrupted", False),
            (TimeoutError, "timed_out", False),
            (RuntimeError, "failed", True),
        ):
            with self.subTest(error=error):
                operations = []

                def fragments():
                    yield ReplyEvent("protected fragment", finished=fail_on_close)
                    if not fail_on_close:
                        raise error("protected details")

                @contextmanager
                def transport(_):
                    operations.append("open")
                    try:
                        yield fragments()
                    finally:
                        operations.append("closed")
                        if fail_on_close:
                            raise error("protected details")

                result = self.run_trial(transport)
                self.assertEqual(operations, ["open", "closed"])
                self.assertEqual(result.status, expected)
                self.assertIsNone(result.reply)
                self.assertNotIn("protected", repr(result))

    def test_invalid_streams_do_not_release_a_reply(self):
        for events in (
            (ReplyEvent("missing terminal"),),
            (ReplyEvent("a", True), ReplyEvent("b", True)),
            (ReplyEvent("é" * 3000, True),),
            (ReplyEvent(),) * 257,
        ):
            with self.subTest(length=len(events)):
                @contextmanager
                def transport(_):
                    yield iter(events)

                result = self.run_trial(transport)
                self.assertEqual((result.status, result.reply), ("invalid_reply", None))

    def test_context_manager_cannot_hide_a_stream_error_and_release_reply(self):
        def events():
            yield ReplyEvent("protected fragment", True)
            raise TimeoutError()

        @contextmanager
        def transport(_):
            try:
                yield events()
            except TimeoutError:
                pass

        result = self.run_trial(transport)
        self.assertEqual((result.status, result.reply), ("invalid_reply", None))

    def run_session_trial(self, *, outcome="success"):
        root = Path(self.enterContext(tempfile.TemporaryDirectory(prefix="sf-m03-")))
        cfg = AssistantConfig("fixture", root / "persona.md", root / "policy.md",
                              "personal", 8, 2, "off", "off", adventure_root=root)
        def forbidden(*args, **kwargs):
            self.fail("Protected recall touched ordinary session callbacks")

        session = AssistantSession(cfg, "Murr", chat=forbidden, policy="Fixture only",
                                   memory_creator=forbidden, proposal_creator=forbidden,
                                   stream=True, stream_writer=forbidden)
        for name in ("_context_plan", "_proposal"):
            self.enterContext(patch.object(session, name, side_effect=forbidden))
        self.enterContext(patch.object(session.trace, "record", side_effect=forbidden))
        neutral = {"role": "assistant", "content": "Unrelated fixture history."}
        session.messages.append(neutral.copy())
        runtime = session.persona_runtime_state
        grant = replace(self.grant, session=session.resident_selection_id,
                        persona=session.persona_state.persona_id)
        state = replace(self.state, binding=grant)
        snapshot = replace(self.snapshot, binding=grant)
        intent = HistoricalRecallIntent(None if outcome == "clarify" else self.friday, self.friday)
        calls = []
        packets = []
        bound = []

        def read(binding, question):
            bound.append((binding, question))
            calls.append("check")
            if outcome == "revoked" and calls.count("check") == 2:
                return replace(state, opted_in=False)
            if outcome == "withdrawn_before_release" and calls.count("check") == 3:
                return replace(state, opted_in=False)
            return state

        def resolve(binding, question):
            bound.append((binding, question))
            calls.append("resolve")
            if outcome == "persona_changed":
                session.resident_selection_id = "changed"
            return snapshot

        def fragments():
            yield ReplyEvent("private fragment")
            if outcome == "timeout":
                raise TimeoutError
            if outcome == "interrupt":
                raise KeyboardInterrupt
            if outcome == "failure":
                raise RuntimeError("private exception")
            yield ReplyEvent(" completed", True)

        @contextmanager
        def transport(binding, question, packet):
            bound.append((binding, question))
            calls.append("open")
            packets.append(packet)
            try:
                yield fragments()
            finally:
                calls.append("closed")

        if outcome == "wrong_session":
            grant = replace(grant, session="wrong-session")
        if outcome == "roleplay":
            session.roleplay_state = replace(RoleplaySessionState.inactive(), active=True)
        result = session.detached_historical_recall(
            intent, grant=grant, read_state=read, resolve=resolve, open_reply=transport,
        )
        self.assertEqual(session.messages, [neutral])
        self.assertIs(session.persona_runtime_state, runtime)
        self.assertIsNone(session.last_turn_diagnostics)
        self.assertTrue(all(b is grant and q is intent for b, q in bound))
        self.assertTrue(all(not p.replay_exchange and not p.allow_fallback_or_retry for p in packets))
        return result, calls

    def test_session_publishes_only_one_complete_detached_reply(self):
        result, calls = self.run_session_trial()
        self.assertEqual((result.status, result.reply), ("completed", "private fragment completed"))
        self.assertEqual(calls, ["check", "resolve", "check", "open", "closed", "check"])

    def test_session_never_sends_stale_ambiguous_or_ineligible_request(self):
        for outcome, status, expected in (
            ("wrong_session", "no_evidence", []),
            ("roleplay", "no_evidence", []),
            ("clarify", "clarify", ["check"]),
            ("persona_changed", "no_evidence", ["check", "resolve", "check"]),
            ("revoked", "no_evidence", ["check", "resolve", "check"]),
        ):
            with self.subTest(outcome=outcome):
                result, calls = self.run_session_trial(outcome=outcome)
                self.assertEqual((result.status, calls), (status, expected))
                self.assertNotIn("private", result.reply)

    def test_session_discards_partial_or_no_longer_eligible_reply(self):
        for outcome, status in (("timeout", "timed_out"), ("interrupt", "interrupted"),
                                ("failure", "failed"), ("withdrawn_before_release", "no_evidence")):
            with self.subTest(outcome=outcome):
                result, calls = self.run_session_trial(outcome=outcome)
                self.assertEqual(result.status, status)
                self.assertEqual(calls.count("open"), 1)
                self.assertEqual(calls.count("closed"), 1)
                self.assertNotIn("private", result.reply or "")
