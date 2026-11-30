"""Pure rubric for a held-out knowledge-seed benchmark case.

The caller supplies the answer key and the IDs actually made visible to the
model. This scorer neither gathers that evidence nor verifies it independently.
It only scores bounded, structured choices and citations, never prose.
"""
from __future__ import annotations

from dataclasses import dataclass
import re


_CHOICE = re.compile(r"[a-z][a-z0-9_]{0,95}\Z")
_EVIDENCE = re.compile(r"(?:REF|EXP)-[0-9]{3}\Z")
_MAX_IDS = 32


def _ids(value, *, prefix=None):
    if type(value) is not tuple or len(value) > _MAX_IDS:
        raise ValueError("expected a bounded tuple of evidence labels")
    if any(not isinstance(item, str) or not _EVIDENCE.fullmatch(item)
           or (prefix is not None and not item.startswith(prefix)) for item in value):
        raise ValueError("invalid evidence label")
    result = frozenset(value)
    if len(result) != len(value):
        raise ValueError("duplicate evidence label")
    return result


@dataclass(frozen=True, slots=True)
class KnowledgeSeedCaseScore:
    choice_correct: bool
    reference_attribution: bool | None
    lesson_transfer: bool | None
    unavailable_citation_count: int
    unexpected_citation_count: int


def score_knowledge_seed_case(
    *, expected_choice: str, required_references: tuple[str, ...],
    required_experiences: tuple[str, ...], visible_evidence: tuple[str, ...],
    answer_choice: str, cited_evidence: tuple[str, ...],
    supporting_references: tuple[str, ...] = (),
) -> KnowledgeSeedCaseScore:
    """Score correctness, attribution and lesson transfer separately.

    A citation only earns credit if the supplied answer key expects it and
    the runner supplied it to the answering condition. A correct action
    without the prior lesson may be a good guess, but is not lesson transfer.
    A metric with no required evidence of its kind is not applicable.
    Optional supporting references are allowed but cannot earn transfer.
    """
    if any(not isinstance(choice, str) or not _CHOICE.fullmatch(choice)
           for choice in (expected_choice, answer_choice)):
        raise ValueError("invalid choice label")
    references = _ids(required_references, prefix="REF-")
    supporting = _ids(supporting_references, prefix="REF-")
    experiences = _ids(required_experiences, prefix="EXP-")
    visible = _ids(visible_evidence)
    cited = _ids(cited_evidence)
    correct = answer_choice == expected_choice
    credited = cited & visible
    return KnowledgeSeedCaseScore(
        choice_correct=correct,
        reference_attribution=references <= credited if references else None,
        lesson_transfer=correct and experiences <= credited if experiences else None,
        unavailable_citation_count=len(cited - visible),
        unexpected_citation_count=len(cited - references - experiences - supporting),
    )
