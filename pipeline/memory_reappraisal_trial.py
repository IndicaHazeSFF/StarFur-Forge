"""Detached reappraisal lifecycle, exercised only with synthetic transports.

No runtime ingress or provider is registered. The caller owns authority,
transport deadlines and serialization of policy changes against submission.
A fresh check here alone cannot guarantee cross-process revocation ordering.
"""

from dataclasses import dataclass, field
from itertools import islice

from pipeline.memory_reappraisal_context import project_reappraisal


MAX_REPLY_BYTES = 4096
MAX_REPLY_EVENTS = 256


@dataclass(frozen=True)
class ReplyEvent:
    text: str = field(default="", repr=False)
    finished: bool = False


@dataclass(frozen=True)
class TrialResult:
    status: str
    reply: str | None = field(default=None, repr=False)


def run_reappraisal_trial(
    grant, *, at_read, current_state, snapshot, effective_as_of, known_as_of, open_reply,
):
    """Read current attestation, submit at most once, and return only a full reply.

    open_reply takes a protected context packet and returns a context manager
    that yields bounded/deadline-limited ReplyEvents and owns stream cleanup.
    No callbacks for publishing partial text, history, trace or proposals exist.
    """
    try:
        packet = project_reappraisal(
            grant, at_read=at_read, before_submit=current_state(), snapshot=snapshot,
            effective_as_of=effective_as_of, known_as_of=known_as_of,
        )
        if packet is None:
            return TrialResult("unavailable")
        parts = []
        length = 0
        finished = False
        exhausted = False
        with open_reply(packet) as reply_events:
            for index, event in enumerate(islice(reply_events, MAX_REPLY_EVENTS + 1)):
                if (index >= MAX_REPLY_EVENTS or finished or type(event) is not ReplyEvent
                        or type(event.finished) is not bool or type(event.text) is not str
                        or len(event.text) > MAX_REPLY_BYTES):
                    return TrialResult("invalid_reply")
                length += len(event.text.encode("utf-8"))
                if length > MAX_REPLY_BYTES:
                    return TrialResult("invalid_reply")
                parts.append(event.text)
                finished = event.finished
            exhausted = True
        reply = "".join(parts)
        if not exhausted or not finished or not reply.strip():
            return TrialResult("invalid_reply")
        return TrialResult("completed", reply)
    except (InterruptedError, KeyboardInterrupt):
        return TrialResult("interrupted")
    except TimeoutError:
        return TrialResult("timed_out")
    except Exception:
        # No provider exception text, returned fragments or packet in diagnostics.
        return TrialResult("failed")
