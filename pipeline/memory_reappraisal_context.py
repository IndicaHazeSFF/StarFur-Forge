"""Detached v1 contract for one reappraisal context.

Inputs are trusted Core attestations, not credentials or request fields. No
caller is registered. This module authenticates nobody, opens no store and
does not submit a provider request. It cannot make check and submit atomic.
"""

from dataclasses import dataclass, field
from datetime import datetime, timezone
import json
import re
from typing import Literal


SCHEMA_VERSION = 1
MAX_CONTEXT_BYTES = 2048
_KEY = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.:-]{0,63}")


@dataclass(frozen=True)
class ReadBinding:
    owner: str
    session: str
    persona: str
    timeline: str
    policy_revision: str
    route_revision: str


@dataclass(frozen=True)
class ReadState:
    binding: ReadBinding
    ingress: str
    enrolled: bool
    opted_in: bool
    ordinary_chat: bool
    local_route_attested: bool


@dataclass(frozen=True)
class Evidence:
    evidence_id: str
    effective_at: datetime
    known_at: datetime
    text: str = field(repr=False)
    visible: bool


@dataclass(frozen=True)
class ReappraisalSnapshot:
    """One revision-bound selection, supplied from a single read snapshot."""

    version: int
    binding: ReadBinding
    effective_as_of: datetime
    known_as_of: datetime
    event: Evidence
    reading: Evidence
    trigger: Evidence | None
    event_ref: str
    trigger_ref: str | None
    forgotten: bool


@dataclass(frozen=True)
class ProtectedContext:
    """Only for the one permitted model request; never a diagnostic payload."""

    data: str = field(repr=False)
    buffer_reply = True
    replay_exchange = False
    extract_proposal = False
    trace_content = False
    allow_fallback_or_retry = False


@dataclass(frozen=True)
class HistoricalRecallIntent:
    """Explicit Core input, never inferred from ordinary chat or model output.

    None means the corresponding cutoff has not been resolved unambiguously.
    A caller must not substitute the current time or a legacy record timestamp.
    """

    effective_as_of: datetime | None
    known_as_of: datetime | None


@dataclass(frozen=True)
class HistoricalRecallDecision:
    disposition: Literal["eligible_packet", "clarify", "no_evidence"]
    packet: ProtectedContext | None = field(default=None, repr=False)

    @property
    def local_reply(self) -> str | None:
        if self.disposition == "clarify":
            return "Which point in time do you mean, and what information should count as known then?"
        if self.disposition == "no_evidence":
            return "I don't have available evidence to answer that historical memory question."
        return None


def _valid_key(value):
    return type(value) is str and _KEY.fullmatch(value) is not None


def _utc(value):
    # The producer must normalize to canonical UTC before attesting a snapshot.
    return type(value) is datetime and value.tzinfo is timezone.utc


def _valid_binding(binding):
    return type(binding) is ReadBinding and all(_valid_key(key) for key in (
        binding.owner, binding.session, binding.persona, binding.timeline,
        binding.policy_revision, binding.route_revision,
    ))


def _eligible(state: ReadState, grant: ReadBinding) -> bool:
    return (
        type(state) is ReadState and _valid_binding(state.binding)
        and state.binding == grant and type(state.ingress) is str and state.ingress == "local_terminal"
        and state.enrolled is True and state.opted_in is True
        and state.ordinary_chat is True and state.local_route_attested is True
    )


