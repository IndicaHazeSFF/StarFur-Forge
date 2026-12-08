from contextlib import closing, redirect_stdout
import io
import sqlite3
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import starfur
from pipeline.application import AssistantApplication
from pipeline.memory_timeline_cli import SyntheticTimelineControl


class MemoryTimelineCLITests(unittest.TestCase):
    def application(self, control=None):
        return AssistantApplication(SimpleNamespace(active_model="fixture"),
                                    synthetic_timeline_control=control)

    def test_live_dispatcher_requires_local_synthetic_mode_and_single_line(self):
        self.assertIn("dedicated synthetic local CLI", self.application().respond(
            "timeline preview", trusted_local_control=True,
        ))
        now = [0]
        with closing(sqlite3.connect(":memory:")) as db:
            app = self.application(SyntheticTimelineControl(db, clock=lambda: now[0]))
            local = {"trusted_local_control": True}
            self.assertIn("dedicated synthetic local CLI", app.respond("timeline preview"))
            self.assertIn("dedicated synthetic local CLI", app.respond(
                "timeline preview", conversation_id="remote", **local,
            ))
            self.assertIn("dedicated synthetic local CLI", app.respond(
                "timeline preview", external_document_context=object(), **local,
            ))
            self.assertIn("Mixed or multiline", app.respond("hello\ntimeline preview", **local))
            self.assertIn("No chat or model", app.respond("remember: unrelated", **local))
            self.assertIn("legacy_undated", app.respond("timeline status", **local))
            preview = app.respond("timeline preview", **local)
            confirmation = "timeline confirm " + preview.rsplit(" ", 1)[1]
            now[0] = 120
            self.assertIn("refused", app.respond(confirmation, **local))
            self.assertIn("legacy_undated", app.respond("timeline status", **local))
            preview = app.respond("timeline preview", **local)
            confirmation = "timeline confirm " + preview.rsplit(" ", 1)[1]
            self.assertIn("Linked in the synthetic fixture only", app.respond(confirmation, **local))
            self.assertEqual("Synthetic fixture: timeline.", app.respond("timeline status", **local))
            self.assertIn("refused", app.respond(confirmation, **local))

    def test_actual_cli_entry_never_uses_normal_assistant_or_configured_database(self):
        output = io.StringIO()
        output.isatty = lambda: True
        with (patch.object(sys, "argv", ["starfur.py", "assistant", "--synthetic-memory-review"]),
              patch.object(sys.stdin, "isatty", return_value=True),
              patch("builtins.input", side_effect=["timeline status", "quit"]),
              patch.object(starfur, "run_interactive", side_effect=AssertionError("normal runtime invoked")),
              patch("pipeline.db.connect", side_effect=AssertionError("configured database opened")),
              redirect_stdout(output), self.assertRaises(SystemExit) as exit_info):
            starfur.main()
        self.assertEqual(exit_info.exception.code, 0)
        self.assertIn("Synthetic fixture: legacy_undated", output.getvalue())

    def test_cli_refuses_runtime_config_and_noninteractive_input(self):
        with (patch.object(sys, "argv", ["starfur.py", "assistant", "--synthetic-memory-review",
                                         "--config", "never-read.json"]),
              patch("sys.stderr", io.StringIO()), self.assertRaises(SystemExit) as exit_info):
            starfur.main()
        self.assertEqual(exit_info.exception.code, 2)
        with (patch.object(sys, "argv", ["starfur.py", "assistant", "--synthetic-memory-review"]),
              patch.object(sys.stdin, "isatty", return_value=False),
              patch("sys.stderr", io.StringIO()), self.assertRaises(SystemExit) as exit_info):
            starfur.main()
        self.assertEqual(exit_info.exception.code, 2)
