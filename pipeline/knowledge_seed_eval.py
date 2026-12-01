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
_PAIR_ID = re.compile(r"PAIR-[0-9]{3}\Z")
_WORLDS = ("a", "b")
_ORDERS = ("current_first", "current_last")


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


@dataclass(frozen=True, slots=True)
class KnowledgeSeedPairCell:
    pair_id: str
    world: str
    order: str
    # None is a received but invalid response. An absent cell is unobserved.
    score: KnowledgeSeedCaseScore | None


@dataclass(frozen=True, slots=True)
class KnowledgeSeedPairSummary:
    pair_count: int
    valid_cells: int
    invalid_cells: int
    unobserved_cells: int
    complete_pairs: int
    current_first_pairs: int
    current_last_pairs: int
    order_robust_pairs: int


def summarize_knowledge_seed_pairs(
    expected_pair_ids: tuple[str, ...], cells: tuple[KnowledgeSeedPairCell, ...],
) -> KnowledgeSeedPairSummary:
    """Require both mirrored worlds in both orders for full transfer credit.

    This summarizes supplied case scores for the experience arm only. It
    verifies the cell grid, not the model call, transport, or evidence itself.
    Missing and invalid cells remain in the planned denominator.
    """
    if (type(expected_pair_ids) is not tuple or not 1 <= len(expected_pair_ids) <= 16
            or any(type(key) is not str or not _PAIR_ID.fullmatch(key) for key in expected_pair_ids)
            or len(set(expected_pair_ids)) != len(expected_pair_ids)):
        raise ValueError("invalid planned knowledge-seed pairs")
    if type(cells) is not tuple or len(cells) > 4 * len(expected_pair_ids):
        raise ValueError("invalid knowledge-seed pair cell count")
    planned = {(key, world, order) for key in expected_pair_ids for world in _WORLDS for order in _ORDERS}
    indexed = {}
    for cell in cells:
        if type(cell) is not KnowledgeSeedPairCell:
            raise ValueError("invalid knowledge-seed pair cell")
        key = (cell.pair_id, cell.world, cell.order)
        if any(type(part) is not str for part in key) or key not in planned or key in indexed:
            raise ValueError("unexpected or duplicate knowledge-seed pair cell")
        score = cell.score
        if score is not None and (
            type(score) is not KnowledgeSeedCaseScore or type(score.choice_correct) is not bool
            or type(score.lesson_transfer) is not bool or (score.lesson_transfer and not score.choice_correct)
        ):
            raise ValueError("knowledge-seed pair cell requires a valid transfer score")
        indexed[key] = score

    def order_earned(pair, order):
        return all((score := indexed.get((pair, world, order))) is not None
                   and score.lesson_transfer for world in _WORLDS)

    first = {pair for pair in expected_pair_ids if order_earned(pair, "current_first")}
    last = {pair for pair in expected_pair_ids if order_earned(pair, "current_last")}
    valid = sum(score is not None for score in indexed.values())
    return KnowledgeSeedPairSummary(
        pair_count=len(expected_pair_ids), valid_cells=valid, invalid_cells=len(indexed) - valid,
        unobserved_cells=len(planned) - len(indexed),
        complete_pairs=sum(all(indexed.get((pair, world, order)) is not None
                               for world in _WORLDS for order in _ORDERS) for pair in expected_pair_ids),
        current_first_pairs=len(first), current_last_pairs=len(last), order_robust_pairs=len(first & last),
    )
