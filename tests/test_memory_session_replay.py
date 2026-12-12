"""M01: ordinary-session requests can replay a reply after direct recall stops."""
from copy import deepcopy
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from pipeline import db
from pipeline.assistant import AssistantConfig, AssistantSession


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
        self.after_forget = self.capture_after_forget()

    def session(self, chat):
        return AssistantSession(
            self.config, "Murr", chat=chat, policy="Synthetic fixture only",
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

    def capture_after_forget(self):
        key = db.create_assistant_memory(
            "StarFur", "project_context", "The fixture phrase is " + self.MARKER,
        )
        self.replies.append(self.MARKER)
        self.assertEqual(self.reader.respond("Which fixture phrase was recorded?"), self.MARKER)
        self.assertIn(self.MARKER, self.rendered(self.requests[-1]))
        matches = db.retrieve_assistant_memories(self.MARKER)
        self.assertIn(key, [match["memory"]["id"] for match in matches])

        prior_count = len(self.requests)
        receipt = self.controller.respond("forget: " + self.MARKER)
        self.assertTrue(receipt.startswith("Forgotten memory "))
        self.assertEqual(len(self.requests), prior_count)
        self.assertEqual(db.get_assistant_memory(key)["status"], "forgotten")
        self.assertEqual(db.retrieve_assistant_memories(self.MARKER), [])

        self.replies.extend(["Same-session fixture reply.", "Fresh-session fixture reply."])
        self.assertEqual(self.reader.respond(self.FOLLOW_UP), "Same-session fixture reply.")
        fresh = self.session(self.fake_chat)
        self.assertEqual(fresh.respond(self.FOLLOW_UP), "Fresh-session fixture reply.")
        self.assertEqual(len(self.requests), prior_count + 2)
        same, new = self.requests[-2:]
        self.assert_neutral_history(same)
        self.assertNotIn(self.MARKER, self.rendered(new))
        self.assertNotIn(self.NEUTRAL, self.rendered(new))
        return same

    def test_baseline_replays_forgotten_marker_only_through_prior_reply(self):
        self.assertEqual([(m["role"], m["content"]) for m in self.after_forget
                          if self.MARKER in m["content"]],
                         [("assistant", self.MARKER)])

    # Setup and control failures are not expected failures. M04 removes this
    # marker and the baseline assertion once it corrects ordinary-session replay.
    @unittest.expectedFailure
    def test_future_acceptance_forget_withholds_prior_echo(self):
        self.assertNotIn(self.MARKER, self.rendered(self.after_forget), "retained assistant echo")
