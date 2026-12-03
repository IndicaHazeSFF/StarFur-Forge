"""Fixture contract only; does not exercise production recall or storage."""

from datetime import datetime
import json
from pathlib import Path
import unittest


FIXTURE = Path(__file__).with_name("fixtures") / "living_memory_history_v1.json"


def timestamp(value):
    return datetime.fromisoformat(value.removesuffix("Z") + "+00:00")


def reference_evidence(events, *, effective_as_of, known_as_of):
    """Tiny test-only oracle on this fixture's single fact timeline."""
    visible = [
        event for event in events
        if timestamp(event["learned_at"]) <= known_as_of
        and timestamp(event["effective_at"]) <= effective_as_of
    ]
    replaced = {event["corrects"] for event in visible}
    candidates = [event for event in visible if event["id"] not in replaced]
    if not candidates:
        return None
    return max(candidates, key=lambda event: timestamp(event["effective_at"]))["id"]


class LivingMemoryHistoryFixtureTests(unittest.TestCase):
    def setUp(self):
        self.fixture = json.loads(FIXTURE.read_text(encoding="utf-8"))

    def test_correction_preserves_event_time_and_reviewable_original(self):
        self.assertEqual(self.fixture["fixture_id"], "living-memory-history-v1")
        original, correction, move = self.fixture["events"]
        self.assertEqual(len({event["id"] for event in (original, correction, move)}), 3)
        self.assertEqual(correction["corrects"], original["id"])
        self.assertEqual(correction["effective_at"], original["effective_at"])
        self.assertLess(timestamp(original["learned_at"]), timestamp(correction["learned_at"]))
        self.assertLess(timestamp(correction["effective_at"]), timestamp(move["effective_at"]))
        self.assertLess(timestamp(move["effective_at"]), timestamp(move["learned_at"]))
        self.assertIsNone(move["corrects"])

    def test_pinned_answers_distinguish_belief_then_from_corrected_history(self):
        questions = self.fixture["questions"]
        expected = {
            "not-yet-learned": None, "as-believed-before-correction": "E-001",
            "past-reconstructed-after-correction": "E-002",
            "move-not-yet-learned": "E-002", "current": "E-003",
        }
        self.assertEqual(len(questions), len(expected))
        self.assertEqual({case["id"]: case["expected_evidence"] for case in questions}, expected)
        for case in questions:
            with self.subTest(case=case["id"]):
                self.assertEqual(
                    reference_evidence(
                        self.fixture["events"],
                        effective_as_of=timestamp(case["effective_as_of"]),
                        known_as_of=timestamp(case["known_as_of"]),
                    ),
                    case["expected_evidence"],
                )
