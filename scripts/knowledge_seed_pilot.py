"""Opt-in pilot using only the exact reviewed fictional benchmark fixture.

Run from the project root as a module. No installation, discovery beyond
bounded preflight, fallback, live memory, retries, or raw-response retention.
"""
from __future__ import annotations

import argparse
from dataclasses import asdict
from hashlib import sha256
import http.client
import json
from pathlib import Path
import re
import subprocess
import time

from pipeline.document_context import build_document_context_packet
from pipeline.document_intake import prepare_document_text
from pipeline.knowledge_seed_trial import (
    KnowledgeV3SubmissionUnknown, build_knowledge_trial_request, build_knowledge_v3_trial,
    run_knowledge_v3_batch, score_knowledge_trial_response,
)


_FIXTURE = Path(__file__).resolve().parents[1] / "tests" / "fixtures" / "knowledge_seed_v1.json"
_FIXTURE_DIGEST = "f23b1f24e509fbc789d866c2a8878701ddbf6dbf56130c39dc6175ff56bfed67"
_COUNTERBALANCED_FIXTURE = _FIXTURE.with_name("knowledge_seed_v2.json")
_COUNTERBALANCED_DIGEST = "8f6e9f4b4912111393bdb56696a37e578a775878cf55469e795759da6a5105a1"
_V3_FIXTURE = _FIXTURE.with_name("knowledge_seed_v3.json")
_V3_DIGEST = "3885f5354aed040e0ecc305d5246461ac6f6630a973c0ec53ece0e83aec21059"
_V3_PAIRS = ("PAIR-001", "PAIR-002")
_V3_SOCKET_TIMEOUT_S = 75
# Six cold requests at 75 s, with 90 s nominal headroom for identity checks.
# This is an admission deadline, not a cancellation or provider-stop guarantee.
_V3_ADMISSION_BUDGET_S = 540
_MODEL = "qwen3:8b"
_MODEL_DIGEST = "500a1f067a9f782620b40bee6f7b0c89e17ae61f686b92c24933e4ca4b2b8b41"
_VERSION = "0.32.1"
_CONDITIONS = ("no_memory", "seed_only", "seed_plus_experience")
_OPTIONS = {"temperature": 0, "seed": 420, "num_ctx": 2048, "num_predict": 128}
_REQUEST_SETTINGS = {"format": "json", "stream": False, "think": False, "keep_alive": 0}
_RUBRIC_VERSION = "knowledge-seed-score-v2"


class PilotRefused(RuntimeError):
    pass


_PILOT_ERRORS = (PilotRefused, OSError, http.client.HTTPException, ValueError, subprocess.SubprocessError)


def _read_fixture(path, expected_digest):
    with path.open("rb") as stream:
        raw = stream.read(8193)
    if sha256(raw).hexdigest() != expected_digest:
        raise PilotRefused("fixture_not_reviewed")
    return json.loads(raw)


def _plan():
    fixture = _read_fixture(_FIXTURE, _FIXTURE_DIGEST)
    references = tuple(
        (item["id"], prepare_document_text(item["text"], item["id"] + ".md",
                                           domain="project:knowledge-seed-fixture"))
        for item in fixture["references"]
    )
    experience = tuple((item["id"], item["text"]) for item in fixture["verified_experiences"])
    for condition in _CONDITIONS:
        for case in fixture["held_out_cases"]:
            evidence = ()
            if condition != "no_memory":
                evidence = tuple(
                    (ref_id, part.chunk.text)
                    for ref_id, document in references
                    for part in build_document_context_packet(document, case["question"], limit=1).chunks
                )
            if condition == "seed_plus_experience" and case["id"] == "CASE-002":
                evidence += experience
            yield condition, build_knowledge_trial_request(
                question=case["question"], choices=tuple(tuple(row) for row in case["choices"]),
                evidence=evidence,
            ), {
                "expected_choice": case["expected_choice"],
                "required_references": tuple(case["required_references"]),
                "required_experiences": tuple(case["required_experiences"]),
            }


