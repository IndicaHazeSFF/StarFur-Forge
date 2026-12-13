"""M12 same-snapshot recall resolver for a disposable, pre-admitted store.

No connections, provider or policy are discovered here. The read and route
callbacks attest current state inside the borrowed SQLite snapshot. The caller
must recompute the same route key at the M06 send/release boundary.
"""

from dataclasses import dataclass
from datetime import datetime
from hashlib import sha256
import json
import re
import sqlite3

from pipeline.memory_reappraisal_context import (
    Evidence, MAX_CONTEXT_BYTES, ReappraisalSnapshot, SCHEMA_VERSION,
    project_reappraisal, screen_historical_recall,
)
from pipeline.memory_timeline_store import MemoryTimelineStore


_ROUTE_PART = re.compile(r"[A-Za-z0-9][A-Za-z0-9_./:-]{0,127}")


@dataclass(frozen=True)
class PinnedRecallRoute:
    provider: str
    model: str
    revision: str
    loopback_only: bool
    local_weights_only: bool
    fallback_disabled: bool

    def key(self):
        values = (self.provider, self.model, self.revision)
        if (any(type(x) is not str or _ROUTE_PART.fullmatch(x) is None for x in values)
                or not all(x is True for x in (
                    self.loopback_only, self.local_weights_only, self.fallback_disabled,
                ))):
            return None
        return sha256(json.dumps(values, separators=(",", ":")).encode("ascii")).hexdigest()


def persona_namespace(owner, persona):
    return sha256(json.dumps((owner, persona), separators=(",", ":")).encode("ascii")).hexdigest()


def _source(db, scope, evidence_id):
    # The body is not exported if the record is hidden or exceeds the budget.
    rows = db.execute("""
        SELECT id, kind, effective_at, known_at,
               CASE WHEN visible = 1 AND length(CAST(body AS BLOB)) <= ? THEN body END,
               event_ref, trigger_ref, requires_trigger
        FROM fixture_recall_sources
        WHERE owner=? AND persona=? AND timeline=? AND id=?
    """, (MAX_CONTEXT_BYTES, *scope, evidence_id)).fetchmany(2)
    return rows[0] if len(rows) == 1 else None


def _evidence(row, kind):
    if row is None or row[1] != kind or type(row[4]) is not str:
        return None
    return Evidence(row[0], datetime.fromisoformat(row[2]), datetime.fromisoformat(row[3]), row[4], True)


def resolve_fixture_recall(store, intent, *, grant, read_state, read_route):
    """Resolve one exact temporal view or return None, never a partial packet."""
    if type(store) is not MemoryTimelineStore:
        return None
    db = store._connection
    try:
        with store._transaction(write=False):
            state = read_state(db, grant)
            if screen_historical_recall(intent, grant=grant, at_read=state) is not None:
                return None
            route = read_route(db, grant)
            if type(route) is not PinnedRecallRoute or route.key() != grant.route_revision:
                return None
            scope = grant.owner, grant.persona, grant.timeline
            ns, fact = persona_namespace(grant.owner, grant.persona), grant.timeline
            selected = store._select_in_transaction(
                (ns, fact), effective_as_of=intent.effective_as_of, known_as_of=intent.known_as_of,
            )
            if selected is None:
                return None
            anchor = db.execute("""
                SELECT evidence_ref FROM memory_timeline_evidence_v1
                WHERE namespace=? AND fact=? AND id=?
            """, (ns, fact, selected.record_id)).fetchone()
            if anchor is None:
                return None
            reading_row = _source(db, scope, anchor[0])
            reading = _evidence(reading_row, "reading")
            if (reading is None or reading.effective_at != selected.effective_at
                    or reading.known_at != selected.learned_at):
                return None
            event_ref, trigger_ref, required = reading_row[5:8]
            if type(required) is not int or required not in (0, 1) or bool(required) != (trigger_ref is not None):
                return None
            event = _evidence(_source(db, scope, event_ref), "event")
            trigger = _evidence(_source(db, scope, trigger_ref), "trigger") if required else None
            if event is None or (required and trigger is None):
                return None
            snapshot = ReappraisalSnapshot(
                SCHEMA_VERSION, grant, intent.effective_as_of, intent.known_as_of,
                event, reading, trigger, event_ref, trigger_ref, False,
            )
            packet = project_reappraisal(
                grant, at_read=state, before_submit=state,
                effective_as_of=intent.effective_as_of, known_as_of=intent.known_as_of, snapshot=snapshot,
            )
            return snapshot if packet is not None else None
    except (sqlite3.Error, ValueError, TypeError, PermissionError):
        return None
