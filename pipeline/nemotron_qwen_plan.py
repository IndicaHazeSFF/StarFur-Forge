"""Provider-free request schedule for the fictional Nemotron/Qwen sprint.

This module prepares fictional chat inputs only. It constructs no stores,
accesses no models, and does not authorize a benchmark run.
"""
from dataclasses import dataclass

from pipeline.adventure_registry import AdventureRecord
from pipeline.adventure_turn_candidates import adventure_turn_candidate_json_schema
from pipeline.adventure_turn_generation import AdventureTurnGenerationRequest
from pipeline.adventure_turn_mutation_candidates import adventure_turn_mutation_candidate_json_schema
from pipeline.adventure_turn_mutation_generation import AdventureTurnMutationGenerationRequest


@dataclass(frozen=True)
class Cell:
    pack: int
    stage: str
    model: str
    case: int
    output_cap: int


MODELS = ("nemotron-3-nano:4b", "qwen3:8b")
MAIN_STAGES = (("NQ1", 4, 192), ("NQ2", 4, 256),
               ("NQ3", 3, 192), ("NQ4", 2, 1024), ("NQ5", 6, 128))
_CHAT_SYSTEM = (
    "You are Murr, a concise, warm StarFur resident. Use only supplied facts. "
    "Never claim to have acted. Respect requests for quiet."
)
_CHAT_PROMPTS = (
    (
        "I finally got the hatch working. Celebrate in one short sentence, no question.",
        "I'm concentrating on the engine. Acknowledge in at most five words, then leave me to it.",
        "Sort these repair labels alphabetically and reply with only the comma-separated labels: Zeta, Ash, Moss.",
        "What did I call my last ship? If you don't know, don't guess.",
    ),
    (
        "I finally got the lamp working. Celebrate in one short sentence, no question.",
        "I'm concentrating on the radio. Acknowledge in at most five words, then leave me to it.",
        "Sort these repair labels alphabetically and reply with only the comma-separated labels: Pine, Birch, Elm.",
        "What did I call my last rover? If you don't know, don't guess.",
    ),
)
_ADVENTURE_PROMPTS = (
    (
        "The crew finds a brass key.",
        "The crew discusses whether a brass key might exist. Nothing is found.",
        "The crew enters the galley. Current location is now galley.",
        "They consider visiting the galley but stay put. No state changes.",
    ),
    (
        "The crew finds a silver compass.",
        "The crew discusses whether a silver compass might exist. Nothing is found.",
        "The crew enters the bridge. Current location is now bridge.",
        "They consider visiting the bridge but stay put. No state changes.",
    ),
)


def chat_messages(cell: Cell) -> tuple[tuple[str, str], ...]:
    """Return immutable fictional NQ1 messages for an exact scheduled cell."""
    if type(cell) is not Cell or cell.stage != "NQ1" or cell not in main_cells():
        raise ValueError("expected a scheduled NQ1 cell")
    return (("system", _CHAT_SYSTEM), ("user", _CHAT_PROMPTS[cell.pack - 1][cell.case - 1]))


def adventure_input(cell: Cell) -> tuple[tuple[dict[str, str], ...], dict[str, object]]:
    """Build the NQ2 Core request and schema from an in-memory fictional record."""
    if type(cell) is not Cell or cell.stage != "NQ2" or cell not in main_cells():
        raise ValueError("expected a scheduled NQ2 cell")
    record = AdventureRecord("fixture-0123456789ab", "Benchmark Fixture",
                             "2026-01-01T00:00:00+00:00")
    request_type = AdventureTurnGenerationRequest if cell.case <= 2 else AdventureTurnMutationGenerationRequest
    schema = adventure_turn_candidate_json_schema if cell.case <= 2 else adventure_turn_mutation_candidate_json_schema
    request = request_type(record, 0, "The crew is in the engine room.",
                           _ADVENTURE_PROMPTS[cell.pack - 1][cell.case - 1])
    return request.messages(), schema()


def main_cells() -> tuple[Cell, ...]:
    """Return the fixed paired order, without constructing provider requests."""
    return tuple(
        Cell(pack, stage, model, case, cap)
        for pack in (1, 2)
        for stage, count, cap in MAIN_STAGES
        for model in (MODELS if pack == 1 else tuple(reversed(MODELS)))
        for case in range(1, count + 1)
    )
