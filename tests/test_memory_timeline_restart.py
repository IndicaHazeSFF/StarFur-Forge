"""Disposable SQLite lifecycle fixture, not a production persistence adapter."""

from contextlib import closing
from dataclasses import replace
import json
from pathlib import Path
import sqlite3
import tempfile
import unittest

from pipeline.memory_timeline import MemoryTimelineRecord, select_memory_at
from pipeline.memory_timeline_store import MemoryTimelineStore
from tests.test_living_memory_history_fixture import FIXTURE, timestamp


class MemoryTimelineRestartTests(unittest.TestCase):
    def setUp(self):
        self.fixture = json.loads(FIXTURE.read_text(encoding="utf-8"))
        self.path = Path(self.enterContext(tempfile.TemporaryDirectory())) / "history.sqlite"
        with closing(sqlite3.connect(self.path)) as writer, writer:
            writer.executescript("""
                PRAGMA foreign_keys = ON;
                CREATE TABLE timelines (
                    owner TEXT NOT NULL, fact TEXT NOT NULL, visible INTEGER NOT NULL,
                    forgotten INTEGER NOT NULL DEFAULT 0, PRIMARY KEY (owner, fact)
                );
                CREATE TABLE evidence (
                    owner TEXT NOT NULL, fact TEXT NOT NULL, id TEXT NOT NULL,
                    effective_at TEXT NOT NULL, learned_at TEXT NOT NULL, corrects TEXT,
                    PRIMARY KEY (owner, fact, id),
                    FOREIGN KEY (owner, fact) REFERENCES timelines (owner, fact),
                    FOREIGN KEY (owner, fact, corrects) REFERENCES evidence (owner, fact, id)
                );
            """)
            writer.executemany(
                "INSERT INTO timelines (owner, fact, visible) VALUES (?, ?, ?)",
                [("murr", "token", 1), ("other", "token", 1)],
            )
            writer.executemany(
                "INSERT INTO evidence VALUES (?, ?, ?, ?, ?, ?)",
                [
                    ("murr", "token", item["id"], item["effective_at"], item["learned_at"], item["corrects"])
                    for item in self.fixture["events"]
                ] + [("other", "token", "E-001", "2042-01-01T09:00:00Z", "2042-01-01T09:00:00Z", None)],
            )

    def reopen_and_select(self, case, *, actor="murr", owner="murr"):
        # Test-owned authorization policy: a current owner and whole-timeline
        # visibility gate. An historical cutoff never rewinds this gate.
        with closing(sqlite3.connect(self.path.as_uri() + "?mode=ro", uri=True)) as reader:
            rows = reader.execute("""
                SELECT e.id, e.effective_at, e.learned_at, e.corrects
                FROM evidence e JOIN timelines t USING (owner, fact)
                WHERE e.owner = ? AND e.owner = ? AND e.fact = ?
                  AND t.visible = 1 AND t.forgotten = 0
                ORDER BY e.id DESC
            """, (actor, owner, "token")).fetchall()
        return select_memory_at(
            (MemoryTimelineRecord(key, timestamp(effective), timestamp(learned), corrects)
             for key, effective, learned, corrects in rows),
            effective_as_of=timestamp(case["effective_as_of"]),
            known_as_of=timestamp(case["known_as_of"]),
        )

    def update_policy(self, *, visible, forgotten):
        with closing(sqlite3.connect(self.path)) as writer, writer:
            writer.execute("UPDATE timelines SET visible = ?, forgotten = ? WHERE owner = ? AND fact = ?",
                           (visible, forgotten, "murr", "token"))

    def test_reopened_timeline_preserves_pinned_answers_and_correction_lineage(self):
        for case in self.fixture["questions"]:
            with self.subTest(case=case["id"]):
                record = self.reopen_and_select(case)
                self.assertEqual(record.record_id if record else None, case["expected_evidence"])
                if case["id"] == "past-reconstructed-after-correction":
                    self.assertEqual(record.corrects, "E-001")

    def test_other_owner_cannot_query_murr_and_same_ids_do_not_collide(self):
        current = self.fixture["questions"][-1]
        self.assertIsNone(self.reopen_and_select(current, actor="other"))
        self.assertEqual(self.reopen_and_select(current, actor="other", owner="other").record_id, "E-001")
        self.assertEqual(self.reopen_and_select(current).record_id, "E-003")

    def test_current_policy_applies_to_every_cutoff_after_reopen(self):
        historical = self.fixture["questions"][1]
        self.assertEqual(self.reopen_and_select(historical).record_id, "E-001")
        self.update_policy(visible=0, forgotten=0)
        for case in self.fixture["questions"]:
            self.assertIsNone(self.reopen_and_select(case))
        self.update_policy(visible=1, forgotten=0)
        self.assertEqual(self.reopen_and_select(historical).record_id, "E-001")
        self.update_policy(visible=1, forgotten=1)
        for case in self.fixture["questions"]:
            self.assertIsNone(self.reopen_and_select(case))


