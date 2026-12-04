"""Isolated, in-process bridge for trusted local timeline writes.

Only a trusted Core ingress may construct/drive this bridge. It does not
authenticate callers; names and request fields are not evidence of trust.
No production caller may bypass this lock for the same scope or use another
bridge/process as an equivalent authority. No runtime ingress is registered.
"""

from dataclasses import dataclass
from datetime import datetime, timezone
import math
from secrets import token_urlsafe
from threading import Lock
from time import monotonic

from pipeline.memory_timeline_store import MemoryTimelineStore, TimelineDenied


@dataclass(frozen=True)
class TimelineWrite:
    principal: str
    session: str
    namespace: str
    fact: str
    operation: str
    action: str
    record_id: str | None = None
    effective_at: datetime | None = None
    evidence_ref: str | None = None
    corrects: str | None = None

    def __post_init__(self):
        for value in (self.principal, self.session, self.namespace, self.fact, self.operation):
            if type(value) is not str or not 0 < len(value) <= 64 or not value.isprintable():
                raise ValueError("invalid timeline operation identity")
        if self.action == "forget":
            if any(item is not None for item in
                   (self.record_id, self.effective_at, self.evidence_ref, self.corrects)):
                raise ValueError("forget must bind only the exact timeline")
        elif self.action in ("append", "correct"):
            if type(self.record_id) is not str or not 0 < len(self.record_id) <= 64:
                raise ValueError("invalid evidence record ID")
            if type(self.evidence_ref) is not str or not 0 < len(self.evidence_ref) <= 256:
                raise ValueError("invalid evidence reference")
            if type(self.effective_at) is not datetime or self.effective_at.utcoffset() is None:
                raise ValueError("effective time must be timezone-aware")
            object.__setattr__(self, "effective_at", self.effective_at.astimezone(timezone.utc))
            if self.action == "correct":
                if type(self.corrects) is not str or not 0 < len(self.corrects) <= 64:
                    raise ValueError("correction requires an exact predecessor")
            elif self.corrects is not None:
                raise ValueError("append must not name a predecessor")
        else:
            raise ValueError("unsupported timeline action")


class LocalTimelineWriteBridge:
    """Serialize confirmation use, store commit and revocation for one binding."""

    _MAX_CONFIRMATIONS = 64
    _TTL_SECONDS = 120

    def __init__(self, store: MemoryTimelineStore, *, principal, session, namespace, fact,
                 clock=monotonic):
        self._store = store
        self._binding = (principal, session, namespace, fact)
        self._clock = clock
        self._lock = Lock()
        self._revoked = False
        self._confirmations: dict[str, tuple[TimelineWrite, float]] = {}

    def _check(self, request):
        if (
            self._revoked
            or type(request) is not TimelineWrite
            or (request.principal, request.session, request.namespace, request.fact) != self._binding
        ):
            raise TimelineDenied("timeline confirmation unavailable")

    def _now(self):
        point = self._clock()
        if type(point) not in (int, float) or not math.isfinite(point):
            raise TimelineDenied("timeline confirmation unavailable")
        return point

    def confirm(self, request):
        """Record a confirmation explicitly obtained by trusted ingress."""
        with self._lock:
            self._check(request)
            now = self._now()
            self._confirmations = {
                token: entry for token, entry in self._confirmations.items() if now < entry[1]
            }
            if len(self._confirmations) >= self._MAX_CONFIRMATIONS:
                raise TimelineDenied("timeline confirmation unavailable")
            token = token_urlsafe(24)
            self._confirmations[token] = (request, now + self._TTL_SECONDS)
            return token

    def execute(self, token, request):
        with self._lock:
            self._check(request)
            entry = self._confirmations.get(token) if type(token) is str and len(token) == 32 else None
            if entry is None or entry[0] != request or self._now() >= entry[1]:
                raise TimelineDenied("timeline confirmation unavailable")
            if request.action == "forget":
                self._store.forget(request.namespace, request.fact)
                return None
            return self._store.append(
                request.namespace, request.fact, operation=request.operation,
                record_id=request.record_id, effective_at=request.effective_at,
                evidence_ref=request.evidence_ref, corrects=request.corrects,
            )

    def revoke(self):
        """Permanently close this binding; new authority needs a new bridge."""
        with self._lock:
            self._revoked = True
            self._confirmations.clear()
