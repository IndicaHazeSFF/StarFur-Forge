"""Pure declared-metadata eligibility for model scaling and knowledge-seed runs.

No discovery, hashing of files, provider invocation, ledger access or export.
Caller-supplied hashes are commitments, not independently verified evidence.
Other architecture ablations and hardware comparisons need separate policy.
"""
from __future__ import annotations

from dataclasses import dataclass
import re

from pipeline.benchmark import (
    MAX_SCALING_PROFILES, BenchmarkRunManifest, benchmark_label, parse_benchmark_manifest,
)

COMPARISON_SCHEMA_VERSION = "starfur-model-comparison-v1"
KNOWLEDGE_SEED_SCHEMA_VERSION = "starfur-knowledge-seed-comparison-v1"
_KNOWLEDGE_CONDITIONS = frozenset({"no_memory", "seed_only", "seed_plus_experience"})
_DIGEST = re.compile(r"[0-9a-f]{64}\Z", re.ASCII)
_COMMIT = re.compile(r"(?:[0-9a-f]{40}|[0-9a-f]{64})\Z", re.ASCII)
_MISSING_REASONS = frozenset({"run_identity_missing", "git_revision_unresolved",
    "seed_missing", "hardware_missing", "context_size_missing", "quantization_missing",
    "architecture_fingerprint_unresolved"})
_MISMATCH_FIELDS = (
    ("benchmark_version", "benchmark_version_mismatch"),
    ("fixture_fingerprint", "fixture_mismatch"),
    ("policy_fingerprint", "policy_mismatch"),
    ("metric_fingerprint", "metric_contract_mismatch"),
    ("runtime_fingerprint", "runtime_mismatch"),
)
_MANIFEST_FIELDS = (
    ("benchmark_id", "benchmark_id_mismatch"), ("workload", "workload_mismatch"),
    ("architecture_fingerprint", "architecture_mismatch"), ("seed", "seed_mismatch"),
    ("hardware", "hardware_mismatch"), ("git_commit", "git_revision_mismatch"),
)
_INCOMPATIBLE_REASONS = frozenset({"duplicate_run_identity", "no_model_variation",
    "context_size_mismatch", *(reason for _, reason in _MISMATCH_FIELDS),
    *(reason for _, reason in _MANIFEST_FIELDS)})
_KNOWLEDGE_MISMATCHES = (_INCOMPATIBLE_REASONS - {"no_model_variation", "context_size_mismatch"}) | {
    "condition_coverage_mismatch", "model_configuration_mismatch", "seed_collection_mismatch",
}


def _digest(value: str) -> str:
    if not isinstance(value, str) or not _DIGEST.fullmatch(value):
        raise ValueError("comparison binding requires an exact SHA-256 digest")
    return value


@dataclass(frozen=True)
class ModelComparisonEvidence:
    """One manifest plus caller-declared fixture/policy/measurement commitments."""

    manifest: BenchmarkRunManifest
    benchmark_version: str
    fixture_fingerprint: str
    policy_fingerprint: str
    metric_fingerprint: str
    runtime_fingerprint: str
    model_fingerprint: str

    def __post_init__(self):
        if not isinstance(self.manifest, BenchmarkRunManifest):
            raise ValueError("comparison requires a validated benchmark manifest")
        # Defensive revalidation; never accept a loose profile/manifest mapping.
        object.__setattr__(self, "manifest", parse_benchmark_manifest(self.manifest.to_dict()))
        object.__setattr__(self, "benchmark_version", benchmark_label(self.benchmark_version))
        for field in ("fixture_fingerprint", "policy_fingerprint", "metric_fingerprint",
                "runtime_fingerprint", "model_fingerprint"):
            _digest(getattr(self, field))


@dataclass(frozen=True)
class ModelComparisonDecision:
    status: str
    reasons: tuple[str, ...]
    run_count: int
    model_configuration_count: int

    def __post_init__(self):
        if any(isinstance(value, bool) or not isinstance(value, int) for value in
                (self.run_count, self.model_configuration_count)) or not (
                2 <= self.run_count <= MAX_SCALING_PROFILES and
                1 <= self.model_configuration_count <= self.run_count):
            raise ValueError("comparison counts are invalid")
        if not isinstance(self.status, str):
            raise ValueError("comparison outcome is invalid")
        allowed = {"metadata_compatible": frozenset(), "insufficient_metadata": _MISSING_REASONS,
            "incompatible": _INCOMPATIBLE_REASONS}.get(self.status)
        if allowed is None or not isinstance(self.reasons, tuple) or any(
                not isinstance(reason, str) or reason not in allowed for reason in self.reasons):
            raise ValueError("comparison outcome is invalid")
        if self.reasons != tuple(sorted(set(self.reasons))) or (
                (self.status == "metadata_compatible") != (not self.reasons)):
            raise ValueError("comparison reasons are inconsistent")
        if self.status == "metadata_compatible" and self.model_configuration_count < 2:
            raise ValueError("comparison requires model variation")

    def to_dict(self) -> dict:
        """Counts and closed labels only; omit run IDs, hashes and environment."""
        return {"schema_version": COMPARISON_SCHEMA_VERSION, "status": self.status,
            "reasons": list(self.reasons), "run_count": self.run_count,
            "model_configuration_count": self.model_configuration_count}