def project_reappraisal(
    grant: ReadBinding, *, at_read: ReadState, before_submit: ReadState,
    effective_as_of: datetime, known_as_of: datetime,
    snapshot: ReappraisalSnapshot | None,
) -> ProtectedContext | None:
    """Return a bounded data-only projection; every denial looks like absence.

    Core must resolve all inputs (including fresh policy and route state just
    before use), validate the selected graph, and arbitrate disclosure races.
    Historical cutoffs never substitute for current policy. Returned JSON is
    context data, not instructions and not a replayable authorization token.
    """
    if not _valid_binding(grant):
        return None
    if not _eligible(at_read, grant) or not _eligible(before_submit, grant):
        return None
    if (
        type(snapshot) is not ReappraisalSnapshot
        or type(snapshot.version) is not int or snapshot.version != SCHEMA_VERSION
        or not _valid_binding(snapshot.binding) or snapshot.binding != grant
        or snapshot.forgotten is not False
        or not all(_utc(point) for point in (
            effective_as_of, known_as_of, snapshot.effective_as_of, snapshot.known_as_of,
        ))
        or (snapshot.effective_as_of, snapshot.known_as_of) != (effective_as_of, known_as_of)
    ):
        return None
    pieces = [("observed_event", snapshot.event), ("subjective_reading", snapshot.reading)]
    if snapshot.trigger is not None:
        pieces.append(("later_observed_event", snapshot.trigger))
    data = {"schema_version": SCHEMA_VERSION}
    ids = set()
    for label, item in pieces:
        if (
            type(item) is not Evidence or item.visible is not True
            or not _valid_key(item.evidence_id) or item.evidence_id in ids
            or not _utc(item.effective_at) or not _utc(item.known_at)
            or item.effective_at > effective_as_of or item.known_at > known_as_of
            or type(item.text) is not str or not 0 < len(item.text) <= MAX_CONTEXT_BYTES
            or not item.text.isprintable() or not item.text.strip()
        ):
            return None
        ids.add(item.evidence_id)
        data[label] = {"id": item.evidence_id, "effective_at": item.effective_at.isoformat(),
                       "known_at": item.known_at.isoformat(), "text": item.text}
    if (
        not _valid_key(snapshot.event_ref) or snapshot.event_ref != snapshot.event.evidence_id
        or (snapshot.event.effective_at > snapshot.reading.effective_at)
        or (snapshot.event.known_at > snapshot.reading.known_at)
        or (snapshot.trigger is None and snapshot.trigger_ref is not None)
        or (snapshot.trigger is not None and (
            not _valid_key(snapshot.trigger_ref)
            or snapshot.trigger_ref != snapshot.trigger.evidence_id
            or not snapshot.event.effective_at < snapshot.trigger.effective_at <= snapshot.reading.effective_at
            or snapshot.trigger.known_at > snapshot.reading.known_at
        ))
    ):
        return None
    encoded = json.dumps(data, ensure_ascii=True, separators=(",", ":"))
    return ProtectedContext(encoded) if len(encoded) <= MAX_CONTEXT_BYTES else None


def screen_historical_recall(
    intent: HistoricalRecallIntent, *, grant: ReadBinding, at_read: ReadState,
) -> HistoricalRecallDecision | None:
    """Return a local decision, or None when a bounded read may be attempted."""
    if (type(intent) is not HistoricalRecallIntent
            or not _valid_binding(grant) or not _eligible(at_read, grant)):
        return HistoricalRecallDecision("no_evidence")
    cutoffs = (intent.effective_as_of, intent.known_as_of)
    if any(point is not None and not _utc(point) for point in cutoffs):
        return HistoricalRecallDecision("no_evidence")
    if any(point is None for point in cutoffs):
        return HistoricalRecallDecision("clarify")
    return None


def decide_historical_recall(
    intent: HistoricalRecallIntent | None, *, grant: ReadBinding,
    at_read: ReadState, before_submit: ReadState,
    snapshot: ReappraisalSnapshot | None = None,
) -> HistoricalRecallDecision | None:
    """Decide a typed request without storage, inference, transport or fallback.

    None is reserved for ordinary input that never requested this path.
    Every explicit request is handled here, including denials. The two supplied
    attestations are not proof of identity or atomic permission at submission.
    """
    if intent is None:
        return None
    unavailable = HistoricalRecallDecision("no_evidence")
    if not _valid_binding(grant) or not _eligible(before_submit, grant):
        return unavailable
    local = screen_historical_recall(intent, grant=grant, at_read=at_read)
    if local is not None:
        return local
    packet = project_reappraisal(
        grant, at_read=at_read, before_submit=before_submit, snapshot=snapshot,
        effective_as_of=intent.effective_as_of, known_as_of=intent.known_as_of,
    )
    if packet is None:
        return unavailable
    return HistoricalRecallDecision("eligible_packet", packet)
