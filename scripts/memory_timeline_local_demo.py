"""Local interactive demonstration; all evidence and storage are synthetic."""

import argparse
from contextlib import closing
from datetime import datetime, timedelta, timezone
import sqlite3
import sys

from pipeline.memory_timeline_authority import LocalTimelineWriteBridge, TimelineWrite
from pipeline.memory_timeline_store import MemoryTimelineStore

EFFECTIVE = datetime(2042, 1, 1, 12, tzinfo=timezone.utc)
LEARNED = EFFECTIVE + timedelta(days=2)


def run_demo(action, read_line, write):
    """Run one fixed operation; injected streams are for provider-free tests."""
    if action not in ("append", "correct", "forget"):
        raise ValueError("unsupported synthetic action")
    scope = ("demo-persona", "start-token")
    with closing(sqlite3.connect(":memory:")) as connection:
        store = MemoryTimelineStore(
            connection, authorize=lambda verb, namespace, fact: (namespace, fact) == scope,
            clock=lambda: LEARNED,
        )
        store.initialize()
        if action != "append":
            MemoryTimelineStore(
                connection, authorize=lambda verb, namespace, fact: (namespace, fact) == scope,
                clock=lambda: EFFECTIVE,
            ).append(*scope, operation="fixture-seed", record_id="E-original",
                     effective_at=EFFECTIVE, evidence_ref="fixture:original")

        bridge = LocalTimelineWriteBridge(
            store, principal="demo-operator", session="demo-session", namespace=scope[0], fact=scope[1],
        )
        request = TimelineWrite(
            "demo-operator", "demo-session", *scope, "preview-001", action,
            **({} if action == "forget" else {
                "record_id": "E-reviewed", "effective_at": EFFECTIVE, "evidence_ref": "fixture:reviewed",
                "corrects": "E-original" if action == "correct" else None,
            }),
        )
        phrase = f"CONFIRM {request.operation}"
        write("Synthetic preview only. No installed memory, files, network, or model will be used.")
        write(f"Action: {request.action} | Scope: {request.namespace}/{request.fact} | Operation: {request.operation}")
        if request.record_id is not None:
            write(f"Evidence: {request.record_id} ({request.evidence_ref}); effective: {request.effective_at.isoformat()}")
        if request.corrects:
            write(f"Corrects: {request.corrects}; original evidence remains in history.")
        if action == "forget":
            write("Hide this entire fixture timeline from current and historical recall.")
        write(f"Type exactly {phrase} to apply only to this in-memory fixture.")
        try:
            answer = read_line()
        except (EOFError, KeyboardInterrupt):
            answer = ""
        if answer.rstrip("\r\n") != phrase:
            write("Cancelled. The previewed operation was not applied.")
            return 1
        token = bridge.confirm(request)
        bridge.execute(token, request)
        write("Applied to the synthetic fixture only. The in-memory database is discarded on exit.")
        return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("append", "correct", "forget"))
    args = parser.parse_args(argv)
    if not sys.stdin.isatty() or not sys.stdout.isatty():
        parser.error("the preview and confirmation require an interactive local terminal")
    return run_demo(args.action, sys.stdin.readline, lambda line: print(line, flush=True))


if __name__ == "__main__":
    raise SystemExit(main())
