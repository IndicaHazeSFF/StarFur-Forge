from dataclasses import replace
from datetime import datetime, timedelta, timezone
import unittest

from pipeline.memory_history_compat import UndatedMemoryRef
from pipeline.memory_legacy_link import LegacyReviewSource, propose_legacy_link, verify_legacy_link
from pipeline.memory_timeline import MemoryTimelineRecord
from pipeline.memory_timeline_authority import TimelineWrite
from pipeline.memory_timeline_store import TimelineDenied


class MemoryLegacyLinkTests(unittest.TestCase):
    def setUp(self):
        self.source = LegacyReviewSource(
            "project:starfur", UndatedMemoryRef(8, "fixture:earlier-action-review"), "fixture-revision", True,
        )
        self.effective = datetime(2042, 1, 1, tzinfo=timezone.utc)
        self.learned = self.effective + timedelta(days=2)
        self.write = TimelineWrite(
            "operator", "fixture-cli", self.source.namespace, "hatch-review", "op1",
            "append", "E1", self.effective, "fixture:reviewed-starfur-action-note",
        )

    def test_each_trigger_offers_only_one_exact_review(self):
        receipt = MemoryTimelineRecord("E1", self.effective, self.learned)
        for trigger in ("recalled", "reinforced"):
            with self.subTest(trigger=trigger):
                review = propose_legacy_link(self.source, trigger=trigger, write=self.write)
                self.assertEqual(review.source.evidence.memory_id, 8)
                self.assertEqual(review.trigger, trigger)
                self.assertIsNone(verify_legacy_link(
                    review, current=self.source, confirmed=review, committed_write=self.write,
                    receipt=receipt, learned_at=self.learned,
                ))

    def test_no_background_bulk_enrollment_or_inferred_dates(self):
        with self.assertRaises(ValueError):
            propose_legacy_link(self.source, trigger="background-scan", write=self.write)
        with self.assertRaisesRegex(ValueError, "legacy provenance"):
            propose_legacy_link(self.source, trigger="recalled",
                                write=replace(self.write, evidence_ref=self.source.evidence.source))
        with self.assertRaises(TimelineDenied):
            propose_legacy_link(self.source, trigger="recalled",
                                write=replace(self.write, namespace="personal"))
        with self.assertRaises(TimelineDenied):
            propose_legacy_link(replace(self.source, active=False), trigger="recalled", write=self.write)

    def test_changed_confirmation_current_row_or_receipt_invalidates_link(self):
        review = propose_legacy_link(self.source, trigger="recalled", write=self.write)
        receipt = MemoryTimelineRecord("E1", self.effective, self.learned)
        for current, confirmed, actual in (
            (replace(self.source, revision="changed"), review, receipt),
            (replace(self.source, active=False), review, receipt),
            (self.source, replace(review, write=replace(self.write, fact="other")), receipt),
            (self.source, review, replace(receipt, effective_at=self.learned)),
            (self.source, review, replace(receipt, learned_at=self.effective)),
        ):
            with self.subTest(current=current, confirmed=confirmed, actual=actual), self.assertRaises(TimelineDenied):
                verify_legacy_link(review, current=current, confirmed=confirmed,
                                   committed_write=self.write, receipt=actual, learned_at=self.learned)
        with self.assertRaises(TimelineDenied):
            verify_legacy_link(review, current=self.source, confirmed=review,
                               committed_write=replace(self.write, evidence_ref="fixture:substituted"),
                               receipt=receipt, learned_at=self.learned)
