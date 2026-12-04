"""Synthetic pairing seam; no HTTP ingress or authentication implementation."""

from dataclasses import dataclass
import math
from secrets import compare_digest, token_urlsafe
from threading import Lock
from time import monotonic

from pipeline.memory_timeline_authority import LocalTimelineWriteBridge, TimelineWrite
from pipeline.memory_timeline_store import TimelineDenied


@dataclass(frozen=True)
class PairedMemoryPreview:
    ticket: str
    request: TimelineWrite


def _matches(value, expected):
    return (
        type(value) is str and type(expected) is str
        and len(value) == 32 and value.isascii() and compare_digest(value, expected)
    )


class SyntheticMemoryReviewPairing:
    """One appointment, one client instance, one exact operation.

    A trusted test harness supplies server-owned client identity, not browser
    labels. The bridge is exclusively owned by this seam. The lock covers
    redemption, confirmation, revocation, and the underlying commit. No
    credentials are persisted and no process/transport security is implied.
    """

    def __init__(self, bridge: LocalTimelineWriteBridge, request: TimelineWrite, *, clock=monotonic):
        self._bridge = bridge
        self._request = request
        self._clock = clock
        self._lock = Lock()
        self._closed = False
        self._code = None
        self._client = None
        self._capability = None
        self._pending = None
        self._deadline = 0

    def _now(self):
        value = self._clock()
        if type(value) not in (int, float) or not math.isfinite(value):
            raise TimelineDenied("memory review unavailable")
        return value

    def issue(self):
        """Trusted-local initiation only; a code is not a write permission."""
        with self._lock:
            if self._closed or self._code is not None or self._capability is not None:
                raise TimelineDenied("memory review unavailable")
            self._deadline = self._now() + 60
            self._code = token_urlsafe(24)
            return self._code

    def pair(self, code, *, client_instance):
        """Consume a pairing code for the supplied trusted client instance."""
        with self._lock:
            if (self._closed or self._now() >= self._deadline
                    or type(client_instance) is not str or not 0 < len(client_instance) <= 64
                    or not _matches(code, self._code)):
                raise TimelineDenied("memory review unavailable")
            self._code = None
            self._client = client_instance
            self._capability = token_urlsafe(24)
            return self._capability

    def _require_pair(self, capability, client_instance):
        if (self._closed or self._now() >= self._deadline
                or type(client_instance) is not str or client_instance != self._client
                or not _matches(capability, self._capability)):
            raise TimelineDenied("memory review unavailable")

    def preview(self, capability, *, client_instance):
        """Return a preview without issuing an underlying write confirmation."""
        with self._lock:
            self._require_pair(capability, client_instance)
            self._pending = PairedMemoryPreview(token_urlsafe(24), self._request)
            return self._pending

    def apply(self, capability, ticket, request, *, client_instance):
        """Separate explicit confirmation, accepted at most once."""
        with self._lock:
            self._require_pair(capability, client_instance)
            if (self._pending is None or type(request) is not TimelineWrite
                    or request != self._pending.request or not _matches(ticket, self._pending.ticket)):
                raise TimelineDenied("memory review unavailable")
            self._pending = None
            self._closed = True
            self._capability = None
            self._client = None
            try:
                confirmation = self._bridge.confirm(self._request)
                return self._bridge.execute(confirmation, self._request)
            finally:
                self._bridge.revoke()

    def revoke(self):
        with self._lock:
            self._closed = True
            self._code = self._capability = self._client = self._pending = None
            self._bridge.revoke()
