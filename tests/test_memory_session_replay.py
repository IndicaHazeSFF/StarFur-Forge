"""M04/M17: revalidate local replay and isolate unauthenticated shared turns."""
from copy import deepcopy
from dataclasses import replace
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from pipeline import db
from pipeline.api import StarFurAPI, create_api_session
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

    def test_local_proposal_is_not_persona_context_before_approval_or_after_forget(self):
        root = self.config.persona_path.parent
        packages = []
        for name in ("murr", "nova"):
            path = root / (name + ".md")
            path.write_text(f"# {name.title()} Persona\n\nFixture.", encoding="utf-8")
            packages.append(load_persona_package(path))

        def terminal(index, *, chat=None):
            return AssistantApplication(AssistantSession(
                replace(self.config, memory_policy="conservative"), packages[index],
                persona_registry=PersonaRegistry(tuple(packages)), chat=chat or self.fake_chat,
                policy="Fixture", debug_level="trace",
                proposal_creator=db.upsert_assistant_memory_proposal,
            ))

        def local(app, prompt):
            return app.respond(prompt, trusted_local_control=True)

        question = "What is the StarFur fixture phrase?"
        observation = "My StarFur fixture phrase is " + self.MARKER
        neighbor = "copperviolet"
        original_reply = "privateoriginalreply"
        app = terminal(0)
        self.replies.extend([original_reply, json.dumps({
            "store": True, "subject": "User", "memory_type": "preference",
            "summary": observation, "details": "Fixture", "importance": 0.8,
            "confidence": 0.9, "retention": "long_term",
        })])
        self.assertEqual(local(app, observation), original_reply)
        self.assertIn(observation, self.rendered(self.requests[-1]))
        self.assertNotIn(original_reply, self.rendered(self.requests[-1]))
        pending, = db.list_assistant_memory_proposals()
        self.assertEqual(pending["summary"], observation)
        self.assertEqual(db.list_assistant_memories(), [])

        def check_absent(target):
            before = len(self.requests)
            self.replies.append("No evidence.")
            self.assertEqual(local(target, question), "No evidence.")
            self.assertEqual(len(self.requests), before + 1)
            session = target.session
            self.assertEqual(session.last_memory_ids, [])
            self.assertEqual(session.proposals, [])
            surfaces = (self.requests[-1], session.messages, session._replay_marks,
                        session.context_stats(), session.trace.events, session.trace.render())
            for marker in (self.MARKER, neighbor, original_reply):
                self.assertNotIn(marker, repr(surfaces))

        local(app, "persona use nova")
        self.assertEqual(app.session.persona_state.persona_id, "nova")
        count = len(self.requests)
        self.assertIn(self.MARKER, local(app, "proposal list"))  # operator only
        self.assertEqual(len(self.requests), count)
        check_absent(app)
        check_absent(terminal(0))
        check_absent(terminal(1))

        key = db.approve_assistant_memory_proposal(pending["id"])["id"]
        other = db.create_assistant_memory("Other", "project_context", neighbor)
        db.create_assistant_memory_association(key, other, "related", strength=1.0)
        self.assertIn(self.MARKER, local(app, f"memory inspect {key}"))
        # Exercise the active row without requiring an unauthorized disclosure
        # for this regression to pass. An echo is possible only if supplied.
        def echo(**kwargs):
            if self.replies:
                return self.fake_chat(**kwargs)
            messages = kwargs["messages"]
            self.requests.append(deepcopy(messages))
            reply = self.MARKER if self.MARKER in self.rendered(messages) else "No evidence."
            return {"message": {"content": reply}}

        reader = terminal(1, chat=echo)
        local(reader, question)
        self.assertIn("Forgotten", local(app, f"forget: {key}"))
        self.assertEqual(db.get_assistant_memory(other)["status"], "active")
        check_absent(reader)
        local(app, "persona use murr")
        check_absent(app)
        check_absent(terminal(0))
        check_absent(terminal(1))

    def test_shared_requests_never_select_legacy_rows_or_replay_by_label(self):
        key = db.create_assistant_memory(
            "StarFur", "project_context", "StarFur fixture phrase is " + self.MARKER,
        )
        neighbor = db.create_assistant_memory("Other", "project_context", "copperviolet")
        db.create_assistant_memory_association(key, neighbor, "related", strength=1.0)
        question = "What is the StarFur fixture phrase?"
        self.replies.append("Local echo " + self.MARKER)
        local = AssistantApplication(self.reader)
        local.respond(question, trusted_local_control=True)
        local_request = self.rendered(self.requests[-1])
        self.assertIn(self.MARKER, local_request)
        self.assertIn("copperviolet", local_request)
        history = deepcopy(self.reader.messages)
        diagnostics = self.reader.context_stats()
        trace = self.reader.trace.render()
        root = self.config.persona_path.parent
        packages = []
        for name in ("murr", "nova"):
            path = root / (name + ".md")
            path.write_text(f"# {name.title()} Persona\n\nFixture.", encoding="utf-8")
            packages.append(load_persona_package(path))

        def fresh():
            return AssistantSession(
                replace(self.config, memory_policy="review"), packages[0],
                persona_registry=PersonaRegistry(tuple(packages)), chat=self.fake_chat,
                policy="Fixture", debug_level="trace", proposal_creator=self.reject_unexpected_call,
            )

        with patch.object(AssistantSession, "_retrieve_shared_memories", side_effect=self.reject_unexpected_call), \
                patch.object(AssistantSession, "_revalidate_replay", side_effect=self.reject_unexpected_call), \
                patch("pipeline.assistant.select_persona_attention", side_effect=self.reject_unexpected_call), \
                patch.object(AssistantSession, "_proposal") as proposal:
            for default in (self.reader, fresh()):  # existing private slot, then a restart
                app = AssistantApplication(default, session_factory=fresh)
                api = StarFurAPI(app, api_key="fixture")
                for label in (None, "chat-a", "chat-b", "chat-a"):
                    for persona in (None, "nova", "murr") if label else (None,):
                        with self.subTest(label=label, persona=persona):
                            if persona:
                                self.assertIn(persona, app.respond("persona use " + persona, conversation_id=label))
                            for prompt in (question, "My StarFur preference is lavender.", self.FOLLOW_UP):
                                self.replies.append("unretained reply")
                                result = api.complete({
                                    "messages": [{"role": "user", "content": prompt}],
                                    "trusted_local_control": True, "conversation_id": label,
                                })
                                self.assertEqual(result["content"], "unretained reply")
                                messages = self.requests[-1]
                                self.assertEqual([m["role"] for m in messages], ["system", "user"])
                                self.assertEqual(messages[-1]["content"], prompt)
                                for forbidden in (self.MARKER, "copperviolet", self.NEUTRAL, "unretained reply"):
                                    self.assertNotIn(forbidden, self.rendered(messages))
                            self.assertIn("No turn diagnostics", app.respond("context stats", conversation_id=label))
                            session = app._session_for(label)
                            self.assertNotIn("lavender", session.trace.render())
                            if session is not self.reader:
                                self.assertEqual((session.messages, session.proposals, session.last_memory_ids), ([], [], []))
                                self.assertIsNone(session.last_turn_diagnostics)
            proposal.assert_not_called()
        self.assertEqual(self.reader.messages, history)
        self.assertEqual(self.reader.trace.render(), trace)
        self.assertEqual(self.reader.context_stats(), diagnostics)
        self.assertEqual(db.list_assistant_memory_proposals(), [])

    def test_shared_stream_never_inherits_operator_writer_or_keeps_failed_reply(self):
        terminal, received = [], []

        def chat(**kwargs):
            self.requests.append(deepcopy(kwargs["messages"]))
            if not kwargs.get("stream"):
                return {"message": {"content": "single"}}
            def chunks():
                yield {"message": {"content": self.MARKER}}
                raise KeyboardInterrupt()
            return chunks()

        from pipeline.assistant import GenerationInterrupted
        session = self.session(chat)
        session.stream, session.stream_writer = True, terminal.append
        app = AssistantApplication(session)
        self.assertEqual(app.respond("Hello."), "single")
        with self.assertRaises(GenerationInterrupted):
            app.respond("The fixture is private.", stream_writer=received.append)
        self.assertEqual(received, [self.MARKER])
        self.assertEqual(app.respond(self.FOLLOW_UP), "single")
        self.assertNotIn(self.MARKER, self.rendered(self.requests[-1]))
        self.assertEqual(terminal, [])
        self.assertTrue(session.stream)
        self.assertEqual(session.stream_writer, terminal.append)
        self.assertEqual(session._current_task_routes, [])
        self.assertEqual(session.messages, [])
        self.assertNotIn(self.MARKER, session.trace.render())

    def test_compatibility_api_session_does_not_fall_back_to_private_chat(self):
        self.config.persona_path.write_text("# Murr Persona\n\nFixture.", encoding="utf-8")
        with patch("pipeline.application.load_config", return_value=self.config), \
                patch("pipeline.application.load_policy", return_value="Fixture"), \
                patch.object(AssistantSession, "_context_plan", side_effect=self.reject_unexpected_call), \
                patch.object(AssistantSession, "_chat_complete", return_value="fixture") as complete:
            session = create_api_session()
            self.assertEqual(session.respond("Hello."), "fixture")
            self.assertEqual(session.messages, [])
            complete.assert_called_once()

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
