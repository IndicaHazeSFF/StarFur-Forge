from contextlib import closing
from dataclasses import replace
from hashlib import sha256
import multiprocessing
import os
from pathlib import Path
import sqlite3
import tempfile
import unittest

from pipeline.memory_disclosure_gate import Disclosure, DisposableDisclosureGate


_BODY = b"synthetic protected packet"
_REQUEST = Disclosure("one-shot", "fixture-scope", 1, "fake-route", sha256(_BODY).hexdigest(), "a" * 64)


def _gate(path, current_audience=lambda: "a" * 64):
    return DisposableDisclosureGate(lambda: sqlite3.connect(path, timeout=4), current_audience=current_audience)


def _send(path, allow_send, entered, allow_finish, done, mode):
    def emit(request, body):
        if request != _REQUEST or body != _BODY:
            return False
        entered.set()
        if mode == "crash":
            os._exit(72)
        return allow_finish.wait(4)

    if allow_send.wait(4):
        done.send(_gate(path).send(_REQUEST, _BODY, emit))
    done.close()


def _revoke(path, started, done):
    started.set()
    done.send(_gate(path).revoke(scope=_REQUEST.scope, revision=_REQUEST.revision))
    done.close()


class MemoryDisclosureGateTests(unittest.TestCase):
    def setUp(self):
        root = Path(self.enterContext(tempfile.TemporaryDirectory(prefix="sf-m06-")))
        self.path = root / "fixture.sqlite"
        self.gate = _gate(self.path)
        self.gate.initialize_fixture(_REQUEST.scope, _REQUEST.route, audience=_REQUEST.audience)
        self.ctx = multiprocessing.get_context("spawn")

    def start(self, target, *args):
        rx, tx = self.ctx.Pipe(duplex=False)
        # Sender takes an additional mode after its result pipe.
        final = (*args[:-1], tx, args[-1]) if target is _send else (*args, tx)
        process = self.ctx.Process(target=target, args=(self.path, *final))
        process.start()
        tx.close()

        def cleanup():
            if process.is_alive():
                process.terminate()
            process.join(5)
            process.close()
            rx.close()

        self.addCleanup(cleanup)
        return process, rx

    def result(self, pipe):
        self.assertTrue(pipe.poll(6), "fixture worker timed out")
        return pipe.recv()

    def forbidden(self, *args):
        # The gate intentionally redacts callback exceptions. Record attempts
        # outside it so a wrongly invoked callback cannot look like a pass.
        self.unexpected += 1
        return False

    def test_changed_audience_between_reservation_and_emission_burns_request(self):
        self.unexpected = 0
        observations = iter([_REQUEST.audience, "b" * 64])
        gate = _gate(self.path, lambda: next(observations))
        self.assertEqual(gate.send(_REQUEST, _BODY, self.forbidden), "denied")
        self.assertEqual(self.gate.send(_REQUEST, _BODY, self.forbidden), "denied")
        self.assertEqual(self.unexpected, 0)

    def test_changed_audience_after_release_claim_cannot_replay_even_if_restored(self):
        self.unexpected = 0
        self.assertEqual(self.gate.send(_REQUEST, _BODY, lambda *_: True), "sent")
        observations = iter([_REQUEST.audience, "b" * 64])
        gate = _gate(self.path, lambda: next(observations))
        self.assertEqual(gate.release(_REQUEST, b"fixture answer", self.forbidden), "denied")
        self.assertEqual(self.gate.release(_REQUEST, b"fixture answer", self.forbidden), "denied")
        self.assertEqual(self.unexpected, 0)

    def test_matching_foreign_claim_and_observation_cannot_replace_policy_or_receipt(self):
        self.unexpected = 0
        other = replace(_REQUEST, audience="b" * 64)
        foreign = _gate(self.path, lambda: other.audience)
        self.assertEqual(foreign.send(other, _BODY, self.forbidden), "denied")
        self.assertEqual(self.gate.send(_REQUEST, _BODY, lambda *_: True), "sent")
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("UPDATE policy SET audience=?", (other.audience,))
        self.assertEqual(foreign.release(other, b"fixture answer", self.forbidden), "denied")
        self.assertNotIn(_REQUEST.audience, repr(_REQUEST))
        self.assertEqual(self.unexpected, 0)

    def test_absent_invalid_or_failed_observation_never_defaults_to_owner(self):
        self.unexpected = 0
        def unavailable():
            raise RuntimeError("private observation")
        for observe in (lambda: None, lambda: True, lambda: "bad", unavailable):
            gate = _gate(self.path, observe)
            self.assertEqual(gate.send(_REQUEST, _BODY, self.forbidden), "denied")
        self.assertEqual(self.gate.send(_REQUEST, _BODY, lambda *_: True), "sent")
        self.assertEqual(_gate(self.path, unavailable).release(_REQUEST, b"reply", self.forbidden), "denied")
        self.assertEqual(self.unexpected, 0)

    def test_revocation_wins_after_sender_is_staged(self):
        self.unexpected = 0
        allow_send, entered, finish, revoke_started = [self.ctx.Event() for _ in range(4)]
        _, send = self.start(_send, allow_send, entered, finish, "normal")
        _, revoked = self.start(_revoke, revoke_started)
        self.assertTrue(self.result(revoked))
        allow_send.set()
        self.assertEqual(self.result(send), "denied")
        self.assertFalse(entered.is_set())
        self.assertEqual(self.gate.release(_REQUEST, b"fixture answer", self.forbidden), "denied")
        self.assertEqual(self.unexpected, 0)

    def test_send_wins_revocation_then_blocks_release(self):
        self.unexpected = 0
        allow_send, entered, finish, revoke_started = [self.ctx.Event() for _ in range(4)]
        allow_send.set()
        _, send = self.start(_send, allow_send, entered, finish, "normal")
        self.assertTrue(entered.wait(4))
        _, revoked = self.start(_revoke, revoke_started)
        self.assertTrue(revoke_started.wait(4))
        self.assertFalse(revoked.poll(0.05), "revocation overtook protected emission")
        finish.set()
        self.assertEqual(self.result(send), "sent")
        self.assertTrue(self.result(revoked))
        self.assertEqual(self.gate.release(_REQUEST, b"fixture answer", self.forbidden), "denied")
        self.assertEqual(self.gate.send(_REQUEST, _BODY, self.forbidden), "denied")
        self.assertEqual(self.unexpected, 0)

    def test_crash_during_emission_keeps_a_non_replayable_claim(self):
        self.unexpected = 0
        allow, entered, finish = [self.ctx.Event() for _ in range(3)]
        allow.set()
        process, _ = self.start(_send, allow, entered, finish, "crash")
        process.join(6)
        self.assertEqual(process.exitcode, 72)
        self.assertTrue(entered.is_set())
        self.assertEqual(self.gate.send(_REQUEST, _BODY, self.forbidden), "denied")
        self.assertEqual(self.gate.release(_REQUEST, b"fixture answer", self.forbidden), "denied")
        self.assertEqual(self.unexpected, 0)

    def test_exact_binding_and_one_shot_completed_release(self):
        self.unexpected = 0
        for changes in ({"revision": 2}, {"route": "different"}, {"scope": "other"}):
            self.assertEqual(self.gate.send(replace(_REQUEST, **changes), _BODY, self.forbidden), "denied")
        self.assertEqual(self.gate.send(_REQUEST, b"wrong", self.forbidden), "denied")
        outbound, visible = [], []
        self.assertEqual(self.gate.send(_REQUEST, _BODY, lambda *args: not outbound.append(args)), "sent")
        self.assertEqual(outbound, [(_REQUEST, _BODY)])
        self.assertEqual(self.gate.release(
            _REQUEST, b"fixture answer", lambda *args: not visible.append(args),
        ), "released")
        self.assertEqual(visible, [(_REQUEST, b"fixture answer")])
        self.assertEqual(self.gate.release(_REQUEST, b"fixture answer", self.forbidden), "denied")
        self.assertEqual(self.unexpected, 0)

    def test_route_revision_change_blocks_old_release_without_waiting_for_inference(self):
        self.unexpected = 0
        self.assertEqual(self.gate.send(_REQUEST, _BODY, lambda *_: True), "sent")
        self.assertTrue(self.gate.replace_route(
            scope=_REQUEST.scope, revision=_REQUEST.revision, route=_REQUEST.route,
        ))
        self.assertEqual(self.gate.release(_REQUEST, b"fixture answer", self.forbidden), "denied")
        self.assertEqual(self.unexpected, 0)

    def test_interrupted_send_or_publication_is_not_retried(self):
        self.unexpected = 0

        def timeout(*args):
            raise TimeoutError

        self.assertEqual(self.gate.send(_REQUEST, _BODY, timeout), "unknown")
        self.assertEqual(self.gate.send(_REQUEST, _BODY, self.forbidden), "denied")
        self.assertEqual(self.gate.release(_REQUEST, b"fixture answer", self.forbidden), "denied")
        other = replace(_REQUEST, request_id="different")
        self.assertEqual(self.gate.send(other, _BODY, lambda *_: True), "sent")
        self.assertEqual(self.gate.release(other, b"fixture answer", timeout), "unknown")
        self.assertEqual(self.gate.release(other, b"fixture answer", self.forbidden), "denied")
        self.assertEqual(self.unexpected, 0)
