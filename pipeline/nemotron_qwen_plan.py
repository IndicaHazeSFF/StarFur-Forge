"""Provider-free request schedule for the fictional Nemotron/Qwen sprint.

This module is a plan only. It constructs no prompts or stores, accesses no
models, and makes no claim that any benchmark has run or is safe to run.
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


def main_cells() -> tuple[Cell, ...]:
    """Return the fixed paired order, without constructing provider requests."""
    return tuple(
        Cell(pack, stage, model, case, cap)
        for pack in (1, 2)
        for stage, count, cap in MAIN_STAGES
        for model in (MODELS if pack == 1 else tuple(reversed(MODELS)))
        for case in range(1, count + 1)
    )