def _missing_metadata(evidence):
    missing = set()
    for item in evidence:
        manifest = item.manifest
        if manifest.run_id is None:
            missing.add("run_identity_missing")
        if manifest.git_commit is None or not _COMMIT.fullmatch(manifest.git_commit):
            missing.add("git_revision_unresolved")
        if not _DIGEST.fullmatch(manifest.architecture_fingerprint):
            missing.add("architecture_fingerprint_unresolved")
        if manifest.seed is None:
            missing.add("seed_missing")
        if not manifest.hardware:
            missing.add("hardware_missing")
        if manifest.model_profile.context_size is None:
            missing.add("context_size_missing")
        if manifest.model_profile.quantization is None:
            missing.add("quantization_missing")
    return missing


def _shared_control_mismatches(evidence):
    incompatible = set()
    if len({item.manifest.run_id for item in evidence}) != len(evidence):
        incompatible.add("duplicate_run_identity")
    first = evidence[0]
    for item in evidence[1:]:
        for field, reason in _MISMATCH_FIELDS:
            if getattr(item, field) != getattr(first, field):
                incompatible.add(reason)
        for field, reason in _MANIFEST_FIELDS:
            if getattr(item.manifest, field) != getattr(first.manifest, field):
                incompatible.add(reason)
    return incompatible


def comparison_control_issues(evidence):
    """Return missing and mismatched declarations before an experiment's axis rules.

    Internal comparison building block, never a positive eligibility decision.
    Context, model identity and the allowed intervention belong to the caller.
    """
    if not isinstance(evidence, (list, tuple)) or not 2 <= len(evidence) <= MAX_SCALING_PROFILES:
        raise ValueError("comparison requires two to 32 evidence records")
    if not all(isinstance(item, ModelComparisonEvidence) for item in evidence):
        raise ValueError("comparison evidence is invalid")
    return _missing_metadata(evidence), _shared_control_mismatches(evidence)


def evaluate_model_scaling_comparison(
    evidence: list[ModelComparisonEvidence] | tuple[ModelComparisonEvidence, ...],
) -> ModelComparisonDecision:
    """Accept only complete, matched declarations; never rank results or run work."""
    missing, incompatible = comparison_control_issues(evidence)
    configurations = {(item.manifest.model_profile.provider, item.manifest.model_profile.model,
        item.manifest.model_profile.quantization, item.model_fingerprint) for item in evidence}
    if missing:
        return ModelComparisonDecision("insufficient_metadata", tuple(sorted(missing)),
            len(evidence), len(configurations))
    if len(configurations) < 2:
        incompatible.add("no_model_variation")
    if len({item.manifest.model_profile.context_size for item in evidence}) != 1:
        incompatible.add("context_size_mismatch")
    return ModelComparisonDecision("incompatible" if incompatible else "metadata_compatible",
        tuple(sorted(incompatible)), len(evidence), len(configurations))


@dataclass(frozen=True)
class KnowledgeSeedEvidence:
    """One declared condition; collection commitments never attest actual retrieval."""

    run: ModelComparisonEvidence
    condition: str
    seed_collection: str | None = None
    experience_collection: str | None = None

    def __post_init__(self):
        if type(self.run) is not ModelComparisonEvidence:
            raise ValueError("knowledge comparison requires validated run evidence")
        if not isinstance(self.condition, str) or self.condition not in _KNOWLEDGE_CONDITIONS:
            raise ValueError("knowledge comparison condition is invalid")
        needs_seed = self.condition != "no_memory"
        needs_experience = self.condition == "seed_plus_experience"
        if (self.seed_collection is not None) != needs_seed or (
                self.experience_collection is not None) != needs_experience:
            raise ValueError("collection commitments do not match the declared condition")
        if needs_seed:
            _digest(self.seed_collection)
        if needs_experience:
            _digest(self.experience_collection)


def evaluate_knowledge_seed_comparison(evidence) -> dict[str, object]:
    """Check three declared run conditions; return closed labels, not evidence or scores."""
    if not isinstance(evidence, (list, tuple)) or len(evidence) != 3 or not all(
            type(item) is KnowledgeSeedEvidence for item in evidence):
        raise ValueError("knowledge comparison requires exactly three declared runs")
    runs = tuple(item.run for item in evidence)
    missing = _missing_metadata(runs)
    conditions = {item.condition: item for item in evidence}
    mismatch = _shared_control_mismatches(runs)
    if any((run.manifest.model_profile, run.model_fingerprint) !=
           (runs[0].manifest.model_profile, runs[0].model_fingerprint) for run in runs[1:]):
        mismatch.add("model_configuration_mismatch")
    if conditions.keys() != _KNOWLEDGE_CONDITIONS:
        mismatch.add("condition_coverage_mismatch")
    elif conditions["seed_only"].seed_collection != conditions["seed_plus_experience"].seed_collection:
        mismatch.add("seed_collection_mismatch")
    assert mismatch <= _KNOWLEDGE_MISMATCHES
    return {"schema_version": KNOWLEDGE_SEED_SCHEMA_VERSION,
        "status": "insufficient_metadata" if missing else "incompatible" if mismatch else "metadata_compatible",
        "reasons": sorted(missing or mismatch), "run_count": len(runs)}


__all__ = ["COMPARISON_SCHEMA_VERSION", "ModelComparisonEvidence",
    "ModelComparisonDecision", "evaluate_model_scaling_comparison",
    "KNOWLEDGE_SEED_SCHEMA_VERSION", "KnowledgeSeedEvidence", "evaluate_knowledge_seed_comparison"]
