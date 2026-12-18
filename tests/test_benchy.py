"""Synthetic declarations and the frozen schedule. No model or ledger access."""
from dataclasses import replace
import json
import unittest
from unittest.mock import patch

from pipeline.benchmark import BenchmarkModelProfile, BenchmarkRunManifest
from pipeline.benchmark_comparison import ModelComparisonEvidence
from pipeline.benchy import (
    BenchyArm, CaseReceipt, CATEGORIES, SUITE, VERSION, compare_arms, scenario_ids,
)
from pipeline.nemotron_qwen_plan import MAIN_STAGES
from scripts import nemotron_qwen_bench as original


def arm(name="a", model="1", category="chat"):
    profile = BenchmarkModelProfile("local", "synthetic-" + model, "q4", 4096)
    manifest = BenchmarkRunManifest(SUITE, category, profile, "a" * 64, seed=17,
        hardware={"profile": "test-host"}, git_commit="a" * 40, run_id=name,
        started_at="2026-12-18T00:00:00Z")
    run = ModelComparisonEvidence(manifest, VERSION, "b"*64, "c"*64, "d"*64, "e"*64, model*64)
    return BenchyArm(run, "fixture", model*64, "stock",
        tuple(CaseReceipt(key, "miss", f"{i:064x}") for i, key in enumerate(scenario_ids(category))))


def manifest_change(item, **changes):
    return replace(item, run=replace(item.run, manifest=replace(item.run.manifest, **changes)))


