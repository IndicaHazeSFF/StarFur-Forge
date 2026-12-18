"""Benchy v1: declared, synthetic workload comparisons only.

No discovery, I/O, scoring, model selection or execution. A matching digest
does not attest a run, grant permission or demonstrate a quality difference.
"""
from dataclasses import dataclass
import re
from types import MappingProxyType

from pipeline.benchmark_comparison import ModelComparisonEvidence, comparison_control_issues


SUITE = "benchy-resident"
VERSION = "benchy-resident-v1"
COMPARISON_VERSION = "starfur-benchy-comparison-v1"
_SHA = re.compile(r"[0-9a-f]{64}")
# Category -> original runner mode, case numbers in each pack, token cap.
# Retain separate denominators for extraction, replay, controls and diagnostics.
CATEGORIES = MappingProxyType({
    "chat": ("NQ1", (1, 2, 3, 4), 192),
    "adventure": ("NQ2", (1, 2, 3, 4), 256),
    "interpretation": ("NQ3", (1, 2, 3), 192),
    "document": ("NQ4", (1, 2), 1024),
    "replay": ("recall", (1, 2, 3, 4), 128),
    "equal-evidence": ("recall", (5, 6), 128),
    "document-probe": ("suffix", (1, 2), 1024),
    "burst": ("burst", (1, 3), 192),
})


def scenario_ids(category: str) -> tuple[str, ...]:
    """Frozen order for one category, independent of model and run order."""
    if type(category) is not str or category not in CATEGORIES:
        raise ValueError("unknown Benchy category")
    mode, cases, _ = CATEGORIES[category]
    return tuple(f"{pack}:{mode}:{case}" for pack in (1, 2) for case in cases)


def _sha(value):
    return type(value) is str and _SHA.fullmatch(value) is not None


@dataclass(frozen=True)
class CaseReceipt:
    """One planned slot, including unrun work. Verdicts are supplied, not inferred."""

    scenario: str
    outcome: str
    input_digest: str | None

    def __post_init__(self):
        if type(self.scenario) is not str or len(self.scenario) > 32:
            raise ValueError("invalid scenario")
        if type(self.outcome) is not str or self.outcome not in (
                "pass", "miss", "abstain", "partial", "blocked", "not_run", "pending_review"):
            raise ValueError("invalid outcome")
        if self.outcome in ("blocked", "not_run"):
            if self.input_digest is not None:
                raise ValueError("unsent case cannot declare a submitted input")
        elif not _sha(self.input_digest):
            raise ValueError("expected submitted input fingerprint")


@dataclass(frozen=True)
class BenchyArm:
    """One complete schedule declaration, never raw responses or a launch profile."""

    run: ModelComparisonEvidence
    evidence_class: str
    template_digest: str
    adapter: str  # explicit "stock" or fingerprint of the adapter package
    cases: tuple[CaseReceipt, ...]

    def __post_init__(self):
        if type(self.run) is not ModelComparisonEvidence:
            raise ValueError("expected validated run evidence")
        manifest = self.run.manifest
        if manifest.benchmark_id != SUITE or self.run.benchmark_version != VERSION:
            raise ValueError("unsupported Benchy suite")
        if type(self.evidence_class) is not str or self.evidence_class not in ("fixture", "live"):
            raise ValueError("unsupported evidence class")
        if not _sha(self.template_digest) or type(self.adapter) is not str or (
                self.adapter != "stock" and not _sha(self.adapter)):
            raise ValueError("invalid template or adapter binding")
        expected = scenario_ids(manifest.workload)
        if (type(self.cases) is not tuple or len(self.cases) != len(expected)
                or any(type(c) is not CaseReceipt or c.scenario != key
                       for c, key in zip(self.cases, expected))):
            raise ValueError("expected one ordered receipt per scheduled case")


def compare_arms(axis: str, left: BenchyArm, right: BenchyArm) -> dict:
    """Compare one matched category pair. Only closed labels and counts escape."""
    if type(axis) is not str or axis not in ("model", "architecture", "adapter"):
        raise ValueError("unsupported comparison axis")
    if type(left) is not BenchyArm or type(right) is not BenchyArm:
        raise ValueError("expected two Benchy arms")
    a, b = left.run, right.run
    x, y = a.manifest, b.manifest
    missing, mismatch = comparison_control_issues((a, b))
    if left.evidence_class != right.evidence_class:
        mismatch.add("evidence_class_mismatch")
    for field in ("provider", "quantization", "context_size"):
        if getattr(x.model_profile, field) != getattr(y.model_profile, field):
            mismatch.add(field + "_mismatch")
    if axis == "architecture":
        # A documentation-only commit isn't an architecture intervention.
        if x.architecture_fingerprint == y.architecture_fingerprint:
            mismatch.add("no_architecture_variation")
        mismatch.difference_update(("architecture_mismatch", "git_revision_mismatch"))
    if axis == "model":
        if a.model_fingerprint == b.model_fingerprint:
            mismatch.add("no_model_variation")
        if left.adapter != "stock" or right.adapter != "stock":
            mismatch.add("stock_models_required")
    elif (x.model_profile, a.model_fingerprint, left.template_digest) != (
            y.model_profile, b.model_fingerprint, right.template_digest):
        mismatch.add("base_model_mismatch")
    if axis == "adapter":
        if (left.adapter == "stock") == (right.adapter == "stock"):
            mismatch.add("stock_and_adapter_required")
    elif left.adapter != right.adapter:
        mismatch.add("adapter_mismatch")

    if any(c.outcome in ("blocked", "not_run", "partial", "pending_review")
           for arm in (left, right) for c in arm.cases):
        missing.add("incomplete_cases")
    matched = sum(c.scenario == d.scenario and c.input_digest is not None
                  and c.input_digest == d.input_digest for c, d in zip(left.cases, right.cases))
    if matched != len(left.cases) or matched != len(right.cases):
        mismatch.add("input_mismatch")
    return {
        "schema_version": COMPARISON_VERSION, "axis": axis,
        "status": "insufficient_metadata" if missing else "incompatible" if mismatch else "metadata_compatible",
        "reasons": sorted(missing | mismatch), "matched_inputs": matched,
    }
