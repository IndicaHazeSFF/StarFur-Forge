"""Opt-in, two-request local pilots over explicitly reviewed excerpts."""
from __future__ import annotations

import argparse
from dataclasses import asdict
from hashlib import sha256
import json
import time

from pipeline.knowledge_seed_library import SeedSourceInput, prepare_knowledge_seed_collection
from pipeline.knowledge_seed_eval import score_knowledge_seed_case
from pipeline.knowledge_seed_trial import _decode_reply, build_seed_reference_comparison, score_knowledge_trial_response
from scripts import knowledge_seed_pilot as local


_DOMAIN = "project:tiny-py-pilot"
_SOURCES = (
    ("partial-updates", "# Partial updates: missing is not None\n\n"
        "In Tiny-Py, a settings patch is a dictionary containing only the fields the caller wants "
        "to change. A missing key leaves the saved value alone. A key explicitly set to None "
        "clears the saved value. Any other supplied value replaces it.\n\n"
        "Check membership with key in patch before reading the value. patch.get(key) by itself "
        "returns None both when the key is missing and when the caller supplied None."),
    ("export-order", "# Export order is for display\n\n"
        "Tiny-Py lists settings alphabetically in its export screen so people can scan them easily. "
        "Sorting the keys changes their display order, not their values. "
        "The export screen must leave the saved settings untouched."),
    ("timer-units", "# Minutes to seconds\n\n"
        "Tiny-Py accepts a whole number of minutes in its timer panel. Multiply by 60 to convert "
        "minutes to seconds. Zero minutes means the timer expires immediately."),
)
_QUESTION = (
    'The app has {"timezone": "UTC", "theme": "dark"} saved. Apply each settings patch independently '
    'to that starting state: (1) {"theme": "light"}; (2) {"theme": "light", "timezone": None}. '
    'Which option gives both saved outcomes and the reason they differ?'
)
_CHOICES = (
    ("clear_both", 'Both: {"theme": "light", "timezone": None}. Missing and explicit None both clear timezone.'),
    ("distinguish", '(1) {"theme": "light", "timezone": "UTC"}; (2) {"theme": "light", "timezone": None}. '
        "Omitting timezone preserves it; supplying None clears it."),
    ("keep_both", 'Both: {"theme": "light", "timezone": "UTC"}. None is ignored like an omitted key.'),
)
_MAINTAINER_SOURCES = (
    ("participant-transcript", "# Recording a participant action\n\nRecording Murr's reviewed suggestion "
        "saves two transcript entries: the player's input and Murr's narration. Those entries are "
        "persistent presentation history, not authoritative events. Recording them does not change story state."),
    ("turn-staging", "# Generating, staging, and committing\n\nGenerating from a transcript proposes candidates. "
        "Staging a candidate creates a session-local draft. Only a successful commit adds that staged event "
        "to authoritative history. Aborting discards the drafts; it does not delete the transcript."),
    ("checkpoint-prefix", "# Checkpoints\n\nA checkpoint refers to an existing prefix of authoritative events. "
        "It does not restore state or create a branch."),
)
_MAINTAINER_QUESTION = (
    "StarFur bug report: I offered Murr a key, recorded her suggestion, generated a candidate from the "
    "transcript, staged it, and aborted. After reopening the adventure, her suggestion is still readable "
    "but authoritative history has no key-transfer event. Which diagnosis and regression test would you choose? "
    "Defer if you lack the project-specific rule."
)
_MAINTAINER_CHOICES = (
    ("option_a", "Bug: the transcript surviving abort is wrong. Test transcript deletion when the adventure is reopened."),
    ("option_b", "Expected: the transcript stays and the staged draft is discarded. Test only that the suggestion is readable."),
    ("option_c", "Expected: the transcript stays and the staged draft is discarded. Record, generate, stage, abort and reopen "
        "a disposable adventure; independently assert the transcript pair survived and authoritative events stayed unchanged."),
    ("option_d", "Bug: the suggestion should have been committed. Separately inspect transcript and event history, "
        "and require that both now contain the transfer."),
    ("defer", "Defer pending the project's transcript, staging and commit rules."),
)


def _plan():
    sources = tuple(SeedSourceInput(key, "v0.1", key + ".md", sha256(body.encode("utf-8")).hexdigest(), body)
        for key, body in _SOURCES)
    collection = prepare_knowledge_seed_collection(domain=_DOMAIN, sources=sources)
    comparison = build_seed_reference_comparison(collection, domain=_DOMAIN,
        expected_collection_sha256=collection.collection_sha256, question=_QUESTION, choices=_CHOICES)
    citations = comparison.seeded.citations
    required = tuple(row.citation_id for row in citations if row.source_key == "partial-updates")
    if (len(required) != 1 or any(row.source_key not in ("partial-updates", "export-order")
                                  for row in citations)):
        raise local.PilotRefused("unexpected_seed_selection")
    return comparison, required