class GuiBackupReappraisalFixtureTests(unittest.TestCase):
    """Synthetic reading/provenance proof; no chat or installed storage."""

    MONDAY = timestamp("2042-01-06T10:00:00Z")
    FRIDAY = timestamp("2042-01-10T10:00:00Z")
    SCOPE = ("persona:murr", "gui-backup-reading")

    def setUp(self):
        self.path = Path(self.enterContext(tempfile.TemporaryDirectory())) / "gui-backup.sqlite"
        clock = self.MONDAY
        with closing(sqlite3.connect(self.path, isolation_level=None)) as writer:
            store = MemoryTimelineStore(writer, authorize=lambda *_: True, clock=lambda: clock)
            store.initialize()
            writer.executescript("""
                PRAGMA foreign_keys = ON;
                CREATE TABLE fixture_events (
                    id TEXT PRIMARY KEY, owner TEXT NOT NULL, observed TEXT NOT NULL,
                    activity TEXT NOT NULL, visible INTEGER NOT NULL
                );
                CREATE TABLE fixture_readings (
                    id TEXT PRIMARY KEY, subject TEXT NOT NULL REFERENCES fixture_events(id),
                    trigger TEXT REFERENCES fixture_events(id), reading TEXT NOT NULL
                );
            """)
            writer.executemany("INSERT INTO fixture_events VALUES (?, ?, ?, ?, 1)", [
                ("backup-request", "persona:murr", self.MONDAY.isoformat(),
                 "Roger asked for a backup before editing the GUI."),
                ("backup-saved-work", "persona:murr", self.FRIDAY.isoformat(),
                 "The backup recovered the work after an edit failed."),
            ])
            writer.executemany("INSERT INTO fixture_readings VALUES (?, ?, ?, ?)", [
                ("felt-doubted", "backup-request", None, "I felt doubted."),
                ("appreciates-backup", "backup-request", "backup-saved-work",
                 "I appreciate having a way back."),
            ])
            for record_id, learned in (("felt-doubted", self.MONDAY),
                                       ("appreciates-backup", self.FRIDAY)):
                clock = learned
                store.append(
                    *self.SCOPE, operation="review-" + record_id, record_id=record_id,
                    effective_at=learned, evidence_ref="fixture:" + record_id,
                )

    def reopen_read(self, cutoff, *, viewer="persona:murr"):
        row = self.read_evidence(cutoff, cutoff, viewer=viewer)
        return row[:3] if row else None

    def read_evidence(self, effective, known, *, viewer):
        with closing(sqlite3.connect(self.path.as_uri() + "?mode=ro", uri=True,
                                     isolation_level=None)) as db:
            store = MemoryTimelineStore(
                db, authorize=lambda mode, owner, _: mode == "read" and owner == viewer,
                clock=lambda: self.FRIDAY,
            )
            # Select and resolve links in one snapshot. An unavailable source
            # suppresses this view, not just the source text or the link.
            with store._transaction(write=False):
                selected = store._select_in_transaction(
                    self.SCOPE, effective_as_of=effective, known_as_of=known,
                )
                if selected is None:
                    return None
                return db.execute("""
                    SELECT r.reading, original.activity, reason.activity,
                           r.id, original.id, reason.id
                    FROM fixture_readings r
                    JOIN fixture_events original ON original.id = r.subject
                    LEFT JOIN fixture_events reason ON reason.id = r.trigger
                    WHERE r.id = ? AND original.owner = ? AND original.visible = 1
                      AND original.observed <= ?
                      AND (r.trigger IS NULL OR
                           (reason.owner = ? AND reason.visible = 1 AND reason.observed <= ?))
                """, (selected.record_id, viewer, min(effective, known).isoformat(),
                      viewer, min(effective, known).isoformat())).fetchone()

    def test_ordinary_chat_fixture_withholds_evidence_bearing_exchange_from_replay(self):
        from pipeline.application import AssistantApplication
        from pipeline.assistant import AssistantConfig, AssistantSession

        then = "How did you take it on Monday?"
        now = "How do you see it now?"
        later = "Can you clarify?"
        neutral = "What is two plus two?"
        root = self.path.parent
        config = AssistantConfig("fixture", root / "persona.md", root / "policy.md",
                                 "personal", 8, 2, "off", "off",
                                 adventure_root=root / "adventures")
        read_evidence = self.read_evidence
        cutoffs = {then: self.MONDAY, now: self.FRIDAY, later: self.FRIDAY}
        requests = []
        reply_echo = "I appreciate having a way back (appreciates-backup)."

        def fake_chat(**kwargs):
            messages = kwargs["messages"]
            requests.append(messages)
            reply = reply_echo if "appreciates-backup" in messages[0]["content"] else "Fixture reply."
            return {"message": {"content": reply}}

        def unexpected_write(*args, **kwargs):
            self.fail("The read-only fixture attempted a memory or proposal write.")

        class FixtureSession(AssistantSession):
            # Prototype only: viewer is pinned in the fixture, not from chat.
            def _context_plan(self, user_text, **kwargs):
                plan = super()._context_plan(user_text, **kwargs)
                cutoff = cutoffs.get(user_text)
                evidence = read_evidence(cutoff, cutoff, viewer=self.fixture_viewer) if cutoff else None
                if not evidence:
                    return plan
                reading, event, trigger, reading_id, event_id, trigger_id = evidence
                section = (f"Observed event [{event_id}]: {event}\n"
                           f"Murr's interpretation [{reading_id}] as of {cutoff.date()}: {reading}")
                if trigger:
                    section += f"\nLater observed event [{trigger_id}]: {trigger}"
                if len(section) > 1024:
                    raise ValueError("Synthetic evidence exceeds its character budget.")
                self._fixture_evidence_sent = True
                system, *rest = plan.messages
                return replace(plan, messages=(
                    {**system, "content": system["content"] + "\n\nSYNTHETIC TIMELINE DATA\n" + section},
                    *rest,
                ))

            def respond(self, user_text, **kwargs):
                replay_before_turn = self.messages[:]
                self._fixture_evidence_sent = False
                try:
                    return super().respond(user_text, **kwargs)
                finally:
                    if self._fixture_evidence_sent:
                        self.messages = replay_before_turn

        def open_app(viewer="persona:murr"):
            session = FixtureSession(config, "Synthetic persona", policy="Synthetic test policy.",
                                     chat=fake_chat, memory_loader=lambda **_: [],
                                     memory_creator=unexpected_write, memory_updater=unexpected_write,
                                     proposal_creator=unexpected_write)
            session.fixture_viewer = viewer
            return AssistantApplication(session, proposal_creator=unexpected_write), session

        before = self.path.read_bytes()
        historical, _ = open_app()
        historical.respond_completion(then, trusted_local_control=True)
        monday = requests[-1][0]["content"]
        self.assertIn("Observed event [backup-request]", monday)
        self.assertIn("interpretation [felt-doubted]", monday)
        self.assertNotIn("appreciates-backup", monday)
        self.assertNotIn("backup-saved-work", monday)

        current, session = open_app()
        state_before = (session.persona_state, session.persona_development_state)
        current.respond_completion(neutral, trusted_local_control=True)
        for _ in range(2):
            self.assertEqual(current.respond_completion(now, trusted_local_control=True).content, reply_echo)
            friday = requests[-1][0]["content"]
            self.assertIn("Observed event [backup-request]", friday)
            self.assertIn("interpretation [appreciates-backup]", friday)
            self.assertIn("Later observed event [backup-saved-work]", friday)
            self.assertNotIn("felt-doubted", friday)
            self.assertIn({"role": "user", "content": neutral}, requests[-1])
            self.assertNotIn({"role": "assistant", "content": reply_echo}, requests[-1])
            self.assertEqual(sum(message["content"] == now for message in requests[-1]), 1)
        self.assertEqual(self.path.read_bytes(), before)

        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("UPDATE fixture_events SET visible=0 WHERE id='backup-saved-work'")
        after_revocation = self.path.read_bytes()
        different_persona, _ = open_app("persona:other")
        for app, question in ((current, later), (different_persona, then)):
            app.respond_completion(question, trusted_local_control=True)
            outbound = "\n".join(message["content"] for message in requests[-1])
            for forbidden in ("backup-request", "felt-doubted", "appreciates-backup",
                              "backup-saved-work", "way back",
                              "Roger asked for a backup before editing the GUI.", now):
                self.assertNotIn(forbidden, outbound)
        self.assertEqual(self.path.read_bytes(), after_revocation)
        self.assertEqual((session.persona_state, session.persona_development_state), state_before)

    def test_reopen_keeps_same_event_and_different_readings_without_writing(self):
        original = "Roger asked for a backup before editing the GUI."
        before = self.path.read_bytes()
        self.assertEqual(self.reopen_read(self.MONDAY), ("I felt doubted.", original, None))
        self.assertEqual(
            self.read_evidence(self.FRIDAY, self.MONDAY, viewer="persona:murr")[:3],
            ("I felt doubted.", original, None),
        )
        current = ("I appreciate having a way back.", original,
                   "The backup recovered the work after an edit failed.")
        self.assertEqual(self.reopen_read(self.FRIDAY), current)
        self.assertEqual(self.reopen_read(self.FRIDAY), current)
        self.assertEqual(self.path.read_bytes(), before)

    def test_other_persona_and_revoked_evidence_do_not_leak(self):
        self.assertIsNone(self.reopen_read(self.FRIDAY, viewer="persona:other"))
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("UPDATE fixture_events SET visible=0 WHERE id='backup-saved-work'")
        self.assertIsNone(self.reopen_read(self.FRIDAY))
        self.assertEqual(self.reopen_read(self.MONDAY)[0], "I felt doubted.")
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("UPDATE fixture_events SET visible=0 WHERE id='backup-request'")
        self.assertIsNone(self.reopen_read(self.MONDAY))
