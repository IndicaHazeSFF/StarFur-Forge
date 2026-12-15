"""Default-off terminal rehearsal for fictional historical recall only."""

import argparse
from contextlib import closing, contextmanager
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from hashlib import sha256
import json
from pathlib import Path
import sqlite3
import sys
from tempfile import TemporaryDirectory

from pipeline.memory_disclosure_gate import Disclosure, DisposableDisclosureGate
from pipeline.memory_local_owner import (
    LocalOwnerAttestation, LocalOwnerIdentity, begin_enrollment_session,
    propose_enrollment_change, recall_audience_key,
)
from pipeline.memory_reappraisal_context import HistoricalRecallIntent, ReadBinding, ReadState
from pipeline.memory_reappraisal_trial import ReplyEvent, run_detached_recall
from pipeline.memory_recall_snapshot import persona_namespace, resolve_fixture_recall
from pipeline.memory_timeline_store import MemoryTimelineStore
from pipeline.protected_route_attestation import (
    ObservedProtectedRoute, ProtectedRouteExpectation, admit_protected_route,
)


_CASES = {
    "then": ("complete", 1),
    "now": ("complete", 1),
    "no-history": ("no_evidence", 0),
    "withdrawn": ("send_denied", 0),
    "withdraw-after-send": ("release_denied", 1),
    "route-swap": ("send_denied", 0),
    "chat-swap": ("send_denied", 0),
    "persona-swap": ("send_denied", 0),
    "reselect-after-send": ("release_denied", 1),
    "interrupted": ("interrupted", 1),
}
_SCOPE = "fictional-backup"
_THEN = datetime(2042, 1, 6, tzinfo=timezone.utc)
_NOW = _THEN + timedelta(days=4)
_CONTROLS = frozenset({"context_cap", "output_cap", "deadline", "bounded_send"})
_ROUTE = ProtectedRouteExpectation(
    "historical-recall", "fake", "fixture-sender", "fixture-model", "a" * 64,
    "127.0.0.1", 11434, "fixture-route", _CONTROLS, (4096, 256, 2000, 200),
)
_OWNER = LocalOwnerIdentity("wsl", "fictional-namespace", "fixture-owner", "fixture-install", "fixture-store")
_PROOF = LocalOwnerAttestation(_OWNER, "fixture-session", "local_terminal", True, True)


def _attest(route):
    return admit_protected_route(route, ObservedProtectedRoute(
        route, (route.host, route.port), True, True, True, True, True, True, route.controls,
    ))


def _seed(db, grant, include_history):
    instant = _THEN
    store = MemoryTimelineStore(db, authorize=lambda *_: True, clock=lambda: instant)
    store.initialize()
    db.execute("""CREATE TABLE fixture_recall_sources (
        owner TEXT, persona TEXT, timeline TEXT, id TEXT, kind TEXT, effective_at TEXT, known_at TEXT,
        body TEXT, event_ref TEXT, trigger_ref TEXT, requires_trigger INTEGER, visible INTEGER,
        PRIMARY KEY (owner, persona, timeline, id)
    )""")
    if not include_history:
        return
    ns = persona_namespace(grant.owner, grant.persona)
    store.append(ns, _SCOPE, operation="note-then", record_id="entry-then",
                 effective_at=_THEN, evidence_ref="reading-then")
    instant = _NOW
    store.append(ns, _SCOPE, operation="note-now", record_id="entry-now",
                 effective_at=_NOW, evidence_ref="reading-now")
    for key, kind, at, body, event, trigger in (
        ("event", "event", _THEN, "A backup was requested.", None, None),
        ("reading-then", "reading", _THEN, "I felt doubted.", "event", None),
        ("reading-now", "reading", _NOW, "I appreciate having a way back.", "event", "trigger"),
        ("trigger", "trigger", _NOW, "The backup saved the work after the edit failed.", None, None),
    ):
        db.execute("INSERT INTO fixture_recall_sources VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1)",
                   (grant.owner, grant.persona, grant.timeline, key, kind, at.isoformat(),
                    at.isoformat(), body, event, trigger, int(trigger is not None)))


