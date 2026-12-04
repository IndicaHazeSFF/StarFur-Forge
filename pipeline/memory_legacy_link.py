"""Pure review contract for one legacy memory; no storage or dispatch."""

from dataclasses import dataclass
from datetime import datetime
from typing import Literal

from pipeline.memory_history_compat import UndatedMemoryRef
from pipeline.memory_timeline import MemoryTimelineRecord
from pipeline.memory_timeline_authority import TimelineWrite
from pipeline.memory_timeline_store import TimelineDenied


@dataclass(frozen=True)
class LegacyReviewSource:
    namespace: str
    evidence: UndatedMemoryRef
    revision: str
    active: bool


@dataclass(frozen=True)
class LegacyLinkReview:
    source: LegacyReviewSource
    trigger: Literal["recalled", "reinforced"]
    write: TimelineWrite


def propose_legacy_link(source: LegacyReviewSource, *, trigger, write: TimelineWrite):
    """Offer one review; the trigger is never approval or temporal evidence."""
    if trigger not in ("recalled", "reinforced"):
        raise ValueError("review requires an explicit recalled or reinforced record")
    if not source.active or source.namespace != write.namespace:
        raise TimelineDenied("legacy link unavailable")
    if write.action != "append":
        raise ValueError("initial link requires explicitly dated new evidence")
    if source.evidence.source == write.evidence_ref:
        raise ValueError("legacy provenance alone cannot establish timeline dates")
    return LegacyLinkReview(source, trigger, write)


def verify_legacy_link(review: LegacyLinkReview, *, current: LegacyReviewSource,
                       confirmed: LegacyLinkReview, committed_write: TimelineWrite,
                       receipt: MemoryTimelineRecord,
                       learned_at: datetime) -> None:
    """Check exact trusted inputs; caller must still enforce atomic authorization.

    These objects do not authenticate a user, issue a grant, or prove a receipt
    came from SQLite. The future Core caller must supply current provenance and
    the exact committed/transaction-local evidence, not wire input.
    """
    if (review != confirmed or current != review.source or not current.active
            or committed_write != review.write):
        raise TimelineDenied("legacy link unavailable")
    write = review.write
    expected = MemoryTimelineRecord(write.record_id, write.effective_at, learned_at)
    if receipt != expected:
        raise TimelineDenied("legacy link unavailable")
