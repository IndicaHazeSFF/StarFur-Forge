"""Read-only projection of one already-authorized memory fact timeline.

The caller supplies records for one fact after applying namespace and
visibility policy. This module does not authorize access, infer facts, or
read/write storage. A truncated or malformed correction chain is not guessed.
"""

from dataclasses import dataclass
from datetime import datetime, timezone
from itertools import islice
import re
from typing import Iterable


MAX_TIMELINE_RECORDS = 1024
_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.:-]{0,63}")


def _record_id(value: str) -> str:
    if not isinstance(value, str) or _ID.fullmatch(value) is None:
        raise ValueError("invalid timeline record ID")
    return value


def _utc(value: datetime) -> datetime:
    if not isinstance(value, datetime) or value.utcoffset() is None:
        raise ValueError("timeline timestamps must be timezone-aware")
    return value.astimezone(timezone.utc)


@dataclass(frozen=True)
class MemoryTimelineRecord:
    """Minimal metadata; the selected ID refers back to separate evidence."""

    record_id: str
    effective_at: datetime
    learned_at: datetime
    corrects: str | None = None

    def __post_init__(self) -> None:
        _record_id(self.record_id)
        object.__setattr__(self, "effective_at", _utc(self.effective_at))
        object.__setattr__(self, "learned_at", _utc(self.learned_at))
        if self.corrects is not None:
            _record_id(self.corrects)


def select_memory_at(
    records: Iterable[MemoryTimelineRecord],
    *,
    effective_as_of: datetime,
    known_as_of: datetime,
) -> MemoryTimelineRecord | None:
    """Select a fact's latest applicable version from evidence known at cutoff.

    Cutoffs are inclusive and independent. A real change starts a new effective
    point; a correction preserves its predecessor's effective point. Malformed
    or ambiguous supplied histories raise rather than returning a partial answer.
    """
    effective_cutoff, known_cutoff = _utc(effective_as_of), _utc(known_as_of)
    entries = tuple(islice(records, MAX_TIMELINE_RECORDS + 1))
    if len(entries) > MAX_TIMELINE_RECORDS:
        raise ValueError("timeline record limit exceeded")

    by_id: dict[str, MemoryTimelineRecord] = {}
    for record in entries:
        if not isinstance(record, MemoryTimelineRecord):
            raise TypeError("expected MemoryTimelineRecord")
        if record.record_id in by_id:
            raise ValueError("duplicate timeline record ID")
        by_id[record.record_id] = record

    roots: set[datetime] = set()
    corrected: set[str] = set()
    for record in entries:
        if record.corrects is None:
            if record.effective_at in roots:
                raise ValueError("ambiguous original records at the same effective time")
            roots.add(record.effective_at)
        else:
            previous = by_id.get(record.corrects)
            if previous is None:
                raise ValueError("missing correction predecessor")
            if record.learned_at <= previous.learned_at:
                raise ValueError("correction must be learned after its predecessor")
            if record.effective_at != previous.effective_at:
                raise ValueError("correction must preserve effective time")
            if record.corrects in corrected:
                raise ValueError("competing corrections")
            corrected.add(record.corrects)

    visible = [
        record for record in entries
        if record.effective_at <= effective_cutoff and record.learned_at <= known_cutoff
    ]
    superseded = {record.corrects for record in visible}
    return max(
        (record for record in visible if record.record_id not in superseded),
        key=lambda record: record.effective_at,
        default=None,
    )
