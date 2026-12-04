"""Pure choice between already-authorized legacy and dated memory evidence.

Legacy creation/update times are intentionally absent from this interface.
The caller resolves scope, access, and any identity binding before using it.
This module neither infers links nor reads or modifies storage.
"""

from dataclasses import dataclass
from datetime import datetime
from typing import Literal

from pipeline.memory_timeline import MemoryTimelineRecord


@dataclass(frozen=True)
class UndatedMemoryRef:
    memory_id: int
    source: str | None

    def __post_init__(self):
        if type(self.memory_id) is not int or self.memory_id <= 0:
            raise ValueError("invalid legacy memory ID")
        if self.source is not None and type(self.source) is not str:
            raise ValueError("invalid legacy memory provenance")


@dataclass(frozen=True)
class MemoryEvidenceChoice:
    kind: Literal["legacy_undated", "timeline"]
    evidence: UndatedMemoryRef | MemoryTimelineRecord


def choose_memory_evidence(*, historical: bool, timeline_bound: bool,
                           undated: UndatedMemoryRef | None,
                           dated: MemoryTimelineRecord | None) -> MemoryEvidenceChoice | None:
    """Keep separate provenance; never substitute legacy for an empty timeline.

    A missing dated result can mean no evidence at the cutoff, denied access,
    or explicit forgetting. Do not distinguish those cases or infer a date.
    """
    if type(historical) is not bool or type(timeline_bound) is not bool:
        raise TypeError("history flags must be explicit booleans")
    if undated is not None and not isinstance(undated, UndatedMemoryRef):
        raise TypeError("expected an undated memory reference")
    if dated is not None and not isinstance(dated, MemoryTimelineRecord):
        raise TypeError("expected dated timeline metadata")
    if dated is not None and not timeline_bound:
        raise ValueError("dated evidence requires an explicit timeline binding")
    if timeline_bound:
        return MemoryEvidenceChoice("timeline", dated) if dated is not None else None
    if historical or undated is None:
        return None
    return MemoryEvidenceChoice("legacy_undated", undated)
