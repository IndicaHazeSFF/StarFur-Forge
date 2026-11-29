"""Pure resident-to-presentation mapping for read-only apartment clients.

The apartment must not parse chat prose or invent state.  It can, however,
render a stable generic visual slot selected from the already-public resident
snapshot.  Asset packages resolve these slots later; this module never opens a
file, loads art, calls a provider, or mutates a session.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass

from pipeline.resident_action import resident_action_kind
from pipeline.resident_routine import ResidentRoutineCue


_VISUAL_BY_ACTIVITY = {
    "idle": "idle",
    "generating": "thinking",
    "streaming": "thinking",
    "reviewing_candidates": "reviewing",
    "staging_adventure_turn": "planning",
    "roleplaying": "roleplaying",
    "adventure_ready": "adventuring",
    "provider_error": "provider_error",
    "provider_unavailable": "offline",
}
_VISUAL_BY_RESIDENT_ACTION = {
    "idle": "idle", "resting": "resting", "reading": "reading",
    "working": "working", "waiting": "waiting", "chatting": "chatting",
    "adventuring": "adventuring",
}
_ACTIVITY_LABEL_BY_VISUAL = {
    "idle": "Idle",
    "resting": "Resting",
    "reading": "Reading",
    "working": "Working",
    "waiting": "Waiting",
    "chatting": "Chatting",
    "adventuring": "Adventuring",
    "thinking": "Thinking",
    "reviewing": "Reviewing",
    "planning": "Planning",
    "roleplaying": "Roleplaying",
    "provider_error": "Provider error",
    "offline": "Offline",
}
_SCENE_CUE_BY_VISUAL = {
    "idle": "A quiet apartment moment.",
    "resting": "A restful apartment cue.",
    "reading": "A quiet reading cue.",
    "working": "A focused work cue.",
    "waiting": "A patient waiting cue.",
    "chatting": "A conversation-ready cue.",
    "adventuring": "An adventure-ready cue.",
    "thinking": "A provider turn is in progress.",
    "reviewing": "Core is holding reviewed candidates for confirmation.",
    "planning": "An adventure turn is being staged.",
    "roleplaying": "Roleplay mode is active.",
    "provider_error": "The configured provider reported an error.",
    "offline": "No provider is currently available.",
}


@dataclass(frozen=True)
class ResidentPresentationPlan:
    """Small data-only plan for one apartment/dashboard render pass."""

    persona_id: str | None
    visual_state: str
    activity: str

    def __post_init__(self) -> None:
        if self.persona_id is not None and (not isinstance(self.persona_id, str) or not self.persona_id):
            raise ValueError("presentation persona identifier is invalid")
        if self.visual_state not in set(_VISUAL_BY_ACTIVITY.values()) | set(_VISUAL_BY_RESIDENT_ACTION.values()):
            raise ValueError("presentation visual state is invalid")
        if self.activity not in _VISUAL_BY_ACTIVITY:
            raise ValueError("presentation activity is invalid")

    @classmethod
    def from_resident_snapshot(
        cls, snapshot: Mapping[str, object], *, cue: ResidentRoutineCue | None = None,
    ) -> "ResidentPresentationPlan":
        """Build a generic asset-slot plan from a public snapshot payload."""
        if not isinstance(snapshot, Mapping):
            raise TypeError("resident snapshot must be a mapping")
        activity = snapshot.get("activity")
        if not isinstance(activity, str) or activity not in _VISUAL_BY_ACTIVITY:
            raise ValueError("resident snapshot activity is invalid")
        persona = snapshot.get("persona")
        persona_id = persona.get("persona_id") if isinstance(persona, Mapping) else None
        if persona_id is not None and not isinstance(persona_id, str):
            raise ValueError("resident snapshot persona identifier is invalid")
        # A real provider/session activity always wins. A resident action can
        # affect visual idle behavior only while Core reports no busier state.
        resident_action = persona.get("resident_action") if isinstance(persona, Mapping) else None
        action_kind = resident_action_kind(resident_action)
        visual_state = (
            _VISUAL_BY_RESIDENT_ACTION[action_kind]
            if activity == "idle" and action_kind in _VISUAL_BY_RESIDENT_ACTION
            else _VISUAL_BY_ACTIVITY[activity]
        )
        if (type(cue) is ResidentRoutineCue and cue.persona_id == persona_id
                and cue.kind in {"resting", "reading"} and action_kind == "idle"
                and isinstance(resident_action, Mapping) and resident_action.get("source") == "core_default"
                and activity in {"idle", "provider_unavailable"}):
            visual_state = cue.kind
        return cls(persona_id=persona_id, activity=activity, visual_state=visual_state)

    def public_dict(self) -> dict[str, object]:
        """Return asset *slots*, never paths or package-installed assets."""
        actor_slot = "resident.default" if self.persona_id is None else f"resident.{self.persona_id}"
        return {
            "visual_state": self.visual_state,
            "activity_label": _ACTIVITY_LABEL_BY_VISUAL[self.visual_state],
            "scene_cue": _SCENE_CUE_BY_VISUAL[self.visual_state],
            "actor_slot": actor_slot,
            "animation_slot": f"{actor_slot}.{self.visual_state}",
            "scene_slot": "apartment.default",
            "storage": "presentation_ephemeral",
        }


__all__ = ["ResidentPresentationPlan"]
