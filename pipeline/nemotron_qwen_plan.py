"""Provider-free request schedule for the fictional Nemotron/Qwen sprint.

This module prepares fictional chat inputs only. It constructs no stores,
accesses no models, and does not authorize a benchmark run.
"""
from dataclasses import dataclass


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


def chat_messages(cell: Cell) -> tuple[tuple[str, str], ...]:
    """Return immutable fictional NQ1 messages for an exact scheduled cell."""
    if type(cell) is not Cell or cell.stage != "NQ1" or cell not in main_cells():
        raise ValueError("expected a scheduled NQ1 cell")
    return (("system", _CHAT_SYSTEM), ("user", _CHAT_PROMPTS[cell.pack - 1][cell.case - 1]))


def main_cells() -> tuple[Cell, ...]:
    """Return the fixed paired order, without constructing provider requests."""
    return tuple(
        Cell(pack, stage, model, case, cap)
        for pack in (1, 2)
        for stage, count, cap in MAIN_STAGES
        for model in (MODELS if pack == 1 else tuple(reversed(MODELS)))
        for case in range(1, count + 1)
    )