def _counterbalanced_plan():
    fixture = _read_fixture(_COUNTERBALANCED_FIXTURE, _COUNTERBALANCED_DIGEST)
    reference = fixture["reference"]
    choices = tuple(tuple(row) for row in fixture["choices"])
    for condition in _CONDITIONS:
        for world in fixture["worlds"]:
            evidence = () if condition == "no_memory" else ((reference["id"], reference["text"]),)
            if condition == "seed_plus_experience":
                for item in reversed(world["history"]):
                    layout = {"use_inline": "Inline", "use_portal": "Portal"}[item["passed_choice"]]
                    evidence += ((item["id"], f'Local Kestrel verification revision {item["revision"]}: '
                        f"At 175% text, only {layout} kept both popup options visible and interactive."),)
            yield condition, build_knowledge_trial_request(
                question=fixture["question"], choices=choices, evidence=evidence,
            ), {
                "expected_choice": world["expected_choice"],
                "required_references": (),
                "required_experiences": tuple(world["required_experience"]),
                "supporting_references": (reference["id"],),
            }


def _http(path, timeout, payload=None):
    connection = http.client.HTTPConnection("127.0.0.1", 11434, timeout=timeout)
    try:
        connection.request("GET" if payload is None else "POST", path,
            body=None if payload is None else json.dumps(payload).encode("ascii"),
            headers={} if payload is None else {"Content-Type": "application/json"})
        response = connection.getresponse()
        if response.status != 200:
            raise PilotRefused("http_refused")
        limit = 65_536 if payload is not None else 262_144
        raw = response.read(limit + 1)
        if len(raw) > limit:
            raise PilotRefused("transport_limit")
        result = json.loads(raw)
        if type(result) is not dict:
            raise PilotRefused("transport_response_invalid")
        return result
    finally:
        connection.close()


def _command(args):
    return subprocess.check_output(args, text=True, timeout=3, stderr=subprocess.DEVNULL).strip()


def _host_preflight():
    pid = _command(["/usr/bin/systemctl", "show", "ollama", "--property=MainPID", "--value"])
    if not re.fullmatch(r"[1-9][0-9]{0,9}", pid):
        raise PilotRefused("service_not_observed")
    rows = _command(["/usr/bin/journalctl", "-b", "_PID=" + pid, "--grep",
                     "Ollama cloud disabled", "-n", "2", "--no-pager", "-o", "cat"])
    observed = re.findall(r'Ollama cloud disabled: (true|false)\b', rows)
    if not observed or observed[-1] != "true":
        raise PilotRefused("cloud_disabled_not_observed")
    if _http("/api/version", 3).get("version") != _VERSION:
        raise PilotRefused("version_changed")
    if _http("/api/ps", 3).get("models") != []:
        raise PilotRefused("local_provider_busy")
    _check_model(pid)
    return pid


def _check_model(pid):
    if _command(["/usr/bin/systemctl", "show", "ollama", "--property=MainPID", "--value"]) != pid:
        raise PilotRefused("service_changed")
    tags = _http("/api/tags", 3).get("models")
    if type(tags) is not list:
        raise PilotRefused("model_identity_unavailable")
    digests = [item.get("digest") for item in tags if type(item) is dict and item.get("name") == _MODEL]
    if digests != [_MODEL_DIGEST]:
        raise PilotRefused("model_digest_changed")


def _submit(packet, timeout):
    result = _http("/api/chat", timeout, {
        "model": _MODEL, "messages": [
            {"role": "system", "content": packet.instruction},
            {"role": "user", "content": packet.payload_json},
        ],
        **_REQUEST_SETTINGS,
        "options": dict(_OPTIONS),
    })
    message = result.get("message")
    if (result.get("model") != _MODEL or result.get("done") is not True
            or result.get("done_reason") != "stop" or type(message) is not dict
            or message.get("tool_calls") or message.get("thinking")):
        raise ValueError("invalid completion")
    return message.get("content")


def _object_digest(value):
    raw = json.dumps(value, sort_keys=True, ensure_ascii=True, separators=(",", ":")).encode("ascii")
    return sha256(raw).hexdigest()


