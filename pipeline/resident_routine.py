"""Pure authored cue selection for a future resident presence controller.

It does not run a scheduler, read a clock, or construct a ResidentAction.
A preview describes a visual possibility, never work or authority to apply it.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from pipeline.resident_action import ResidentAction


_CueKind = Literal["resting", "reading"]
_CUE_CYCLE: tuple[_CueKind | None, ...] = (None, "resting", None, "reading")
_STEP_NS = 60 * 1_000_000_000
_LIFETIME_NS = 15 * _STEP_NS


@dataclass(frozen=True, slots=True)
class ResidentRoutineCue:
    """A persona-bound, noncanonical visual cue. No effect is implied."""

    persona_id: str
    kind: _CueKind


@dataclass(frozen=True, slots=True)
class AmbientPresenceLease:
    """One finite activation, held only by its existing conversation slot."""

    selection: str
    started_ns: int

    def step(self, *, selection: str, now_ns: int) -> int | None:
        if selection != self.selection or type(now_ns) is not int:
            return None
        elapsed = now_ns - self.started_ns
        if not 0 <= elapsed < _LIFETIME_NS:
            return None
        return 1 + elapsed // _STEP_NS


def preview_resident_routine(
    action: ResidentAction,
    *,
    slot: int,
    enabled: bool,
    quiet: bool,
    foreground_busy: bool,
) -> ResidentRoutineCue | None:
    """Preview one cue from a caller-supplied fixture/step; None means silence.

    There is no catch-up or timing policy. The caller supplies posture inputs;
    unknown inputs, explicit actions, and non-default idle state all suppress
    cues. Provider health does not participate in this authored decision.
    """
    if type(action) is not ResidentAction:
        raise TypeError("resident routine requires a ResidentAction")
    if type(slot) is not int or not 0 <= slot < 1 << 32:
        raise ValueError("resident routine slot is invalid")
    if enabled is not True or quiet is not False or foreground_busy is not False:
        return None
    if action.source != "core_default" or action.kind != "idle":
        return None
    kind = _CUE_CYCLE[slot % len(_CUE_CYCLE)]
    return None if kind is None else ResidentRoutineCue(action.persona_id, kind)
