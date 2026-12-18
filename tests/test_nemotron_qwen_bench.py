"""No live providers: prove isolation, paired requests and fail-closed effects."""
from unittest import TestCase
from unittest.mock import patch

from scripts import nemotron_qwen_bench as b


class RunnerTests(TestCase):
    def test_entire_matrix(self):
        with patch.object(b, "api", side_effect=AssertionError):
            self.assertEqual(len(b.rehearsal()), 64)

    def test_empty_and_partial_replay_only_expose_authored_units(self):
        original = b.db.DB_PATH
        self.assertEqual(b.retrieve(1, 0), [[], [], [], []])
        selected = b.retrieve(2, 8)
        self.assertEqual(selected[0], [3])
        self.assertEqual(b.db.DB_PATH, original)
        self.assertNotIn("violet", str(b.recall(2, 2, selected)))
        self.assertIn("violet", str(b.recall(2, 6, selected)))
        with self.assertRaises(b.Stop):
            b.retrieve(1, 1024)

    def test_unknown_send_never_advances_after_adapter_wraps_error(self):
        for stage in ("NQ2", "NQ4"):
            cell = next(c for c in b.main_cells() if c.stage == stage)
            with patch.object(b, "submit", side_effect=TimeoutError) as send:
                with self.assertRaises(b.Stop):
                    b.run_cell(cell, (), (), True, stage)
                self.assertEqual(send.call_count, 1)

    def test_capture_rejects_drift_and_replay(self):
        cell = b.main_cells()[0]
        args = b.wire(cell, (), None, 0)
        with patch.object(b, "submit") as send:
            with self.assertRaises(b.Stop):
                b.Capture(cell, (), None, True, 0).chat(**{**args, "keep_alive": 5})
            send.assert_not_called()
        capture = b.Capture(cell, (), None, False, 0)
        capture.chat(**args)
        with self.assertRaises(b.Stop):
            capture.chat(**args)

    def test_busy_or_failed_release_stops_before_another_send(self):
        with patch.object(b, "api", return_value={"models": [{"name": "busy"}]}), \
                patch.object(b, "submit") as submit:
            with self.assertRaises(b.Stop):
                b.batch(1, "NQ1", b.MODELS[0], None, True)
            submit.assert_not_called()
        with patch.object(b, "api", return_value={"models": []}), \
                patch.object(b, "gpu", return_value=[3000, 8000, 0]), \
                patch.object(b, "idle", side_effect=b.Stop("still loaded")), \
                patch.object(b, "run_cell", return_value={}) as cell:
            with self.assertRaises(b.Stop):
                b.batch(1, "NQ1", b.MODELS[0], None, True)
            self.assertEqual(cell.call_count, 1)
