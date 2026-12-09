"""Standalone synthetic memory reappraisal demo; no installed StarFur state."""

import argparse
from contextlib import contextmanager
from dataclasses import replace
from datetime import datetime, timezone
import json
import sys

from pipeline.memory_reappraisal_context import Evidence, ReadBinding, ReadState, ReappraisalSnapshot
from pipeline.memory_reappraisal_trial import ReplyEvent, run_reappraisal_trial


_CASES = {
    "then": ("completed", 1),
    "now": ("completed", 1),
    "revoked": ("unavailable", 0),
    "interrupted": ("interrupted", 1),
}


def run_demo(case, write):
    """Execute one fixed case; arbitrary prompts and paths are not accepted."""
    expected = _CASES[case]
    monday = datetime(2042, 1, 6, tzinfo=timezone.utc)
    friday = datetime(2042, 1, 10, tzinfo=timezone.utc)
    cutoff = monday if case == "then" else friday
    binding = ReadBinding("fixture-owner", "fixture-session", "murr", "gui-backup", "p1", "fake1")
    at_read = ReadState(binding, "local_terminal", True, True, True, True)
    event = Evidence("backup-request", monday, monday, "Roger asked for a GUI backup.", True)
    if case == "then":
        reading = Evidence("initial-reading", monday, monday, "I felt doubted.", True)
        trigger = None
    else:
        reading = Evidence("later-reading", friday, friday, "I appreciate having a way back.", True)
        trigger = Evidence("edit-recovered", friday, friday, "The backup rescued a failed edit.", True)
    snapshot = ReappraisalSnapshot(
        1, binding, cutoff, cutoff, event, reading, trigger, event.evidence_id,
        trigger.evidence_id if trigger else None, False,
    )
    current = (
        replace(at_read, binding=replace(binding, policy_revision="p2"), opted_in=False)
        if case == "revoked" else at_read
    )
    submissions = 0

    @contextmanager
    def open_fake_reply(packet):
        nonlocal submissions
        submissions += 1
        data = json.loads(packet.data)

        def events():
            yield ReplyEvent(data["subjective_reading"]["text"])
            if case == "interrupted":
                raise InterruptedError()
            later = data.get("later_observed_event")
            yield ReplyEvent(" " + later["text"] if later else "", finished=True)

        stream = events()
        try:
            yield stream
        finally:
            stream.close()

    write("Synthetic terminal demo. No installed memory, network, or model is used.")
    result = run_reappraisal_trial(
        binding, at_read=at_read, current_state=lambda: current, snapshot=snapshot,
        effective_as_of=cutoff, known_as_of=cutoff, open_reply=open_fake_reply,
    )
    write(f"Case: {case} | Status: {result.status} | Fake submissions: {submissions}")
    if (result.status, submissions) != expected or (result.reply is not None) != (expected[0] == "completed"):
        write("Fixture check failed; no reply displayed.")
        return 1
    write(f"Fake reply: {result.reply}" if result.reply is not None else "No reply displayed.")
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("case", choices=tuple(_CASES))
    args = parser.parse_args(argv)
    if not sys.stdin.isatty() or not sys.stdout.isatty():
        parser.error("the demo requires an interactive terminal")
    return run_demo(args.case, print)


if __name__ == "__main__":
    raise SystemExit(main())