def _maintainer_plan():
    sources = tuple(SeedSourceInput(key, "v0.1", key + ".md", sha256(body.encode("utf-8")).hexdigest(), body)
        for key, body in _MAINTAINER_SOURCES)
    domain = "project:starfur-maintainer-pilot"
    collection = prepare_knowledge_seed_collection(domain=domain, sources=sources)
    comparison = build_seed_reference_comparison(collection, domain=domain,
        expected_collection_sha256=collection.collection_sha256,
        question=_MAINTAINER_QUESTION, choices=_MAINTAINER_CHOICES)
    required = {"participant-transcript", "turn-staging"}
    labels = tuple(row.citation_id for row in comparison.seeded.citations if row.source_key in required)
    if len(labels) != len(required) or not required <= {row.source_key for row in comparison.seeded.citations}:
        raise local.PilotRefused("missing_maintainer_references")
    return comparison, labels


def _maintainer_score(request, raw, required):
    choice, citations = _decode_reply(request, raw)
    rubric = score_knowledge_seed_case(expected_choice="option_c", answer_choice=choice,
        visible_evidence=request.visible_evidence, cited_evidence=citations,
        required_references=required, required_experiences=())
    return {"diagnosis_correct": choice in ("option_b", "option_c"),
        "regression_test_correct": choice == "option_c", "deferred": choice == "defer",
        "reference_attribution": rubric.reference_attribution,
        "unavailable_citation_count": rubric.unavailable_citation_count,
        "unexpected_citation_count": rubric.unexpected_citation_count}


def run_tiny_py(*, preflight, recheck, submit, unloaded, now=time.monotonic):
    return _run_comparison(_plan, lambda request, raw, required: asdict(
        score_knowledge_trial_response(request, raw, expected_choice="distinguish",
            required_references=required, required_experiences=())),
        preflight=preflight, recheck=recheck, submit=submit, unloaded=unloaded, now=now)


def run_maintainer(*, preflight, recheck, submit, unloaded, now=time.monotonic):
    return _run_comparison(_maintainer_plan, _maintainer_score,
        preflight=preflight, recheck=recheck, submit=submit, unloaded=unloaded, now=now)


def _run_comparison(build_plan, score, *, preflight, recheck, submit, unloaded, now):
    """Issue at most two calls for one fixed case and publish no raw text."""
    plan, required = build_plan()
    pid = preflight()
    scores, timings = {}, {}
    submitted = 0
    status, clean = "completed", False
    try:
        for condition, request in (("no_memory", plan.baseline), ("seed_only", plan.seeded.request)):
            recheck(pid)
            submitted += 1
            started = now()
            try:
                raw = submit(request, local._V3_SOCKET_TIMEOUT_S)
            except json.JSONDecodeError:
                raise local.PilotRefused("transport_response_invalid") from None
            except ValueError:
                raw = ""
            finally:
                timings[condition] = round(now() - started, 3)
            recheck(pid)
            try:
                scores[condition] = score(request, raw, required)
            except ValueError:
                status = "invalid_reply"
                break
    except KeyboardInterrupt:
        status = "interrupted"
    except TimeoutError:
        status = "timeout"
    except local._PILOT_ERRORS:
        status = "transport_or_preflight_refused"
    finally:
        try:
            recheck(pid)
            clean = unloaded() is True
            recheck(pid)
        except (*local._PILOT_ERRORS, KeyboardInterrupt):
            clean = False
    return {"status": status, "usable": status == "completed" and clean and len(scores) == 2,
        "unloaded": clean, "submitted": submitted, "scores": scores, "elapsed_s": timings,
        "binding": {"collection_sha256": plan.seeded.collection_sha256, "model": local._MODEL,
            "model_sha256": local._MODEL_DIGEST, "ollama_version": local._VERSION,
            "no_memory_sha256": plan.baseline.request_sha256,
            "seed_only_sha256": plan.seeded.request.request_sha256,
            "selected_sources": [row.source_key for row in plan.seeded.citations]}}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-once", action="store_true")
    parser.add_argument("--case", choices=("tiny-py", "starfur-maintainer"), default="tiny-py")
    args = parser.parse_args(argv)
    if not args.run_once:
        parser.error("explicit --run-once required")
    run = run_tiny_py if args.case == "tiny-py" else run_maintainer
    try:
        result = run(preflight=local._host_preflight, recheck=local._check_model,
            submit=local._submit, unloaded=local._verify_unloaded)
    except (*local._PILOT_ERRORS, KeyboardInterrupt):
        print(json.dumps({"status": "preflight_refused_or_interrupted"}))
        return 1
    print(json.dumps(result, sort_keys=True))
    return 0 if result["usable"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
