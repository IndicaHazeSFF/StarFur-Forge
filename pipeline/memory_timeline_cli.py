"""Explicit synthetic Assistant command fixture; no configured database or model."""

from contextlib import closing
from datetime import datetime, timedelta, timezone
from secrets import token_hex
import sqlite3
import sys
from time import monotonic
from types import SimpleNamespace

from pipeline.memory_history_compat import UndatedMemoryRef
from pipeline.memory_legacy_binding_store import LegacyBindingTimelineStore
from pipeline.memory_legacy_link import LegacyReviewSource, propose_legacy_link
from pipeline.memory_timeline_authority import TimelineWrite
from pipeline.memory_timeline_store import TimelineDenied


class SyntheticTimelineControl:
    def __init__(self, connection, *, clock=monotonic):
        self._clock = clock
        self._preview = None
        self._done = False
        self._namespace = "project:starfur"
        self._fact = "hatch-review"
        self._effective = datetime(2042, 1, 1, 12, tzinfo=timezone.utc)
        self._learned = self._effective + timedelta(days=2)
        self._store = LegacyBindingTimelineStore(
            connection, load_source=self._load_source,
            authorize=lambda action, namespace, fact: (namespace, fact) == (self._namespace, self._fact),
            clock=lambda: self._learned,
        )
        self._store.initialize()
        self._store.initialize_bindings()
        with connection:
            connection.execute("CREATE TABLE fixture_legacy (id INTEGER PRIMARY KEY, source TEXT, revision TEXT)")
            connection.execute("INSERT INTO fixture_legacy VALUES (8, 'fixture:starfur-earlier-note', 'fixture-v1')")
        self._source_connection = connection
        self._write = TimelineWrite(
            "fixture-operator", "fixture-" + token_hex(8), self._namespace, self._fact,
            "fixture-link", "append", "E-reviewed", self._effective, "fixture:starfur-reviewed-hatch-note",
        )

    def _load_source(self, connection, namespace, key):
        if namespace != self._namespace:
            return None
        row = connection.execute("SELECT source, revision FROM fixture_legacy WHERE id=?", (key,)).fetchone()
        return LegacyReviewSource(namespace, UndatedMemoryRef(key, row[0]), row[1], True) if row else None

    def __call__(self, command):
        if len(command) > 128 or len(command.splitlines()) != 1:
            return "Invalid synthetic timeline command; no change made."
        if command == "timeline status":
            choice = self._store.select_legacy(
                self._namespace, 8, historical=False, effective_as_of=self._effective, known_as_of=self._learned,
            )
            return f"Synthetic fixture: {choice.kind if choice else 'unavailable'}."
        if command == "timeline cancel":
            self._preview = None
            return "Synthetic preview cancelled."
        if command == "timeline preview" and not self._done:
            source = self._load_source(self._source_connection, self._namespace, 8)
            review = propose_legacy_link(source, trigger="recalled", write=self._write)
            token = token_hex(8)
            self._preview = (token, self._clock() + 120, review)
            return (
                "Synthetic review only: project:starfur/hatch-review, legacy memory 8. "
                "Keep the original note undated. Link evidence E-reviewed "
                "(fixture:starfur-reviewed-hatch-note; effective 2042-01-01T12:00:00+00:00). "
                f"To apply only to the fixture: timeline confirm {token}"
            )
        if command.startswith("timeline confirm "):
            preview, self._preview = self._preview, None
            if preview is None or command != f"timeline confirm {preview[0]}" or self._clock() >= preview[1]:
                return "Synthetic confirmation refused; preview the operation again."
            try:
                self._store.link(preview[2], confirmed=preview[2])
            except (TimelineDenied, ValueError, sqlite3.Error):
                return "Synthetic write did not report success. Check fixture status; no automatic retry."
            self._done = True
            return "Linked in the synthetic fixture only. The original legacy row was not rewritten."
        return "Use timeline preview, timeline confirm <token>, timeline cancel, or timeline status."


def run_synthetic_memory_cli():
    if not sys.stdin.isatty() or not sys.stdout.isatty():
        print("Synthetic memory review requires an interactive local terminal.", file=sys.stderr)
        return 2
    from pipeline.application import AssistantApplication

    with closing(sqlite3.connect(":memory:")) as connection:
        application = AssistantApplication(
            SimpleNamespace(active_model="synthetic-no-provider"),
            synthetic_timeline_control=SyntheticTimelineControl(connection),
        )
        print("Synthetic StarFur memory review. No installed memory or model. Use timeline preview or quit.")
        while True:
            try:
                command = input("You: ")
            except (EOFError, KeyboardInterrupt):
                return 0
            if command.strip().casefold() in {"quit", "exit"}:
                return 0
            print(application.respond(command, trusted_local_control=True))
