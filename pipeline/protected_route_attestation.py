"""R04 provider-neutral protected route admission.

Inputs are trusted observations from a future exact transport adapter. This
module opens no sockets, probes no service and cannot turn configuration flags
into evidence. Ordinary route selection remains separate.
"""

from dataclasses import dataclass
from hashlib import sha256
from ipaddress import ip_address
import json
import re

from pipeline.memory_recall_snapshot import PinnedRecallRoute


_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_./:-]{0,127}")
_SHA = re.compile(r"[a-f0-9]{64}")
_CONTROLS = frozenset({"context_cap", "output_cap", "deadline", "bounded_send",
                       "verified_stop", "bounded_residency", "structured_output"})
_REQUIRED = frozenset({"context_cap", "output_cap", "deadline", "bounded_send"})


@dataclass(frozen=True)
class ProtectedRouteExpectation:
    task: str
    provider: str
    adapter_instance: str
    model: str
    weights_digest: str
    host: str
    port: int
    revision: str
    controls: frozenset[str]
    # Context tokens, output tokens, total deadline ms, send deadline ms.
    limits: tuple[int, int, int, int]


@dataclass(frozen=True)
class ObservedProtectedRoute:
    exact_route: ProtectedRouteExpectation
    observed_peer: tuple[str, int]
    local_weights_verified: bool
    cloud_disabled: bool
    proxy_disabled: bool
    redirects_disabled: bool
    fallback_disabled: bool
    automatic_retry_disabled: bool
    enforced_controls: frozenset[str]


def _id(value):
    return type(value) is str and _ID.fullmatch(value) is not None


def _controls(value):
    return type(value) is frozenset and all(type(x) is str and x in _CONTROLS for x in value)


def _endpoint(host, port):
    if type(host) is not str or not 0 < len(host) <= 45 or "%" in host:
        return None
    if type(port) is not int or not 1 <= port <= 65535:
        return None
    try:
        address = ip_address(host)
    except ValueError:
        return None
    return (str(address), port) if address.is_loopback else None


def _expectation(value):
    return (
        type(value) is ProtectedRouteExpectation
        and all(_id(x) for x in (value.task, value.provider, value.adapter_instance, value.model, value.revision))
        and type(value.weights_digest) is str and _SHA.fullmatch(value.weights_digest) is not None
        and _endpoint(value.host, value.port) is not None
        and _controls(value.controls) and _REQUIRED <= value.controls
        and type(value.limits) is tuple and len(value.limits) == 4
        and all(type(v) is int and 0 < v <= cap
                for v, cap in zip(value.limits, (65536, 8192, 240000, 5000)))
        and value.limits[3] <= value.limits[2]
    )


def admit_protected_route(expected, observed):
    """Seal the exact route for M12/M06, or return unavailable without fallback."""
    if not _expectation(expected) or type(observed) is not ObservedProtectedRoute:
        return None
    if not _expectation(observed.exact_route) or observed.exact_route != expected:
        return None
    peer = observed.observed_peer
    endpoint = _endpoint(expected.host, expected.port)
    if type(peer) is not tuple or len(peer) != 2 or _endpoint(*peer) != endpoint:
        return None
    if not all(x is True for x in (
        observed.local_weights_verified, observed.cloud_disabled, observed.proxy_disabled,
        observed.redirects_disabled, observed.fallback_disabled, observed.automatic_retry_disabled,
    )) or not _controls(observed.enforced_controls) or not expected.controls <= observed.enforced_controls:
        return None
    identity = [
        expected.task, expected.provider, expected.adapter_instance, expected.model,
        expected.weights_digest, endpoint, expected.revision, expected.limits, sorted(expected.controls),
        sorted(observed.enforced_controls),
    ]
    revision = sha256(json.dumps(identity, separators=(",", ":")).encode("ascii")).hexdigest()
    return PinnedRecallRoute(expected.provider, expected.model, revision, True, True, True)