def _report_binding(fixture, plan):
    return {
        "fixture": fixture,
        "fixture_sha256": _FIXTURE_DIGEST if fixture == "v1" else _COUNTERBALANCED_DIGEST,
        "request_set_sha256": _object_digest([(phase, packet.request_sha256) for phase, packet, _ in plan]),
        "answer_key_sha256": _object_digest([(phase, key) for phase, _, key in plan]),
        "rubric_version": _RUBRIC_VERSION,
        "model": _MODEL,
        "model_sha256": _MODEL_DIGEST,
        "ollama_version": _VERSION,
        "request_settings": {**_REQUEST_SETTINGS, "options": dict(_OPTIONS)},
    }


def run_pilot(*, preflight, recheck, submit, now=time.monotonic, fixture="v1"):
    """Consume at most six planned requests. A transport fault stops the run."""
    if fixture not in ("v1", "counterbalanced-v2"):
        raise PilotRefused("fixture_not_reviewed")
    plan = tuple(_plan() if fixture == "v1" else _counterbalanced_plan())
    if len(plan) != 6:
        raise PilotRefused("fixture_count_changed")
    pid = preflight()
    end = now() + 210
    scores = {condition: dict(submitted=0, valid=0, invalid=0, correct=0,
        reference_attribution=0, lesson_transfer=0, unavailable_citations=0,
        unexpected_citations=0, justified_deferrals=0, unsupported_commitments=0)
        for condition in _CONDITIONS}
    status = "completed"
    for condition, packet, key in plan:
        row = scores[condition]
        try:
            recheck(pid)
            timeout = min(45, end - now())
            if timeout <= 0:
                status = "deadline"
                break
            row["submitted"] += 1
            try:
                raw = submit(packet, timeout)
            except ValueError:
                row["invalid"] += 1
                continue
            recheck(pid)
            try:
                result = score_knowledge_trial_response(packet, raw, **key)
            except ValueError:
                row["invalid"] += 1
                continue
        except TimeoutError:
            status = "timeout"
            break
        except (PilotRefused, OSError, http.client.HTTPException, ValueError, subprocess.SubprocessError):
            status = "transport_or_preflight_refused"
            break
        row["valid"] += 1
        row["correct"] += result.choice_correct
        row["reference_attribution"] += result.reference_attribution is True
        row["lesson_transfer"] += result.lesson_transfer is True
        row["unavailable_citations"] += result.unavailable_citation_count
        row["unexpected_citations"] += result.unexpected_citation_count
        if "defer_for_evidence" in packet.choice_ids:
            missing_experience = not set(key["required_experiences"]) <= set(packet.visible_evidence)
            if missing_experience:
                # Already validated above; never retain or print raw replies.
                choice = json.loads(raw)["choice"]
                row["justified_deferrals" if choice == "defer_for_evidence" else "unsupported_commitments"] += 1
    return {"status": status, "binding": _report_binding(fixture, plan), "conditions": scores}


def _verify_unloaded(*, sleep=time.sleep):
    """Allow a short settling period using read-only checks, never unload a model."""
    for attempt in range(4):
        models = _http("/api/ps", 3).get("models")
        if models == []:
            return True
        if type(models) is not list or len(models) != 1 or type(models[0]) is not dict:
            return False
        if models[0].get("digest") != _MODEL_DIGEST:
            return False
        if attempt < 3:
            sleep(0.5)
    return False