class BenchyTests(unittest.TestCase):
    def setUp(self):
        self.base = arm()
        self.other = arm("b", "2")
        self.tuned = replace(arm("c"), adapter="9"*64)
        self.revision = manifest_change(arm("d"), architecture_fingerprint="5"*64, git_commit="6"*40)

    def test_original_all_facts_fake_wire_matrix_still_matches_december_baseline(self):
        with patch.object(original, "api", side_effect=AssertionError):
            self.assertEqual(original.rehearsal(),
                "68c6a4401748d545b1f0ae4d560e0439e8f75d90e3dfe7f9944fb9a0928bbe23")

    def test_frozen_packs_and_diagnostics_have_disjoint_slots(self):
        keys = [k for category in CATEGORIES for k in scenario_ids(category)]
        self.assertEqual(len(keys), 46)
        self.assertEqual(len(set(keys)), 46)
        for stage, count, cap in MAIN_STAGES:
            mode = "recall" if stage == "NQ5" else stage
            for pack in (1, 2):
                for case in range(1, count+1):
                    self.assertIn(f"{pack}:{mode}:{case}", keys)
            self.assertEqual({cap}, {x[2] for x in CATEGORIES.values() if x[0] == mode})
        self.assertEqual(("1:burst:1", "1:burst:3", "2:burst:1", "2:burst:3"), scenario_ids("burst"))
        self.assertEqual(("1:recall:5", "1:recall:6", "2:recall:5", "2:recall:6"),
                         scenario_ids("equal-evidence"))
        with self.assertRaises(TypeError):
            CATEGORIES["chat"] = ()

    def test_only_intended_axis_changes(self):
        for axis, candidate in (("model", self.other), ("architecture", self.revision),
                                ("adapter", self.tuned)):
            with self.subTest(axis=axis):
                result = compare_arms(axis, self.base, candidate)
                self.assertEqual("metadata_compatible", result["status"])
                self.assertEqual(result, compare_arms(axis, candidate, self.base))
                self.assertEqual(8, result["matched_inputs"])
                for other_axis in {"model", "architecture", "adapter"} - {axis}:
                    self.assertEqual("incompatible", compare_arms(other_axis, self.base, candidate)["status"])
                for marker in ("synthetic-", "test-host", "d"*64, "9"*64):
                    self.assertNotIn(marker, json.dumps(result))

    def test_alias_and_docs_only_commit_are_not_interventions(self):
        alias = replace(self.other, run=replace(self.other.run, model_fingerprint="1"*64))
        self.assertIn("no_model_variation", compare_arms("model", self.base, alias)["reasons"])
        docs = manifest_change(arm("b"), git_commit="b"*40)
        self.assertIn("no_architecture_variation", compare_arms("architecture", self.base, docs)["reasons"])
        self.assertIn("duplicate_run_identity", compare_arms("model", self.base, arm("a", "2"))["reasons"])

    def test_strict_controls_even_when_architecture_changes(self):
        for axis, item in (("model", self.other), ("architecture", self.revision), ("adapter", self.tuned)):
            for changed in (replace(item, evidence_class="live"), manifest_change(item, seed=18),
                            manifest_change(item, hardware={"profile": "another"}),
                            replace(item, run=replace(item.run, policy_fingerprint="7"*64)),
                            replace(item, run=replace(item.run, metric_fingerprint="7"*64)),
                            replace(item, run=replace(item.run, runtime_fingerprint="7"*64)),
                            replace(item, run=replace(item.run, fixture_fingerprint="7"*64))):
                self.assertEqual("incompatible", compare_arms(axis, self.base, changed)["status"])
            for field, value in (("context_size", 2048), ("quantization", "q8"), ("provider", "alternate")):
                profile = replace(item.run.manifest.model_profile, **{field: value})
                self.assertEqual("incompatible", compare_arms(axis, self.base,
                                 manifest_change(item, model_profile=profile))["status"])
            for field in ("seed", "git_commit", "run_id"):
                self.assertEqual("insufficient_metadata", compare_arms(axis, self.base,
                                 manifest_change(item, **{field: None}))["status"])

    def test_no_silent_cross_template_or_adapter_swap(self):
        for axis, item in (("architecture", self.revision), ("adapter", self.tuned)):
            self.assertIn("base_model_mismatch", compare_arms(axis, self.base,
                          replace(item, template_digest="8"*64))["reasons"])
        self.assertIn("stock_and_adapter_required", compare_arms("adapter",
                      replace(self.base, adapter="5"*64), self.tuned)["reasons"])
        self.assertIn("stock_models_required", compare_arms("model", self.tuned, self.other)["reasons"])

    def test_replay_with_different_evidence_is_descriptive_only(self):
        left, right = arm(category="replay"), arm("b", "2", "replay")
        changed = replace(right.cases[0], input_digest="f"*64)
        result = compare_arms("model", left, replace(right, cases=(changed, *right.cases[1:])))
        self.assertEqual(["input_mismatch"], result["reasons"])
        self.assertEqual(7, result["matched_inputs"])
        self.assertIn("workload_mismatch", compare_arms("model", left, self.other)["reasons"])

    def test_no_erasing_failed_or_unmeasured_slots(self):
        first, *rest = self.other.cases
        for status in ("miss", "abstain", "pass", "partial", "pending_review", "blocked", "not_run"):
            digest = None if status in ("blocked", "not_run") else first.input_digest
            case = replace(first, outcome=status, input_digest=digest)
            decision = compare_arms("model", self.base, replace(self.other, cases=(case, *rest)))
            self.assertEqual(status in ("pass", "miss", "abstain"), decision["status"] == "metadata_compatible")
        for invalid in (rest, tuple(rest), (first, first, *rest[1:]), (*rest, first), (None, *rest)):
            with self.assertRaises(ValueError):
                replace(self.other, cases=invalid)

    def test_invalid_declarations_are_not_exported(self):
        for bad in ("", None, "raw reply", "A"*64, 0):
            with self.assertRaises(ValueError):
                replace(self.base, template_digest=bad)
            with self.assertRaises(ValueError):
                replace(self.base, adapter=bad)
            with self.assertRaises(ValueError):
                replace(self.base.cases[0], input_digest=bad)
        for change in (dict(outcome="blocked"), dict(outcome="invented"), dict(input_digest=None)):
            with self.assertRaises(ValueError):
                replace(self.base.cases[0], **change)
        with self.assertRaises(ValueError):
            compare_arms("auto", self.base, self.other)
        with self.assertRaises(ValueError):
            compare_arms("model", self.base, {})
        with self.assertRaises(ValueError):
            manifest_change(self.base, workload="other")
        with self.assertRaises(ValueError):
            replace(self.base, evidence_class="operator")
        with self.assertRaises(ValueError):
            replace(self.base, run=replace(self.base.run, benchmark_version="old"))
