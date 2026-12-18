"""Synthetic Benchy schedule previews; no host, execution or authorization."""
from dataclasses import dataclass

from pipeline.benchy import CATEGORIES
from pipeline.benchy_catalog import catalog


@dataclass(frozen=True)
class PlannedCase:
    pack: int
    category: str
    mode: str
    case: int
    model_id: str
    output_cap: int
    status: str


def build_plan(profiles, categories, *, call_limit):
    """Build an immutable schedule; inputs do not imply model approval.

    For two profiles, pack 2 reverses pack 1. For three or more, pack 2
    rotates by one; this is order diversification, not statistical balance.
    Replay remains blocked pending a separately reviewed evidence binding.
    """
    catalog(profiles)
    if (type(categories) is not tuple or not categories or
            any(type(c) is not str or c not in CATEGORIES for c in categories) or
            len(set(categories)) != len(categories)):
        raise ValueError("invalid categories")
    if type(call_limit) is not int or not 1 <= call_limit <= 4096:
        raise ValueError("invalid call limit")
    if len(profiles) == 2:
        second = profiles[::-1]
    else:
        second = profiles[1:] + profiles[:1]
    cells = []
    # Coverage replay and equal-evidence controls were one six-case model
    # batch in the original runner. Diagnostics ran only after main packs.
    batches = []
    for phase in (False, True):
        chosen = tuple(c for c in categories if (c in ("document-probe", "burst")) == phase)
        for pack, ordered in ((1, profiles), (2, second)):
            seen = set()
            for category in chosen:
                mode = CATEGORIES[category][0]
                if mode in seen:
                    continue
                seen.add(mode)
                batches.append((pack, ordered, tuple(c for c in chosen if CATEGORIES[c][0] == mode)))
    for pack, ordered, group in batches:
        for profile in ordered:
            for category in group:
                mode, cases, cap = CATEGORIES[category]
                if cap > profile.output_limit:
                    raise ValueError("category exceeds profile output limit")
                # The frozen v1 wire uses a 4096-token context and think=False.
                # NQ2 alone uses Core's structured response schema. A profile is
                # a claim, not proof that the provider implements these controls.
                if profile.profile.context_size < 4096 or "off" not in profile.thinking_modes:
                    raise ValueError("profile lacks frozen request controls")
                if category == "adventure" and not profile.structured:
                    raise ValueError("profile lacks structured output support")
                for case in cases:
                    cells.append(PlannedCase(pack, category, mode, case,
                                             profile.identifier, cap,
                                             "blocked" if category == "replay" else "planned"))
    if len(cells) > call_limit:
        raise ValueError("schedule exceeds explicit call limit")
    return tuple(cells)
