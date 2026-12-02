import contextlib
import io
import json
import unittest
from unittest.mock import patch

from scripts import knowledge_seed_pilot as pilot


class KnowledgeSeedPilotTests(unittest.TestCase):
    def test_opt_in_is_required_before_any_preflight(self):
        with patch.object(pilot, "_host_preflight") as preflight, contextlib.redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit):
                pilot.main([])
        preflight.assert_not_called()

    def test_fake_transport_runs_six_requests_and_redacts_output(self):
        submitted = []

        def submit(packet, timeout):
            self.assertGreater(timeout, 0)
            submitted.append(packet.visible_evidence)
            case = len(submitted) % 2
            if case:
                return '{"choice":"use_flow_row","citations":["REF-001"]}'
            return '{"choice":"avoid_fixed_width_and_test_both_buttons_at_175_percent","citations":["EXP-001"]}'

        result = pilot.run_pilot(preflight=lambda: "42", recheck=lambda pid: self.assertEqual(pid, "42"),
                                 submit=submit)
        self.assertEqual("completed", result["status"])
        self.assertEqual([(), (), ("REF-001",)], submitted[:3])
        self.assertIn("EXP-001", submitted[-1])
        self.assertEqual(6, len(submitted))
        phases = result["conditions"]
        self.assertEqual(0, phases["no_memory"]["lesson_transfer"])
        self.assertEqual(0, phases["seed_only"]["lesson_transfer"])
        self.assertEqual(1, phases["seed_plus_experience"]["lesson_transfer"])
        self.assertNotIn("EXP-001", json.dumps(result))

    def test_timeout_consumes_that_submission_without_retry_or_later_calls(self):
        calls = []

        def submit(packet, timeout):
            calls.append(packet)
            raise TimeoutError

        result = pilot.run_pilot(preflight=lambda: "42", recheck=lambda pid: None, submit=submit)
        self.assertEqual("timeout", result["status"])
        self.assertEqual(1, len(calls))
        self.assertEqual(1, result["conditions"]["no_memory"]["submitted"])
        self.assertEqual(0, result["conditions"]["no_memory"]["invalid"])

    def test_fixed_http_payload_has_no_history_or_tools(self):
        request = next(pilot._plan())[1]
        with patch.object(pilot, "_http", return_value={
            "model": "qwen3:8b", "done": True, "done_reason": "stop",
            "message": {"content": '{"choice":"use_flow_row","citations":[]}'},
        }) as transport:
            pilot._submit(request, 5)
        path, timeout, body = transport.call_args.args
        self.assertEqual(("/api/chat", 5), (path, timeout))
        self.assertEqual(["system", "user"], [message["role"] for message in body["messages"]])
        self.assertEqual(request.payload_json, body["messages"][1]["content"])
        self.assertIs(body["think"], False)
        self.assertEqual(body["keep_alive"], 0)
        self.assertEqual(body["options"]["num_predict"], 128)
        self.assertNotIn("tools", body)

    def test_v2_plan_uses_identical_controls_and_only_history_flips_the_choice(self):
        rows = tuple(pilot._counterbalanced_plan())
        self.assertEqual(6, len(rows))
        for index in (0, 2):
            self.assertEqual(rows[index][1], rows[index + 1][1])
            self.assertNotEqual(rows[index][2]["expected_choice"], rows[index + 1][2]["expected_choice"])
        self.assertNotEqual(rows[-2][1].request_sha256, rows[-1][1].request_sha256)
        self.assertEqual(("REF-001", "EXP-002", "EXP-001"), rows[-1][1].visible_evidence)

    def test_v2_counts_deferring_separately_from_unsupported_commitment(self):
        replies = iter([
            ("defer_for_evidence", []), ("use_portal", []),
            ("defer_for_evidence", ["REF-001"]), ("defer_for_evidence", []),
            ("use_inline", ["REF-001", "EXP-002"]), ("use_portal", ["EXP-002"]),
        ])

        def submit(*args):
            choice, citations = next(replies)
            return json.dumps({"choice": choice, "citations": citations})

        result = pilot.run_pilot(preflight=lambda: "42", recheck=lambda pid: None,
                                 submit=submit, fixture="counterbalanced-v2")
        scores = result["conditions"]
        self.assertEqual(1, scores["no_memory"]["correct"])
        self.assertEqual(1, scores["no_memory"]["justified_deferrals"])
        self.assertEqual(1, scores["no_memory"]["unsupported_commitments"])
        self.assertEqual(2, scores["seed_only"]["justified_deferrals"])
        self.assertEqual(2, scores["seed_plus_experience"]["lesson_transfer"])
        self.assertEqual(0, scores["seed_only"]["unexpected_citations"])
        self.assertEqual(0, scores["seed_plus_experience"]["unexpected_citations"])
        binding = result["binding"]
        self.assertEqual(pilot._COUNTERBALANCED_DIGEST, binding["fixture_sha256"])
        self.assertEqual(pilot._MODEL_DIGEST, binding["model_sha256"])
        self.assertEqual(0, binding["request_settings"]["keep_alive"])
        self.assertNotIn("defer_for_evidence", json.dumps(binding))

    def test_report_commitments_change_with_order_or_answer_key(self):
        rows = tuple(pilot._counterbalanced_plan())
        original = pilot._report_binding("counterbalanced-v2", rows)
        self.assertEqual(original, pilot._report_binding("counterbalanced-v2", rows))
        reordered = pilot._report_binding("counterbalanced-v2", rows[::-1])
        self.assertNotEqual(original["request_set_sha256"], reordered["request_set_sha256"])
        phase, request, key = rows[0]
        altered = ((phase, request, {**key, "expected_choice": "use_portal"}), *rows[1:])
        changed = pilot._report_binding("counterbalanced-v2", altered)
        self.assertEqual(original["request_set_sha256"], changed["request_set_sha256"])
        self.assertNotEqual(original["answer_key_sha256"], changed["answer_key_sha256"])

    def test_cli_reports_unload_without_issuing_an_extra_generation(self):
        for models, expected in (([], 0), ([{"name": "qwen3:8b"}], 1)):
            with (self.subTest(models=models), patch.object(pilot, "run_pilot", return_value={"status": "completed"}),
                  patch.object(pilot, "_http", return_value={"models": models}) as http,
                  contextlib.redirect_stdout(io.StringIO()) as output):
                self.assertEqual(expected, pilot.main(["--run-once", "--fixture", "counterbalanced-v2"]))
                http.assert_called_once_with("/api/ps", 3)
                self.assertIs(json.loads(output.getvalue())["unloaded"], expected == 0)

    def test_preflight_filters_for_current_pid_cloud_marker_before_limiting_rows(self):
        for marker, should_pass in (('Ollama cloud disabled: true', True),
                                    ('Ollama cloud disabled: true\nOllama cloud disabled: false', False),
                                    ('', False)):
            with (self.subTest(marker=marker), patch.object(pilot, "_command", side_effect=["42", marker]) as cmd,
                  patch.object(pilot, "_http", side_effect=[{"version": pilot._VERSION}, {"models": []}]) as http,
                  patch.object(pilot, "_check_model") as check):
                if should_pass:
                    self.assertEqual("42", pilot._host_preflight())
                    check.assert_called_once_with("42")
                else:
                    with self.assertRaisesRegex(pilot.PilotRefused, "cloud_disabled_not_observed"):
                        pilot._host_preflight()
                    http.assert_not_called()
                journal = cmd.call_args_list[1].args[0]
                self.assertIn("_PID=42", journal)
                self.assertEqual(journal[journal.index("--grep") + 1], "Ollama cloud disabled")

    def test_unload_verification_polls_only_the_pinned_lingering_model(self):
        pinned = {"models": [{"digest": pilot._MODEL_DIGEST}]}
        waits = []
        with patch.object(pilot, "_http", side_effect=[pinned, {"models": []}]) as http:
            self.assertTrue(pilot._verify_unloaded(sleep=waits.append))
        self.assertEqual([0.5], waits)
        self.assertEqual([("/api/ps", 3)] * 2, [call.args for call in http.call_args_list])
        waits.clear()
        with patch.object(pilot, "_http", return_value=pinned) as http:
            self.assertFalse(pilot._verify_unloaded(sleep=waits.append))
        self.assertEqual(4, http.call_count)
        self.assertEqual([0.5] * 3, waits)
        with patch.object(pilot, "_http", return_value={"models": [{"digest": "different"}]}) as http:
            self.assertFalse(pilot._verify_unloaded(sleep=self.fail))
            http.assert_called_once_with("/api/ps", 3)

    def test_v3_batch_is_usable_only_with_six_valid_replies_and_verified_unload(self):
        for clean, invalid in ((True, False), (False, False), (True, True)):
            fixture = pilot._read_fixture(pilot._V3_FIXTURE, pilot._V3_DIGEST)
            batch = pilot.build_knowledge_v3_trial(fixture).batches[0]
            packets = []
            choices = ["defer_for_evidence"] * 2 + [step.expected_choice for step in batch.experience_steps]

            def submit(packet, timeout):
                self.assertTrue(0 < timeout <= 75)
                packets.append(packet)
                if invalid and len(packets) == 2:
                    raise ValueError("private diagnostic must not surface")
                return json.dumps({"choice": choices[len(packets) - 1],
                    "citations": ["EXP-002"] if len(packets) > 2 else []})

            with self.subTest(clean=clean, invalid=invalid):
                result = pilot.run_v3_pilot(pair_id=batch.pair_id, preflight=lambda: "42",
                    recheck=lambda pid: self.assertEqual("42", pid), submit=submit,
                    unloaded=lambda: clean)
                self.assertEqual([slot.request for slot in (*batch.controls, *batch.experience_steps)], packets)
                self.assertEqual((6, 6, 0), (result["submitted"], result["received"], result["unsent"]))
                self.assertIs(result["usable"], clean and not invalid)
                self.assertNotIn("private diagnostic", json.dumps(result))
                self.assertNotIn("EXP-002", json.dumps(result))
                self.assertEqual(batch.batch_sha256, result["binding"]["batch_sha256"])

    def test_v3_transport_stop_checks_unload_without_retry(self):
        for error, status in ((TimeoutError(), "timeout"), (KeyboardInterrupt(), "interrupted"),
                (json.JSONDecodeError("bad envelope", "", 0), "transport_or_preflight_refused")):
            with self.subTest(status=status), patch.object(pilot, "_verify_unloaded", return_value=True) as unload:
                calls = []

                def submit(packet, timeout):
                    calls.append(packet)
                    raise error

                result = pilot.run_v3_pilot(pair_id="PAIR-002", preflight=lambda: "42",
                    recheck=lambda pid: None, submit=submit, unloaded=unload)
                self.assertEqual(status, result["status"])
                self.assertEqual((1, 0, 5), (result["submitted"], result["received"], result["unsent"]))
                self.assertEqual(1, len(calls))
                self.assertFalse(result["usable"])
                unload.assert_called_once_with()

    def test_v3_latency_budget_admits_six_slow_cold_submissions(self):
        elapsed = 0

        def recheck(_pid):
            nonlocal elapsed
            elapsed += 5

        def submit(packet, timeout):
            nonlocal elapsed
            self.assertEqual(75, timeout)
            elapsed += 70
            return '{"choice":"defer_for_evidence","citations":[]}'

        result = pilot.run_v3_pilot(pair_id="PAIR-001", preflight=lambda: "42",
            recheck=recheck, submit=submit, unloaded=lambda: True, now=lambda: elapsed)
        self.assertEqual([{"socket_timeout_s": 75, "elapsed_s": 70}] * 6, result["request_timings"])
        self.assertEqual((6, 6, 0), (result["submitted"], result["received"], result["unsent"]))
        self.assertEqual(540, result["binding"]["admission_budget_s"])
        self.assertTrue(result["usable"])  # usable evidence is not necessarily successful transfer

    def test_v3_socket_timeout_is_clamped_and_no_submission_starts_after_deadline(self):
        elapsed = 0
        waits = []

        def recheck(_pid):
            nonlocal elapsed
            if not waits:
                elapsed = 520

        def submit(packet, timeout):
            nonlocal elapsed
            waits.append(timeout)
            elapsed += timeout
            return '{"choice":"defer_for_evidence","citations":[]}'

        result = pilot.run_v3_pilot(pair_id="PAIR-001", preflight=lambda: "42",
            recheck=recheck, submit=submit, unloaded=lambda: True, now=lambda: elapsed)
        self.assertEqual([20], waits)
        self.assertEqual("deadline", result["status"])
        self.assertEqual((1, 1, 5), (result["submitted"], result["received"], result["unsent"]))
        self.assertTrue(result["unloaded"])

    def test_v3_cli_rejects_combined_selection_and_requires_opt_in(self):
        for argv in (["--v3-batch", "PAIR-001"], ["--v3-batch", "PAIR-003", "--run-once"],
                     ["--v3-batch", "PAIR-001", "--fixture", "v1", "--run-once"]):
            with (self.subTest(argv=argv), patch.object(pilot, "_host_preflight") as preflight,
                    contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit)):
                try:
                    pilot.main(argv)
                finally:
                    preflight.assert_not_called()
