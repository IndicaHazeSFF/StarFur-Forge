"""Held-out synthetic Python task; never reads a guide or contacts a provider."""
from hashlib import sha256
import json
import unittest

from pipeline.knowledge_seed_library import SeedSourceInput, prepare_knowledge_seed_collection
from pipeline.knowledge_seed_trial import build_seed_reference_comparison, score_knowledge_trial_response
from scripts import knowledge_seed_tiny_py as tiny_py


DOMAIN = "project:sable-synthetic"
SOURCES = (
    ("sable-patch-keys", "v1",
        "# Sable profile edits\n\nA profile settings patch must preserve an existing value when its key "
        "is absent, and clear it when the caller passes an explicit None. Check key membership before "
        "taking the value; a default lookup returning None does not distinguish the two cases."),
    ("sable-export-order", "v1",
        "# Sable display order\n\nThe settings export sorts profile keys for display. "
        "Export sorting never changes how a patch is applied."),
)
QUESTION = (
    "The Python Sable profile already stores timezone='UTC'. How should a settings patch handle "
    "an omitted timezone key versus timezone=None?"
)
CHOICES = (
    ("clear_both", "Use defaults and clear timezone in both cases."),
    ("check_membership", "Keep the value if the key is absent; clear it if the supplied value is None."),
    ("keep_both", "Keep the existing value in both cases."),
)
ANSWER = "check_membership"
REQUIRED_SOURCE = "sable-patch-keys"


class PythonSeedComparisonTests(unittest.TestCase):
    def test_maintainer_pilot_separates_diagnosis_test_quality_and_source_credit(self):
        plan, required = tiny_py._maintainer_plan()
        self.assertEqual(2, len(required))
        baseline = json.loads(plan.baseline.payload_json)
        seeded = json.loads(plan.seeded.request.payload_json)
        self.assertEqual(baseline, {**seeded, "evidence": []})
        replies = iter((
            json.dumps({"choice": "option_b", "citations": []}),
            json.dumps({"choice": "option_c", "citations": required}),
        ))
        result = tiny_py.run_maintainer(preflight=lambda: "42", recheck=lambda _: None,
            submit=lambda _packet, _timeout: next(replies), unloaded=lambda: True)
        self.assertTrue(result["usable"])
        no_memory, seed_only = (result["scores"][arm] for arm in ("no_memory", "seed_only"))
        self.assertTrue(no_memory["diagnosis_correct"])
        self.assertFalse(no_memory["regression_test_correct"])
        self.assertFalse(no_memory["reference_attribution"])
        self.assertTrue(seed_only["diagnosis_correct"])
        self.assertTrue(seed_only["regression_test_correct"])
        self.assertTrue(seed_only["reference_attribution"])
        self.assertNotIn("option_c", json.dumps(result))
        deferred = tiny_py._maintainer_score(plan.baseline, '{"choice":"defer","citations":[]}', required)
        self.assertTrue(deferred["deferred"])
        self.assertFalse(deferred["diagnosis_correct"])

    def test_tiny_py_selects_only_reviewed_relevant_excerpts_and_scores_two_matched_replies(self):
        plan, (required,) = tiny_py._plan()
        self.assertEqual({"partial-updates", "export-order"},
            {item.source_key for item in plan.seeded.citations})
        baseline = json.loads(plan.baseline.payload_json)
        seeded = json.loads(plan.seeded.request.payload_json)
        self.assertEqual(baseline, {**seeded, "evidence": []})
        packets = []

        def submit(packet, timeout):
            packets.append(packet)
            self.assertEqual(75, timeout)
            return json.dumps({"choice": "distinguish", "citations": [required] if len(packets) == 2 else []})

        result = tiny_py.run_tiny_py(preflight=lambda: "42", recheck=lambda pid: self.assertEqual("42", pid),
            submit=submit, unloaded=lambda: True)
        self.assertEqual([plan.baseline, plan.seeded.request], packets)
        self.assertTrue(result["usable"])
        self.assertFalse(result["scores"]["no_memory"]["reference_attribution"])
        self.assertTrue(result["scores"]["seed_only"]["reference_attribution"])
        self.assertNotIn("patch.get", json.dumps(result))

    def test_tiny_py_timeout_stops_before_seed_request_and_still_checks_unload(self):
        calls, checks = [], []

        def submit(packet, timeout):
            calls.append(packet)
            raise TimeoutError

        result = tiny_py.run_tiny_py(preflight=lambda: "42", recheck=lambda _: None,
            submit=submit, unloaded=lambda: checks.append("checked") is None)
        self.assertEqual(1, len(calls))
        self.assertEqual(["checked"], checks)
        self.assertEqual(("timeout", False, True, 1),
            (result["status"], result["usable"], result["unloaded"], result["submitted"]))

    def test_held_out_task_retrieves_and_attributes_the_rule_not_the_distractor(self):
        sources = tuple(SeedSourceInput(key, version, key + ".md",
            sha256(body.encode("utf-8")).hexdigest(), body) for key, version, body in SOURCES)
        collection = prepare_knowledge_seed_collection(domain=DOMAIN, sources=sources)
        plan = build_seed_reference_comparison(collection, domain=DOMAIN,
            expected_collection_sha256=collection.collection_sha256, question=QUESTION, choices=CHOICES)
        baseline = json.loads(plan.baseline.payload_json)
        seeded = json.loads(plan.seeded.request.payload_json)
        self.assertEqual([], baseline["evidence"])
        self.assertEqual(baseline, {**seeded, "evidence": []})
        self.assertEqual(plan.baseline.instruction, plan.seeded.request.instruction)
        self.assertNotEqual(plan.baseline.request_sha256, plan.seeded.request.request_sha256)
        labels = {row.source_key: row.citation_id for row in plan.seeded.citations}
        self.assertEqual({REQUIRED_SOURCE, "sable-export-order"}, set(labels))
        self.assertNotIn(REQUIRED_SOURCE, plan.seeded.request.payload_json)
        self.assertNotIn("EXP-", plan.seeded.request.payload_json)
        target = labels[REQUIRED_SOURCE]
        for request, cited, credited in (
                (plan.baseline, target, False),
                (plan.seeded.request, labels["sable-export-order"], False),
                (plan.seeded.request, target, True)):
            with self.subTest(cited=cited, credited=credited):
                response = json.dumps({"choice": ANSWER, "citations": [cited]})
                score = score_knowledge_trial_response(request, response, expected_choice=ANSWER,
                    required_references=(target,), required_experiences=())
                self.assertTrue(score.choice_correct)
                self.assertIs(score.reference_attribution, credited)
                self.assertIsNone(score.lesson_transfer)