def run_v3_pilot(*, pair_id, preflight, recheck, submit, unloaded, now=time.monotonic):
    """One explicitly selected fictional batch. This function never selects another."""
    if pair_id not in _V3_PAIRS:
        raise PilotRefused("fixture_not_reviewed")
    fixture = _read_fixture(_V3_FIXTURE, _V3_DIGEST)
    trial = build_knowledge_v3_trial(fixture)
    if tuple(batch.pair_id for batch in trial.batches) != _V3_PAIRS:
        raise PilotRefused("fixture_changed")
    batch = next(batch for batch in trial.batches if batch.pair_id == pair_id)
    pid = preflight()
    end = now() + _V3_ADMISSION_BUDGET_S
    submitted = 0
    status = "completed"
    clean = False
    timings = []

    def send(packet):
        nonlocal submitted, status
        try:
            recheck(pid)
            started = now()
            timeout = min(_V3_SOCKET_TIMEOUT_S, end - started)
            if timeout <= 0:
                status = "deadline"
                raise KnowledgeV3SubmissionUnknown
            submitted += 1
            try:
                raw = submit(packet, timeout)
            except json.JSONDecodeError:
                raise PilotRefused("transport_response_invalid") from None
            except ValueError:
                raw = ""  # received but invalid completion; do not report its contents
            finally:
                timings.append({"socket_timeout_s": round(timeout, 3),
                    "elapsed_s": round(now() - started, 3)})
            recheck(pid)
            return raw
        except KeyboardInterrupt:
            status = "interrupted"
        except TimeoutError:
            status = "timeout"
        except _PILOT_ERRORS:
            status = "transport_or_preflight_refused"
        raise KnowledgeV3SubmissionUnknown

    try:
        result = run_knowledge_v3_batch(fixture, batch_sha256=batch.batch_sha256, submit=send)
    finally:
        try:
            recheck(pid)
            clean = unloaded() is True
            recheck(pid)
        except (*_PILOT_ERRORS, KeyboardInterrupt):
            clean = False
    usable = (status == "completed" and clean and not result.submission_unknown
        and submitted == result.received == 6 and result.score.experience.valid_cells == 4
        and all(row.disposition in ("justified_deferral", "unsupported_commitment")
                for row in result.score.controls))
    return {"status": status, "unloaded": clean, "usable": usable,
        "submitted": submitted, "received": result.received, "unsent": 6 - submitted,
        "request_timings": timings,
        "score": asdict(result.score), "binding": {
            "pair": pair_id, "fixture_sha256": _V3_DIGEST, "trial_sha256": trial.trial_sha256,
            "batch_sha256": batch.batch_sha256, "rubric_version": "knowledge-seed-v3-score-v1",
            "model": _MODEL, "model_sha256": _MODEL_DIGEST, "ollama_version": _VERSION,
            "request_settings": {**_REQUEST_SETTINGS, "options": dict(_OPTIONS)},
            "socket_timeout_s": _V3_SOCKET_TIMEOUT_S, "admission_budget_s": _V3_ADMISSION_BUDGET_S,
        }}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-once", action="store_true",
                        help="Explicitly permit the six-request fictional local pilot")
    selection = parser.add_mutually_exclusive_group()
    selection.add_argument("--fixture", choices=("v1", "counterbalanced-v2"))
    selection.add_argument("--v3-batch", choices=_V3_PAIRS)
    args = parser.parse_args(argv)
    if not args.run_once:
        parser.error("explicit --run-once required")
    if args.v3_batch:
        try:
            result = run_v3_pilot(pair_id=args.v3_batch, preflight=_host_preflight,
                recheck=_check_model, submit=_submit, unloaded=_verify_unloaded)
        except (*_PILOT_ERRORS, KeyboardInterrupt):
            print(json.dumps({"status": "v3_refused_or_interrupted"}))
            return 1
        print(json.dumps(result, sort_keys=True))
        return 0 if result["usable"] else 1
    try:
        result = run_pilot(preflight=_host_preflight, recheck=_check_model, submit=_submit,
                           fixture=args.fixture or "v1")
    except (PilotRefused, OSError, http.client.HTTPException, ValueError, subprocess.SubprocessError):
        print(json.dumps({"status": "preflight_refused", "submitted": 0}))
        return 1
    try:
        result["unloaded"] = _verify_unloaded()
    except (PilotRefused, OSError, http.client.HTTPException, ValueError):
        result["unloaded"] = False
    print(json.dumps(result, sort_keys=True))
    return 0 if result["status"] == "completed" and result["unloaded"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
