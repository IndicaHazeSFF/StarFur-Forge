from contextlib import closing
from datetime import datetime, timedelta, timezone
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from pipeline import db
from pipeline.memory_history_compat import UndatedMemoryRef, choose_memory_evidence
from pipeline.memory_timeline_store import MemoryTimelineStore


class MemoryHistoryCompatTests(unittest.TestCase):
    def setUp(self):
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(patch.object(db, "DB_PATH", root / "compat.sqlite"))
        key = db.create_assistant_memory("StarFur", "project_context", "Old hatch review note",
                                         source="fixture:starfur-old-review")
        self.original = db.get_assistant_memory(key)
        self.legacy = UndatedMemoryRef(self.original["id"], self.original["source"])
        self.connection = self.enterContext(closing(db.connect()))
        self.effective = datetime(2042, 1, 1, tzinfo=timezone.utc)
        self.learned = self.effective + timedelta(days=2)
        self.allowed = True
        self.scope = "project:starfur", "hatch-review"
        self.store = MemoryTimelineStore(
            self.connection, authorize=lambda action, *key: self.allowed and key == self.scope,
            clock=lambda: self.learned,
        )
        self.store.initialize()

    def assert_legacy_unchanged(self):
        self.assertEqual(db.get_assistant_memory(self.legacy.memory_id), self.original)

    def test_legacy_can_support_current_recall_but_never_historical_recall(self):
        result = choose_memory_evidence(historical=False, timeline_bound=False,
                                        undated=self.legacy, dated=None)
        self.assertEqual(result.kind, "legacy_undated")
        self.assertEqual(result.evidence.memory_id, self.original["id"])
        self.assertEqual(result.evidence.source, "fixture:starfur-old-review")
        self.assertFalse(hasattr(result.evidence, "effective_at"))
        self.assertFalse(hasattr(result.evidence, "learned_at"))
        self.assertIsNone(choose_memory_evidence(historical=True, timeline_bound=False,
                                                 undated=self.legacy, dated=None))
        self.assert_legacy_unchanged()

    def test_bound_empty_denied_or_forgotten_timeline_never_falls_back(self):
        dated = self.store.append(
            *self.scope, operation="fixture-reviewed", record_id="E1",
            effective_at=self.effective, evidence_ref="fixture:starfur-reviewed-hatch",
        )
        self.assertEqual(
            choose_memory_evidence(historical=True, timeline_bound=True, undated=self.legacy,
                                   dated=self.store.select(*self.scope, effective_as_of=self.effective,
                                                           known_as_of=self.learned)).evidence,
            dated,
        )
        def no_fallback(cutoff):
            selected = self.store.select(*self.scope, effective_as_of=self.effective, known_as_of=cutoff)
            self.assertIsNone(selected)
            for historical in (True, False):
                self.assertIsNone(choose_memory_evidence(
                    historical=historical, timeline_bound=True, undated=self.legacy, dated=selected,
                ))

        no_fallback(self.effective)
        self.allowed = False
        no_fallback(self.learned)
        self.allowed = True
        self.store.forget(*self.scope)
        no_fallback(self.learned)
        self.assert_legacy_unchanged()

    def test_dated_result_cannot_imply_a_binding(self):
        dated = self.store.append(
            *self.scope, operation="fixture-reviewed", record_id="E1",
            effective_at=self.effective, evidence_ref="fixture:starfur-reviewed-hatch",
        )
        with self.assertRaisesRegex(ValueError, "explicit timeline binding"):
            choose_memory_evidence(historical=False, timeline_bound=False,
                                   undated=self.legacy, dated=dated)