def _run(case, root):
    path = root / "recall-fixture.sqlite"

    def connect():
        return sqlite3.connect(path, timeout=0.2, isolation_level=None)

    enrollment = propose_enrollment_change(None, replace(_PROOF, confirmed_action="enroll"), action="enroll")
    owner_session = begin_enrollment_session(enrollment, replace(_PROOF, confirmed_action="enable_session"))
    route = _attest(_ROUTE)
    binding = ReadBinding(_OWNER.account, _PROOF.session, "murr", _SCOPE, "1", route.key())
    proof = _PROOF
    persona = "murr"
    selection = "selection-1"

    def current_audience():
        return recall_audience_key(owner_session, enrollment, proof, persona=persona, selection=selection)

    audience = current_audience()
    gate = DisposableDisclosureGate(connect, current_audience=current_audience)
    gate.initialize_fixture(_SCOPE, route.key(), audience=audience)
    with closing(connect()) as seed:
        _seed(seed, binding, case != "no-history")

    def state_from(db, grant):
        revision, route_key, active, allowed = db.execute(
            "SELECT revision, route, active, audience FROM policy"
        ).fetchone()
        local = route_key == route.key()
        return ReadState(replace(binding, policy_revision=str(revision), route_revision=route_key),
                         "local_terminal", allowed == audience == current_audience(),
                         active == 1, True, local)

    def state(grant, _):
        with closing(connect()) as db:
            return state_from(db, grant)

    def resolve(grant, intent):
        # A new read-only connection, never the fixture writer or an installed path.
        with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)) as db:
            store = MemoryTimelineStore(db, authorize=lambda *_: True, clock=lambda: _NOW)
            return resolve_fixture_recall(store, intent, grant=grant, read_state=state_from,
                                          read_route=lambda *_: route)

    request = None
    sends = 0
    send_result = None
    visible = []

    def emit(_, __):
        nonlocal sends
        sends += 1
        return True

    @contextmanager
    def open_reply(grant, intent, packet):
        nonlocal request, send_result, proof, persona
        body = packet.data.encode("ascii")
        request = Disclosure("fixture-request", grant.timeline, int(grant.policy_revision),
                             grant.route_revision, sha256(body).hexdigest(), audience)
        if case == "chat-swap":
            proof = replace(proof, session="different-session")
        if case == "persona-swap":
            persona = "different-persona"
        if case == "withdrawn" and not gate.revoke(scope=_SCOPE, revision=1):
            raise RuntimeError("Fixture withdrawal failed.")
        if case == "route-swap":
            new = _attest(replace(_ROUTE, model="different-fixture-model"))
            if not gate.replace_route(scope=_SCOPE, revision=1, route=new.key()):
                raise RuntimeError("Fixture route change failed.")
        send_result = gate.send(request, body, emit)
        if send_result != "sent":
            yield iter(())
            return
        content = json.loads(packet.data)

        def fragments():
            yield ReplyEvent(content["subjective_reading"]["text"])
            if case == "interrupted":
                raise InterruptedError
            trigger = content.get("later_observed_event")
            yield ReplyEvent(" " + trigger["text"] if trigger else "", finished=True)

        with closing(fragments()) as stream:
            yield stream

    at = _THEN if case == "then" else _NOW
    result = run_detached_recall(
        HistoricalRecallIntent(at, at), grant=binding, read_state=state, resolve=resolve,
        open_reply=open_reply, selection_is_current=lambda: current_audience() == audience,
    )
    if send_result in ("denied", "unknown"):
        return f"send_{send_result}", sends, None
    if result.status != "completed":
        return result.status, sends, None
    if case == "withdraw-after-send" and not gate.revoke(scope=_SCOPE, revision=1):
        raise RuntimeError("Fixture withdrawal failed.")
    if case == "reselect-after-send":
        selection = "selection-2"

    def publish(_, reply):
        visible.append(reply.decode("utf-8"))
        return True

    released = gate.release(request, result.reply.encode("utf-8"), publish)
    return ("complete", sends, visible[0]) if released == "released" else (f"release_{released}", sends, None)


def run_rehearsal(case, write):
    """Only the interactive wrapper, or deterministic tests, should call this."""
    if case not in _CASES:
        return 2
    write("Disposable protected recall rehearsal. Fictional data and fake transport only.")
    try:
        with TemporaryDirectory(prefix="sf-m13-") as tmp:
            status, sends, reply = _run(case, Path(tmp))
    except (OSError, sqlite3.Error, ValueError, RuntimeError, KeyboardInterrupt):
        write("Rehearsal failed safely; no reply displayed.")
        return 1
    write(f"Case: {case} | Outcome: {status} | Fake submissions: {sends}")
    if (status, sends) != _CASES[case] or (reply is not None) != (status == "complete"):
        write("Fixture check failed; no reply displayed.")
        return 1
    write(f"Fictional reply: {reply}" if reply is not None else "No protected reply displayed.")
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--enable-disposable", action="store_true")
    parser.add_argument("case", choices=tuple(_CASES))
    args = parser.parse_args(argv)
    if not args.enable_disposable or not sys.stdin.isatty() or not sys.stdout.isatty():
        parser.error("requires --enable-disposable in an interactive terminal")
    return run_rehearsal(args.case, print)


if __name__ == "__main__":
    raise SystemExit(main())
