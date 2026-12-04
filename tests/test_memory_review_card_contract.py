"""Exercise the isolated pairing seam against the exact offline card fixture."""

from contextlib import closing
from dataclasses import replace
from datetime import datetime, timedelta
from html.parser import HTMLParser
import json
from pathlib import Path
import sqlite3
import unittest

from pipeline.memory_review_pairing import SyntheticMemoryReviewPairing
from pipeline.memory_timeline_authority import LocalTimelineWriteBridge, TimelineWrite
from pipeline.memory_timeline_store import MemoryTimelineStore, TimelineDenied


class FixtureParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.inside = False
        self.parts = []

    def handle_starttag(self, tag, attrs):
        if tag == "script" and dict(attrs) == {"type": "application/json", "id": "demo-fixture"}:
            self.inside = True

    def handle_data(self, data):
        if self.inside:
            self.parts.append(data)

    def handle_endtag(self, tag):
        if tag == "script":
            self.inside = False


class MemoryReviewCardContractTests(unittest.TestCase):
    def test_card_fixture_drives_exact_correction_with_historical_provenance(self):
        path = Path(__file__).resolve().parents[1] / "presentation" / "memory-review-demo.html"
        parser = FixtureParser()
        parser.feed(path.read_text(encoding="utf-8"))
        self.assertEqual(len(parser.parts), 1)
        card = json.loads(parser.parts[0])
        self.assertEqual(set(card), {
            "namespace", "fact", "operation", "predecessor", "record", "effective_at",
            "evidence_ref", "before", "after",
        })
        self.assertNotEqual(card["before"], card["after"])
        scope = card["namespace"], card["fact"]
        effective = datetime.fromisoformat(card["effective_at"])
        learned = effective + timedelta(days=1)
        clock = [effective]
        with closing(sqlite3.connect(":memory:")) as db:
            store = MemoryTimelineStore(db, authorize=lambda action, *key: key == scope,
                                        clock=lambda: clock[0])
            store.initialize()
            old = store.append(*scope, operation="fixture-seed", record_id=card["predecessor"],
                               effective_at=effective, evidence_ref="fixture:old-assumption")
            clock[0] = learned
            bridge = LocalTimelineWriteBridge(
                store, principal="fixture-operator", session="fixture-cli", namespace=scope[0],
                fact=scope[1], clock=lambda: 0,
            )
            request = TimelineWrite(
                "fixture-operator", "fixture-cli", *scope, card["operation"], "correct",
                card["record"], effective, card["evidence_ref"], card["predecessor"],
            )
            pairing = SyntheticMemoryReviewPairing(bridge, request, clock=lambda: 0)
            client = {"client_instance": "synthetic-card"}
            capability = pairing.pair(pairing.issue(), **client)
            preview = pairing.preview(capability, **client)
            self.assertEqual(store.select(*scope, effective_as_of=effective, known_as_of=learned), old)
            with self.assertRaises(TimelineDenied):
                pairing.apply(capability, preview.ticket,
                              replace(preview.request, evidence_ref="fixture:changed"), **client)
            updated = pairing.apply(capability, preview.ticket, preview.request, **client)
            self.assertEqual(updated.record_id, card["record"])
            self.assertEqual(updated.corrects, card["predecessor"])
            self.assertEqual(store.select(*scope, effective_as_of=effective, known_as_of=effective), old)
            self.assertEqual(store.select(*scope, effective_as_of=effective, known_as_of=learned), updated)
            evidence = db.execute(
                "SELECT evidence_ref FROM memory_timeline_evidence_v1 WHERE id=?",
                (updated.record_id,),
            ).fetchone()[0]
            self.assertEqual(evidence, card["evidence_ref"])
