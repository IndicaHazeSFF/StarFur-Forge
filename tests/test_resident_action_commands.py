import sys
import tempfile
import types
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.modules.setdefault("ollama", types.ModuleType("ollama"))

from pipeline.assistant import AssistantConfig, AssistantSession
from pipeline.application import AssistantApplication, ConversationNotFoundError
from pipeline.persona_registry import PersonaRegistry, load_persona_package


class ResidentActionCommandTests(unittest.TestCase):
    def _session(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        root = Path(temporary.name)
        murr_path = root / "murr.md"
        nova_path = root / "nova.md"
        murr_path.write_text("# Murr Persona\n\nMurr prompt.", encoding="utf-8")
        nova_path.write_text("# Nova Persona\n\nNova prompt.", encoding="utf-8")
        murr = load_persona_package(murr_path)
        nova = load_persona_package(nova_path)
        calls = []
        session = AssistantSession(
            AssistantConfig("test-model", Path("persona/default.md"), Path("config/assistant_policy.md"), "personal", 4, 2, "off", "off"),
            murr,
            persona_registry=PersonaRegistry((murr, nova)),
            chat=lambda **kwargs: calls.append(kwargs) or {"message": {"content": "model output"}},
            memory_loader=lambda **kwargs: [],
            policy="Policy",
        )
        return session, calls

    def test_explicit_action_is_persona_local_and_never_calls_the_model(self):
        session, calls = self._session()

        self.assertIn("Resident action: idle", session.respond("resident status"))
        self.assertIn("Resident action set to: reading", session.respond("resident action reading"))
        self.assertEqual(session.persona_runtime_state.resident_action.kind, "reading")
        self.assertEqual(session.persona_runtime_state.resident_action.source, "explicit_core")
        self.assertIn("Active persona set to: nova", session.respond("persona use nova"))
        self.assertIn("Resident action: idle", session.respond("resident status"))
        self.assertIn("Active persona set to: murr", session.respond("persona use murr"))
        self.assertIn("Resident action: reading", session.respond("resident status"))
        self.assertEqual(calls, [])

    def test_malformed_resident_forms_stay_in_core_and_clear_restores_idle(self):
        session, calls = self._session()

        self.assertIn("invalid", session.respond("resident action definitely-not-real"))
        self.assertIn("Unknown or malformed resident command", session.respond("resident schedule work"))
        self.assertIn("Resident action set to: working", session.respond("resident action working"))
        self.assertIn("Resident action set to: idle", session.respond("resident action clear"))
        self.assertEqual(session.persona_runtime_state.resident_action.source, "core_default")
        self.assertEqual(calls, [])


    def test_preview_is_persona_bound_deterministic_and_nonmutating(self):
        session, calls = self._session()
        initial = session.persona_runtime_state
        for slot, cue in enumerate(("no cue", "resting", "no cue", "reading")):
            with self.subTest(slot=slot):
                output = session.respond(f"resident routine preview {slot}")
                self.assertIn(f"murr (slot {slot}): {cue}.", output)
                self.assertIn("No action changed and no timer was started.", output)
        self.assertIs(session.persona_runtime_state, initial)
        session.respond("resident action working")
        explicit = session.persona_runtime_state
        self.assertIn("murr (slot 1): no cue.", session.respond("resident routine preview 1"))
        self.assertIs(session.persona_runtime_state, explicit)
        session.respond("persona use nova")
        self.assertIn("nova (slot 3): reading.", session.respond("resident routine preview 3"))
        self.assertEqual(session.messages, [])
        self.assertEqual(calls, [])

    def test_invalid_and_mixed_routine_input_never_falls_through(self):
        session, calls = self._session()
        for text in ("resident routine", "resident routine preview 01", "resident routine preview 4",
                     "resident routine preview １", "resident routine preview 1 extra", "resident routine on"):
            with self.subTest(text=text):
                self.assertIn("Usage: resident routine preview", session.respond(text))
        self.assertIn("Mixed or multiline Core control input",
                      session.respond("resident routine preview 1\nOrdinary chat."))
        self.assertEqual(calls, [])


    def test_ambient_presence_does_not_cross_conversations_or_persona_round_trips(self):
        default, calls = self._session()
        app = AssistantApplication(default, session_factory=lambda: self._session()[0])
        with app._locked_session_for("second"):
            pass
        scope = app.resident_snapshot()["ambient_presence"]["selection"]
        other = app.resident_snapshot(conversation_id="second")["ambient_presence"]
        self.assertNotEqual(scope, other["selection"])
        app.set_ambient_presence(selection=scope, enabled=True)
        self.assertTrue(app.resident_snapshot()["ambient_presence"]["enabled"])
        self.assertFalse(app.resident_snapshot(conversation_id="second")["ambient_presence"]["enabled"])
        with self.assertRaises(ValueError):
            app.set_ambient_presence(conversation_id="second", selection=scope, enabled=True)
        self.assertIn("nova", app.respond("persona use nova"))
        self.assertFalse(app.resident_snapshot()["ambient_presence"]["enabled"])
        self.assertIn("murr", app.respond("persona use murr"))
        current = app.resident_snapshot()["ambient_presence"]
        self.assertFalse(current["enabled"])
        self.assertNotEqual(current["selection"], scope)
        with self.assertRaises(ValueError):
            app.set_ambient_presence(selection=scope, enabled=True)
        self.assertEqual(calls, [])

    def test_ambient_presence_does_not_survive_eviction_or_application_restart(self):
        default, _ = self._session()
        app = AssistantApplication(default, session_factory=lambda: self._session()[0], max_conversations=1)
        with app._locked_session_for("old"):
            pass
        scope = app.resident_snapshot(conversation_id="old")["ambient_presence"]["selection"]
        app.set_ambient_presence(conversation_id="old", selection=scope, enabled=True)
        with app._locked_session_for("replacement"):
            pass
        with self.assertRaises(ConversationNotFoundError):
            app.set_ambient_presence(conversation_id="old", selection=scope, enabled=True)
        with app._locked_session_for("old"):
            pass
        recreated = app.resident_snapshot(conversation_id="old")["ambient_presence"]
        self.assertFalse(recreated["enabled"])
        self.assertNotEqual(recreated["selection"], scope)
        app.set_ambient_presence(conversation_id="old", selection=recreated["selection"], enabled=True)
        fresh, _ = self._session()
        restarted = AssistantApplication(fresh, session_factory=lambda: self._session()[0])
        with restarted._locked_session_for("old"):
            pass
        new = restarted.resident_snapshot(conversation_id="old")["ambient_presence"]
        self.assertFalse(new["enabled"])
        self.assertNotEqual(new["selection"], recreated["selection"])


if __name__ == "__main__":
    unittest.main()
