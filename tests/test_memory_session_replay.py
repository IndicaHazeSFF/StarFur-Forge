"""M04: revoke memory-derived replay at ordinary-session boundaries."""
from copy import deepcopy
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from pipeline import db
from pipeline.api import StarFurAPI
from pipeline.application import AssistantApplication
from pipeline.command_input import PRIVATE_MEMORY_DENIAL
from pipeline.assistant import AssistantConfig, AssistantSession
from pipeline.persona_registry import PersonaRegistry, load_persona_package


class MemorySessionReplayTests(unittest.TestCase):
    MARKER = "cobaltmarigold"
    NEUTRAL = "A triangle has three sides."
    FOLLOW_UP = "Please clarify."

    def setUp(self):
        root = Path(self.enterContext(tempfile.TemporaryDirectory(prefix="sf-m01-")))
        self.enterContext(patch.object(db, "DB_PATH", root / "fixture.sqlite"))
        self.config = AssistantConfig(
            "fixture", root / "persona.md", root / "policy.md",
            "personal", 8, 2, "off", "off", adventure_root=root / "adventures",
        )
        self.requests = []
        self.replies = []
        self.reader = self.session(self.fake_chat)
        self.controller = self.session(self.reject_unexpected_call)
        self.replies.append(self.NEUTRAL)
        self.assertEqual(self.reader.respond("Name a property of triangles."), self.NEUTRAL)

    def session(self, chat):
        return AssistantSession(
            self.config, "Murr", chat=chat, policy="Synthetic fixture only", debug_level="trace",
            memory_creator=self.reject_unexpected_call,
            proposal_creator=self.reject_unexpected_call,
        )

    def reject_unexpected_call(self, *args, **kwargs):
        self.fail("Unexpected generation or write")

    def fake_chat(self, **kwargs):
        self.requests.append(deepcopy(kwargs["messages"]))
        return {"message": {"content": self.replies.pop(0)}}

    def rendered(self, messages):
        return "\n".join(message["content"] for message in messages)

    def assert_neutral_history(self, messages):
        self.assertTrue(any(m["role"] == "assistant" and m["content"] == self.NEUTRAL
                            for m in messages))

    def seed_echo(self):
        key = db.create_assistant_memory(
            "StarFur", "project_context", "The fixture phrase is " + self.MARKER,
        )
        self.replies.append(self.MARKER)
        self.assertEqual(self.reader.respond("Which fixture phrase was recorded?"), self.MARKER)
        self.assertIn(self.MARKER, self.rendered(self.requests[-1]))
        matches = db.retrieve_assistant_memories(self.MARKER)
        self.assertIn(key, [match["memory"]["id"] for match in matches])
        return key

    def test_legacy_operator_access_is_not_a_chat_or_api_capability(self):
        key = db.create_assistant_memory("StarFur", "project_context", self.MARKER)
        app = AssistantApplication(self.controller, session_factory=lambda: self.session(self.reject_unexpected_call))
        api = StarFurAPI(app, api_key="fixture")
        self.assertIn(self.MARKER, app.respond("memory list", trusted_local_control=True))
        self.assertNotIn(self.MARKER, self.controller.trace.render())
        with patch.object(api, "document_review_command", side_effect=self.reject_unexpected_call), \
                patch.object(api, "_chat_document_context", side_effect=self.reject_unexpected_call), \
                patch.object(self.controller, "_revalidate_replay", side_effect=self.reject_unexpected_call):
            for command in (
                "memory list", "memory search cobalt", f"memory inspect {key}", "MEMORY\tLIST",
                f"memory scope {key} roleplay", "remember this: test", "forget: " + self.MARKER,
                "proposal list", "proposal inspect 1", "proposal scope 1 roleplay",
                "proposal approve 1", "proposal reject 1", "proposal approve all", "approve all",
                "What do you remember ABOUT StarFur?", "Why do you remember this?",
                "Where did that memory come from?", "What made you think that?", r"\memory list",
            ):
                with self.subTest(command=command):
                    for session in (self.controller, self.reader):
                        self.assertEqual(session.respond(command), PRIVATE_MEMORY_DENIAL)
                        self.assertEqual(session.command(command), PRIVATE_MEMORY_DENIAL)
                    for label in (None, "a", "b", "a"):
                        result = api.complete({
                            "messages": [{"role": "user", "content": command}],
                            "trusted_local_control": True, "conversation_id": label,
                            "starfur_document_review": {"action": "list"},
                            "starfur_document_context": {"review_id": "stale"},
                        })
                        self.assertEqual(result["content"], PRIVATE_MEMORY_DENIAL)
        for kwargs in ({"conversation_id": "a"}, {"external_document_context": {}}):
            self.assertEqual(app.respond("memory list", trusted_local_control=True, **kwargs), PRIVATE_MEMORY_DENIAL)
        self.assertEqual(app.respond("Why do you remember this?", trusted_local_control=True), PRIVATE_MEMORY_DENIAL)
        self.assertEqual(db.get_assistant_memory(key)["status"], "active")
        self.assertEqual(len(self.requests), 1)  # setUp only
        self.assertEqual(self.controller.messages, [])

    def test_forget_withholds_prior_echo_but_keeps_independent_history(self):
        key = self.seed_echo()
        prior_count = len(self.requests)
        receipt = self.controller.local_memory_control("forget: " + self.MARKER)
        self.assertTrue(receipt.startswith("Forgotten memory "))
        self.assertEqual(len(self.requests), prior_count)
        self.assertEqual(db.get_assistant_memory(key)["status"], "forgotten")
        self.assertEqual(db.retrieve_assistant_memories(self.MARKER), [])
        self.assertEqual(self.reader.context_stats(), "No turn diagnostics are available yet.")
        self.assertEqual(self.reader.last_memory_ids, [])
        self.assertNotIn(self.MARKER, self.reader.trace.render())
        self.assertEqual(self.reader.explain_memory(), {"status": "no_match", "memories": []})

        self.replies.extend(["Same-session fixture reply.", "Fresh-session fixture reply."])
        self.assertEqual(self.reader.respond(self.FOLLOW_UP), "Same-session fixture reply.")
        fresh = self.session(self.fake_chat)
        self.assertEqual(fresh.respond(self.FOLLOW_UP), "Fresh-session fixture reply.")
        self.assertEqual(len(self.requests), prior_count + 2)
        same, new = self.requests[-2:]
        self.assert_neutral_history(same)
        self.assertNotIn(self.MARKER, self.rendered(new))
        self.assertNotIn(self.NEUTRAL, self.rendered(new))
        self.assertNotIn(self.MARKER, self.rendered(same))

    def test_content_change_drops_transitive_echo_after_original_turn_ages_out(self):
        key = self.seed_echo()
        self.replies.extend([self.MARKER] * 4)
        for _ in range(4):
            self.reader.respond(self.FOLLOW_UP)
        self.assertNotIn("Which fixture phrase was recorded?", self.rendered(self.reader.messages))
        db.update_assistant_memory(key, summary="Corrected project reference.")
        self.replies.append("Fixture reply.")
        self.reader.respond(self.FOLLOW_UP)
        self.assertNotIn(self.MARKER, self.rendered(self.requests[-1]))

    def test_unknown_lineage_clears_only_that_sessions_in_memory_context(self):
        key = self.seed_echo()
        self.reader.messages.append({"role": "assistant", "content": "Untracked fixture."})
        self.assertEqual(self.reader.context_stats(), "No turn diagnostics are available yet.")
        self.assertEqual(self.reader.messages, [])
        self.assertEqual(db.get_assistant_memory(key)["status"], "active")

    def test_scope_change_or_persona_selection_invalidates_bound_history(self):
        key = self.seed_echo()
        db.update_assistant_memory(key, visibility_scope="relationship")
        self.reader.context_stats()
        self.assert_neutral_history(self.reader.messages)
        self.assertNotIn(self.MARKER, self.rendered(self.reader.messages))
        self.replies.append(self.MARKER)
        self.reader.respond("Which fixture phrase was recorded?")
        self.reader.resident_selection_id = "replacement"
        self.reader.context_stats()
        self.assertNotIn(self.MARKER, self.rendered(self.reader.messages))

    def test_scope_switch_drops_prior_trace_replay_and_previews_in_only_that_chat(self):
        root = Path(self.enterContext(tempfile.TemporaryDirectory(prefix="sf-m17-")))
        packages = []
        for name in ("murr", "nova"):
            path = root / (name + ".md")
            path.write_text(f"# {name.title()} Persona\n\nFixture.", encoding="utf-8")
            packages.append(load_persona_package(path))
        session = AssistantSession(
            self.config, packages[0], persona_registry=PersonaRegistry(tuple(packages)),
            chat=self.fake_chat, policy="Synthetic fixture only", debug_level="trace",
            memory_creator=self.reject_unexpected_call, proposal_creator=self.reject_unexpected_call,
        )
        self.assertIn("Created adventure workspace", session.respond("adventure create Boundary"))
        other_trace = self.reader.trace.render()
        other_history = deepcopy(self.reader.messages)
        for command, expected in (
            ("persona use nova", "Active persona set to: nova"),
            ("persona use murr", "Active persona set to: murr"),
            ("roleplay begin", "Roleplay mode started"),
            ("roleplay end", "Roleplay mode ended"),
            ("adventure load Boundary", "Adventure workspace loaded"),
            ("adventure unload", "Adventure workspace unloaded"),
        ):
            with self.subTest(command=command):
                self.replies.append("Reply " + self.MARKER)
                session.respond("An ordinary phrase: " + self.MARKER)
                self.assertIn(self.MARKER, session.trace.render())
                self.assertIn(self.MARKER, repr(session._replay_marks))
                session.proposals.append({"summary": self.MARKER})
                calls = len(self.requests)
                self.assertIn(expected, session.respond(command))
                self.assertEqual(len(self.requests), calls)
                emitted = []
                session.trace.emit(emitted.append)
                self.assertNotIn(self.MARKER, repr((emitted, session.trace.events)))
                self.assertEqual(session.context_stats(), "No turn diagnostics are available yet.")
                self.assertEqual(session.messages, [])
                self.assertEqual(session._replay_marks, [])
                self.assertEqual(session.proposals, [])
                self.assertEqual(session.last_memory_ids, [])
                self.assertFalse(session._replay_selection_invalidated)
                self.replies.append("Next reply.")
                session.respond(self.FOLLOW_UP)
                self.assertNotIn(self.MARKER, self.rendered(self.requests[-1]))
                self.assertEqual(self.reader.messages, other_history)
                self.assertEqual(self.reader.trace.render(), other_trace)

    def test_failed_transition_does_not_erase_current_conversation(self):
        before = deepcopy(self.reader.messages)
        self.assertIn("not active", self.reader.respond("roleplay end"))
        self.assertEqual(self.reader.messages, before)
        self.replies.append("Same audience.")
        self.reader.respond(self.FOLLOW_UP)
        self.assert_neutral_history(self.requests[-1])
