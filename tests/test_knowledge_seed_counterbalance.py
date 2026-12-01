"""Offline tests for counterbalanced, fictional history. No provider or store."""

import json
from dataclasses import replace
from pathlib import Path
import unittest

from pipeline.knowledge_seed_trial import build_knowledge_trial_request, score_knowledge_trial_response
from pipeline.knowledge_seed_trial import (
    KnowledgeOrderReply, build_knowledge_order_plan, score_knowledge_order_plan,
)
from pipeline.knowledge_seed_eval import KnowledgeSeedPairCell, summarize_knowledge_seed_pairs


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


class HeldOutEvidenceOrderTests(unittest.TestCase):
    def setUp(self):
        self.fixture = json.loads(
            Path(__file__).with_name("fixtures").joinpath("knowledge_seed_v3.json").read_text(encoding="utf-8")
        )

    def _build(self, pair, *, current, order):
        options = tuple(tuple(row) for row in pair["choices"])
        reference = ("REF-001", pair["reference"])
        stale = next(option for option in pair["older"] if option != current)
        records = (("EXP-002", pair["current"][current]), ("EXP-001", pair["older"][stale]))
        evidence = {"no_memory": (), "seed_only": (reference,),
                    "current_first": (reference, *records), "current_last": (reference, *records[::-1])}
        return build_knowledge_trial_request(question=pair["question"], choices=options, evidence=evidence[order])

    def test_two_fresh_pairs_hide_the_world_in_controls_and_reverse_both_evidence_orders(self):
        self.assertEqual("fictional-test-only", self.fixture["scope"])
        self.assertEqual(2, len({pair["id"] for pair in self.fixture["pairs"]}))
        for pair in self.fixture["pairs"]:
            a, b = (row[0] for row in pair["choices"][:2])
            self.assertEqual({a, b}, set(pair["older"]))
            self.assertEqual({a, b}, set(pair["current"]))
            for control in ("no_memory", "seed_only"):
                self.assertEqual(self._build(pair, current=a, order=control),
                                 self._build(pair, current=b, order=control))
            for choice in (a, b):
                first = self._build(pair, current=choice, order="current_first")
                last = self._build(pair, current=choice, order="current_last")
                self.assertNotEqual(first.request_sha256, last.request_sha256)
                self.assertEqual(("REF-001", "EXP-002", "EXP-001"), first.visible_evidence)
                self.assertEqual(("REF-001", "EXP-001", "EXP-002"), last.visible_evidence)
                for packet in (first, last):
                    self.assertNotIn(pair["id"], packet.payload_json)
                    for cited, expected in (("EXP-002", True), ("EXP-001", False)):
                        result = score_knowledge_trial_response(packet,
                            json.dumps({"choice": choice, "citations": [cited]}),
                            expected_choice=choice, required_references=(),
                            required_experiences=("EXP-002",))
                        self.assertIs(result.lesson_transfer, expected)

    def _scored_cells(self):
        for pair in self.fixture["pairs"]:
            for world, (choice, _) in zip(("a", "b"), pair["choices"][:2], strict=True):
                for order in ("current_first", "current_last"):
                    packet = self._build(pair, current=choice, order=order)
                    score = score_knowledge_trial_response(packet,
                        json.dumps({"choice": choice, "citations": ["EXP-002"]}),
                        expected_choice=choice, required_references=(),
                        required_experiences=("EXP-002",))
                    yield KnowledgeSeedPairCell(pair["id"], world, order, score)

    def test_pair_robustness_counts_both_worlds_and_orders(self):
        pairs = tuple(pair["id"] for pair in self.fixture["pairs"])
        cells = tuple(self._scored_cells())
        all_correct = summarize_knowledge_seed_pairs(pairs, cells)
        self.assertEqual((2, 2, 2, 2), (all_correct.complete_pairs, all_correct.current_first_pairs,
            all_correct.current_last_pairs, all_correct.order_robust_pairs))
        self.assertEqual(all_correct, summarize_knowledge_seed_pairs(pairs, cells[::-1]))
        not_grounded = replace(cells[1], score=replace(cells[1].score, lesson_transfer=False))
        changed = summarize_knowledge_seed_pairs(pairs, (cells[0], not_grounded, *cells[2:]))
        self.assertEqual((2, 2, 1, 1), (changed.complete_pairs, changed.current_first_pairs,
            changed.current_last_pairs, changed.order_robust_pairs))

    def test_invalid_and_unobserved_cells_remain_in_the_denominator(self):
        pairs = tuple(pair["id"] for pair in self.fixture["pairs"])
        cells = tuple(self._scored_cells())
        result = summarize_knowledge_seed_pairs(pairs, (replace(cells[0], score=None), *cells[1:-1]))
        self.assertEqual((2, 6, 1, 1, 0, 0), (result.pair_count, result.valid_cells,
            result.invalid_cells, result.unobserved_cells, result.complete_pairs, result.order_robust_pairs))
        for bad in ((cells[0], cells[0]), (replace(cells[0], pair_id="PAIR-999"),),
                    (replace(cells[0], score=replace(cells[0].score, lesson_transfer=None)),)):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                summarize_knowledge_seed_pairs(pairs, bad)

    def test_offline_plan_binds_all_eight_packets_and_refuses_reused_replies(self):
        plan = build_knowledge_order_plan(self.fixture)
        self.assertEqual(plan, build_knowledge_order_plan(self.fixture))
        self.assertEqual(8, len(plan.steps))
        replies = []
        for step in plan.steps:
            pair = next(pair for pair in self.fixture["pairs"] if pair["id"] == step.pair_id)
            self.assertEqual(self._build(pair, current=step.expected_choice, order=step.order), step.request)
            replies.append(KnowledgeOrderReply(step.pair_id, step.world, step.order,
                step.request.request_sha256, json.dumps({
                    "choice": step.expected_choice, "citations": ["EXP-002"],
                })))
        summary = score_knowledge_order_plan(plan, plan_sha256=plan.plan_sha256, replies=tuple(replies))
        self.assertEqual(2, summary.order_robust_pairs)
        for bad in ((replies[0], replies[0]), (replace(replies[0], order=replies[1].order),),
                    (replace(replies[0], world="b"),), (replace(replies[0], pair_id="PAIR-999"),)):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                score_knowledge_order_plan(plan, plan_sha256=plan.plan_sha256, replies=bad)
        with self.assertRaises(ValueError):
            score_knowledge_order_plan(plan, plan_sha256="0" * 64, replies=())
        partial = score_knowledge_order_plan(plan, plan_sha256=plan.plan_sha256,
            replies=(replace(replies[0], response="malformed"), *replies[1:-1]))
        self.assertEqual((1, 1, 0), (partial.invalid_cells, partial.unobserved_cells, partial.order_robust_pairs))
