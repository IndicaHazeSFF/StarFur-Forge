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
from pipeline.knowledge_seed_eval import score_knowledge_seed_case
from pipeline.knowledge_seed_trial import build_knowledge_trial_request, score_knowledge_trial_response
from pipeline.document_context import build_document_context_packet
from pipeline.document_intake import prepare_document_text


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
        self.assertEqual(2, fixture["fixture_revision"])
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
        base = ModelComparisonEvidence(run, f'fixture-revision-{fixture["fixture_revision"]}', cases, "c" * 64, "d" * 64,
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

    def _score(self, index, *, visible=(), citations=(), choice=None):
        case = self.fixture["held_out_cases"][index]
        return score_knowledge_seed_case(
            expected_choice=case["expected_choice"],
            required_references=tuple(case["required_references"]),
            required_experiences=tuple(case["required_experiences"]),
            visible_evidence=visible, cited_evidence=citations,
            answer_choice=case["expected_choice"] if choice is None else choice,
        )

    def test_chance_correctness_does_not_earn_attribution(self):
        score = self._score(0)
        self.assertTrue(score.choice_correct)
        self.assertFalse(score.reference_attribution)
        self.assertIsNone(score.lesson_transfer)
        hallucinated = self._score(0, citations=("REF-001",))
        self.assertFalse(hallucinated.reference_attribution)
        self.assertEqual(hallucinated.unavailable_citation_count, 1)
        attributed = self._score(0, visible=("REF-001", "REF-002"), citations=("REF-001", "REF-002"))
        self.assertTrue(attributed.reference_attribution)
        self.assertEqual(attributed.unexpected_citation_count, 1)

    def test_lesson_transfer_requires_a_correct_choice_and_visible_experience(self):
        for visible, citations, choice, expected in (
            (("REF-001",), ("REF-001",), None, False),
            (("REF-001",), ("EXP-001",), None, False),
            (("EXP-001",), ("EXP-001",), "make_footer_wider", False),
            (("EXP-001",), ("EXP-001",), None, True),
        ):
            with self.subTest(visible=visible, citations=citations, choice=choice):
                score = self._score(1, visible=visible, citations=citations, choice=choice)
                self.assertIs(score.lesson_transfer, expected)
                self.assertIsNone(score.reference_attribution)

    def test_malformed_and_duplicate_labels_are_refused(self):
        for citations in (("REF-001", "REF-001"), ("EXP-0001",), ("raw text",), ["REF-001"]):
            with self.subTest(citations=citations), self.assertRaises(ValueError):
                self._score(0, citations=citations)
        with self.assertRaises(ValueError):
            self._score(0, choice="not freeform text")

    def test_disposable_reference_intake_produces_actual_selected_ids_for_scoring(self):
        records = self.fixture["references"]
        prepared = {
            record["id"]: prepare_document_text(
                record["text"], f'{record["id"]}.md',
                domain="project:knowledge-seed-fixture", overlap_paragraphs=0,
            ) for record in records
        }

        def reference_ids(query):
            selected = []
            for ref, document in prepared.items():
                packet = build_document_context_packet(document, query, limit=1)
                self.assertEqual(packet.domain, "project:knowledge-seed-fixture")
                self.assertEqual(packet.source_id, document.source_id)
                if packet.chunks:
                    selected.append(ref)
            return tuple(selected)

        held_out = self.fixture["held_out_cases"]
        references = reference_ids(held_out[0]["question"])
        self.assertEqual(references, ("REF-001",))
        self.assertEqual(reference_ids("volcano tectonic basalt"), ())
        self.assertTrue(self._score(0, visible=references, citations=references).reference_attribution)
        self.assertFalse(self._score(0, citations=references).reference_attribution)

        # Separate test evidence supplies the prior outcome only in the
        # experience condition; document preparation never creates it.
        lesson_refs = reference_ids(held_out[1]["question"])
        fixture_experience = tuple(item["id"] for item in self.fixture["verified_experiences"])
        self.assertTrue(set(lesson_refs).isdisjoint(fixture_experience))
        self.assertFalse(self._score(1, visible=lesson_refs, citations=fixture_experience).lesson_transfer)
        self.assertTrue(self._score(
            1, visible=lesson_refs + fixture_experience, citations=fixture_experience,
        ).lesson_transfer)

    def test_dry_run_builds_six_packets_without_answer_keys_or_cross_condition_history(self):
        records = self.fixture["references"]
        lessons = self.fixture["verified_experiences"]
        for index, case in enumerate(self.fixture["held_out_cases"]):
            choice_rows = tuple(tuple(row) for row in case["choices"])
            self.assertIn(case["expected_choice"], {key for key, _ in choice_rows})
            # Lexical selection is measured; the prior lesson is a separate
            # synthetic input supplied only to the experience condition.
            selected = tuple(
                (row["id"], part.chunk.text)
                for row in records
                for part in build_document_context_packet(
                    prepare_document_text(row["text"], row["id"] + ".md"),
                    case["question"], limit=1,
                ).chunks
            )
            experiential = tuple((row["id"], row["text"]) for row in lessons) if index == 1 else ()
            for exposed in ((), selected, selected + experiential):
                with self.subTest(case=case["id"], exposed=tuple(row[0] for row in exposed)):
                    kwargs = dict(question=case["question"], choices=choice_rows, evidence=exposed)
                    packet = build_knowledge_trial_request(**kwargs)
                    self.assertEqual(packet, build_knowledge_trial_request(**kwargs))
                    payload = json.loads(packet.payload_json)
                    self.assertEqual({"question", "choices", "evidence"}, set(payload))
                    self.assertEqual(case["question"], payload["question"])
                    self.assertEqual(list(choice_rows), [(c["id"], c["text"]) for c in payload["choices"]])
                    self.assertEqual(packet.visible_evidence, tuple(e["id"] for e in payload["evidence"]))
                    self.assertEqual(exposed, tuple((e["id"], e["text"]) for e in payload["evidence"]))
                    self.assertNotIn("verification_id", packet.payload_json)
                    self.assertEqual(packet.request_sha256, sha256(
                        (packet.instruction + "\n" + packet.payload_json).encode("ascii"),
                    ).hexdigest())

    def test_dry_run_refuses_duplicate_evidence_or_oversize_serialization(self):
        choices = (("choose_a", "first"), ("choose_b", "second"))
        with self.assertRaises(ValueError):
            build_knowledge_trial_request(question="A?", choices=choices,
                evidence=(("REF-001", "a"), ("REF-001", "b")))
        with self.assertRaisesRegex(ValueError, "byte limit"):
            build_knowledge_trial_request(question="A?", choices=choices, evidence=tuple(
                (f"REF-{i:03}", "雪" * 1200) for i in range(3)
            ))

    def test_response_is_scored_against_the_exact_request_visibility(self):
        case = self.fixture["held_out_cases"][1]
        choice = case["expected_choice"]
        kwargs = dict(question=case["question"], choices=tuple(tuple(row) for row in case["choices"]))
        response = json.dumps({"choice": choice, "citations": ["EXP-001"]})
        key = dict(expected_choice=choice, required_references=(), required_experiences=("EXP-001",))
        baseline = build_knowledge_trial_request(**kwargs, evidence=())
        experienced = build_knowledge_trial_request(**kwargs, evidence=(("EXP-001", "fixture lesson"),))
        guessed = score_knowledge_trial_response(baseline, response, **key)
        credited = score_knowledge_trial_response(experienced, response, **key)
        self.assertTrue(guessed.choice_correct)
        self.assertFalse(guessed.lesson_transfer)
        self.assertEqual(1, guessed.unavailable_citation_count)
        self.assertTrue(credited.lesson_transfer)
        self.assertEqual(0, credited.unavailable_citation_count)

    def test_response_contract_rejects_nonexact_or_oversize_replies(self):
        packet = build_knowledge_trial_request(question="A?", evidence=(),
            choices=(("choose_a", "first"), ("choose_b", "second")))
        for raw in (
            'extra {"choice":"choose_a","citations":[]}',
            '{"choice":"choose_a","choice":"choose_b","citations":[]}',
            '{"choice":"other","citations":[]}', '{"choice":"choose_a","citations":"REF-001"}',
            '{"choice":"choose_a","citations":[],"reasoning":"not requested"}',
            '{"choice":"choose_a","citations":["REF-001","REF-001"]}',
            '{"choice":"choose_a","citations":[]} ' + " " * 1024,
        ):
            with self.subTest(raw=raw[:60]), self.assertRaises(ValueError):
                score_knowledge_trial_response(packet, raw, expected_choice="choose_a",
                    required_references=(), required_experiences=())

    def test_supporting_reference_is_neither_unexpected_nor_lesson_evidence(self):
        packet = build_knowledge_trial_request(question="A?", evidence=(("REF-001", "guide"),),
            choices=(("choose_a", "first"), ("choose_b", "second")))
        key = dict(expected_choice="choose_a", required_references=(),
                   required_experiences=("EXP-002",), supporting_references=("REF-001",))
        score = score_knowledge_trial_response(packet,
            '{"choice":"choose_a","citations":["REF-001","EXP-001"]}', **key)
        self.assertTrue(score.choice_correct)
        self.assertIsNone(score.reference_attribution)
        self.assertFalse(score.lesson_transfer)
        self.assertEqual(1, score.unexpected_citation_count)
        self.assertEqual(1, score.unavailable_citation_count)
        empty = build_knowledge_trial_request(question="A?", evidence=(),
            choices=(("choose_a", "first"), ("choose_b", "second")))
        score = score_knowledge_trial_response(empty,
            '{"choice":"choose_a","citations":["REF-001"]}', **key)
        self.assertEqual(0, score.unexpected_citation_count)
        self.assertEqual(1, score.unavailable_citation_count)
