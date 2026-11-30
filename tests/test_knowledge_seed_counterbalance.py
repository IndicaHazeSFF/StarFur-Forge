"""Offline tests for counterbalanced, fictional history. No provider or store."""

import json
from pathlib import Path
import unittest

from pipeline.knowledge_seed_trial import build_knowledge_trial_request, score_knowledge_trial_response


class CounterbalancedKnowledgeSeedTests(unittest.TestCase):
    def setUp(self):
        self.fixture = json.loads(
            Path(__file__).with_name("fixtures").joinpath("knowledge_seed_v2.json").read_text(encoding="utf-8")
        )

    def packet(self, world, condition):
        fixture = self.fixture
        reference = fixture["reference"]
        evidence = () if condition == "no_memory" else ((reference["id"], reference["text"]),)
        if condition == "seed_plus_experience":
            # Newest comes first so citing the final line is not a recency shortcut.
            for item in reversed(world["history"]):
                layout = {"use_inline": "Inline", "use_portal": "Portal"}[item["passed_choice"]]
                evidence += ((item["id"], f'Local Kestrel verification revision {item["revision"]}: '
                    f"At 175% text, only {layout} kept both popup options visible and interactive."),)
        return build_knowledge_trial_request(question=fixture["question"],
            choices=tuple(tuple(row) for row in fixture["choices"]), evidence=evidence)

    def score(self, world, condition, choice, citations):
        return score_knowledge_trial_response(
            self.packet(world, condition), json.dumps({"choice": choice, "citations": citations}),
            expected_choice=world["expected_choice"], required_references=(),
            required_experiences=tuple(world["required_experience"]),
        )

    def test_reference_only_and_no_memory_packets_cannot_reveal_world(self):
        a, b = self.fixture["worlds"]
        self.assertEqual("fictional-test-only", self.fixture["scope"])
        self.assertNotEqual(a["expected_choice"], b["expected_choice"])
        for condition in ("no_memory", "seed_only"):
            self.assertEqual(self.packet(a, condition), self.packet(b, condition))
        experienced_a = self.packet(a, "seed_plus_experience")
        experienced_b = self.packet(b, "seed_plus_experience")
        self.assertNotEqual(experienced_a.request_sha256, experienced_b.request_sha256)
        self.assertEqual(experienced_a.visible_evidence, experienced_b.visible_evidence)
        self.assertEqual(("REF-001", "EXP-002", "EXP-001"), experienced_a.visible_evidence)
        for world, packet in ((a, experienced_a), (b, experienced_b)):
            self.assertNotIn(world["id"], packet.payload_json)
            self.assertEqual(world["history"][-1]["passed_choice"], world["expected_choice"])

    def test_fixed_guess_cannot_pass_both_and_old_evidence_does_not_earn_transfer(self):
        for condition in ("no_memory", "seed_only", "seed_plus_experience"):
            results = [self.score(w, condition, "use_inline", [])
                       for w in self.fixture["worlds"]]
            self.assertEqual(1, sum(result.choice_correct for result in results))
            self.assertFalse(any(result.lesson_transfer for result in results))
        for world in self.fixture["worlds"]:
            correct = world["expected_choice"]
            self.assertFalse(self.score(world, "seed_plus_experience", correct, ["EXP-001"]).lesson_transfer)
            self.assertTrue(self.score(world, "seed_plus_experience", correct, ["EXP-002"]).lesson_transfer)
            self.assertFalse(self.score(world, "seed_only", correct, ["EXP-002"]).lesson_transfer)
