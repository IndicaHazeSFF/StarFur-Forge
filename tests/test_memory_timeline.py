from dataclasses import FrozenInstanceError, replace
from datetime import datetime, timedelta, timezone
import itertools
import json
import unittest

from pipeline.memory_timeline import MAX_TIMELINE_RECORDS, MemoryTimelineRecord, select_memory_at
from tests.test_living_memory_history_fixture import FIXTURE, timestamp


class MemoryTimelineTests(unittest.TestCase):
    def setUp(self):
        self.fixture = json.loads(FIXTURE.read_text(encoding="utf-8"))
        self.records = tuple(
            MemoryTimelineRecord(item["id"], timestamp(item["effective_at"]),
                                 timestamp(item["learned_at"]), item["corrects"])
            for item in self.fixture["events"]
        )

    def test_pinned_cases_are_independent_of_input_order(self):
        for case in self.fixture["questions"]:
            for records in itertools.permutations(self.records):
                with self.subTest(case=case["id"]):
                    result = select_memory_at(
                        records, effective_as_of=timestamp(case["effective_as_of"]),
                        known_as_of=timestamp(case["known_as_of"]),
                    )
                    self.assertEqual(result.record_id if result else None, case["expected_evidence"])

    def test_inclusive_boundaries_and_correction_chain(self):
        root, correction, _ = self.records
        repair = replace(correction, record_id="E-004", corrects=correction.record_id,
                         learned_at=correction.learned_at + timedelta(days=1))
        records = (correction, root, repair)
        for expected in (root, correction, repair):
            self.assertEqual(
                select_memory_at(records, effective_as_of=root.effective_at,
                                 known_as_of=expected.learned_at.astimezone(
                                     timezone(timedelta(hours=-5)))),
                expected,
            )
        with self.assertRaises(FrozenInstanceError):
            root.corrects = repair.record_id

    def test_ambiguous_and_malformed_history_is_rejected(self):
        root, correction, move = self.records
        invalid = (
            (root, root),
            (correction,),
            (root, correction, replace(correction, record_id="E-004")),
            (root, replace(correction, learned_at=root.learned_at)),
            (root, replace(correction, effective_at=move.effective_at)),
            (root, replace(move, effective_at=root.effective_at)),
            (replace(correction, corrects=correction.record_id),),
        )
        for records in invalid:
            with self.subTest(records=records), self.assertRaises(ValueError):
                select_memory_at(records, effective_as_of=root.effective_at,
                                 known_as_of=root.learned_at)

    def test_naive_timestamps_and_oversized_histories_are_rejected(self):
        root = self.records[0]
        with self.assertRaisesRegex(ValueError, "timezone-aware"):
            replace(root, learned_at=datetime(2042, 1, 2))
        with self.assertRaisesRegex(ValueError, "timezone-aware"):
            select_memory_at(self.records, effective_as_of=datetime(2042, 1, 2),
                             known_as_of=root.learned_at)
        with self.assertRaisesRegex(ValueError, "record limit"):
            select_memory_at(itertools.repeat(root, MAX_TIMELINE_RECORDS + 1),
                             effective_as_of=root.effective_at, known_as_of=root.learned_at)
