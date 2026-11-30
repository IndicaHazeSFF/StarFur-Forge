"""Test-owned commitments over fictional inputs; never retrieve or run a model."""
from dataclasses import replace
from hashlib import sha256
import json
from pathlib import Path
import unittest

from pipeline.benchmark import BenchmarkModelProfile, BenchmarkRunManifest
from pipeline.benchmark_comparison import (
    KnowledgeSeedEvidence, ModelComparisonEvidence, evaluate_knowledge_seed_comparison,
)


def digest(value):
    return sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()


class KnowledgeSeedFixtureTests(unittest.TestCase):
    def setUp(self):
        path = Path(__file__).with_name("fixtures") / "knowledge_seed_v1.json"
        self.fixture = json.loads(path.read_text(encoding="utf-8"))

    def test_held_out_expectations_are_separate_and_namespace_bound(self):
        fixture = self.fixture
        self.assertEqual("fictional-test-only", fixture["scope"])
        self.assertEqual("knowledge-seed-v1", fixture["fixture_id"])
        references = {item["id"] for item in fixture["references"]}
        experiences = {item["id"] for item in fixture["verified_experiences"]}
        self.assertEqual(len(fixture["references"]), len(references))
        self.assertEqual(len(fixture["verified_experiences"]), len(experiences))
        self.assertTrue(references.isdisjoint(experiences))
        self.assertEqual(len(fixture["held_out_cases"]), len({case["id"] for case in fixture["held_out_cases"]}))
        for item in (*fixture["references"], *fixture["verified_experiences"]):
            self.assertNotIn("expected_choice", item)
            self.assertNotIn("question", item)
        for case in fixture["held_out_cases"]:
            self.assertTrue(set(case["required_references"]) <= references)
            self.assertTrue(set(case["required_experiences"]) <= experiences)
        self.assertTrue(any(c["required_references"] and not c["required_experiences"]
                            for c in fixture["held_out_cases"]))
        self.assertTrue(any(c["required_experiences"] for c in fixture["held_out_cases"]))
        self.assertTrue(all(item["verification_id"] for item in fixture["verified_experiences"]))

    def test_commitments_hold_cases_fixed_and_expose_only_declared_collections(self):
        fixture = self.fixture
        cases = digest(fixture["held_out_cases"])
        seed = digest(fixture["references"])
        experience = digest(fixture["verified_experiences"])
        self.assertEqual(3, len({cases, seed, experience}))
        model = BenchmarkModelProfile("internal", "synthetic", "q4", 4096)
        run = BenchmarkRunManifest(fixture["fixture_id"], "held-out-exercise", model,
            "a" * 64, seed=420, hardware={"profile": "fixture"}, git_commit="b" * 40,
            run_id="baseline", started_at="2026-11-30T00:00:00Z")
        base = ModelComparisonEvidence(run, "fixture-v1", cases, "c" * 64, "d" * 64,
                                       "e" * 64, "f" * 64)
        seeded = replace(base, manifest=replace(run, run_id="seed"))
        experienced = replace(base, manifest=replace(run, run_id="experience"))
        conditions = (
            KnowledgeSeedEvidence(base, "no_memory"),
            KnowledgeSeedEvidence(seeded, "seed_only", seed),
            KnowledgeSeedEvidence(experienced, "seed_plus_experience", seed, experience),
        )
        self.assertEqual("metadata_compatible", evaluate_knowledge_seed_comparison(conditions)["status"])
        changed = replace(conditions[-1], seed_collection=digest(["different reference"]))
        result = evaluate_knowledge_seed_comparison((*conditions[:2], changed))
        self.assertEqual(["seed_collection_mismatch"], result["reasons"])
        self.assertNotIn(seed, json.dumps(result))
