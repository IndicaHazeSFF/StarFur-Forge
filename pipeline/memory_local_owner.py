"""Provider-free v1 local-owner enrollment contract.

Objects here are supplied by trusted Core adapters, not deserialized client
credentials. This module does not prove OS identity, write enrollment, decide
timeline policy, register ingress or grant permission to open a store.
"""

from dataclasses import dataclass
from hashlib import sha256
import json
import re


_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.:-]{0,95}")
_MAX_REVISION = (1 << 63) - 1


@dataclass(frozen=True)
class LocalOwnerIdentity:
    # The platform identity comes from OS/kernel evidence in a future adapter.
    platform: str
    account_namespace: str
    account: str
    installation: str
    store: str


@dataclass(frozen=True)
class OwnerEnrollment:
    identity: LocalOwnerIdentity
    revision: int
    active: bool


@dataclass(frozen=True)
class LocalOwnerAttestation:
    identity: LocalOwnerIdentity
    session: str
    ingress: str
    ordinary_chat: bool
    # Result of platform verification, not command-line or JSON flags.
    os_owner_verified: bool
    # Fresh single-action confirmation from the trusted local operator path.
    confirmed_action: str | None = None


@dataclass(frozen=True)
class EnrollmentSession:
    identity: LocalOwnerIdentity
    enrollment_revision: int
    session: str


def _id(value):
    return type(value) is str and _ID.fullmatch(value) is not None


def _identity(value):
    return (
        type(value) is LocalOwnerIdentity and type(value.platform) is str
        and value.platform in ("windows", "wsl")
        and all(_id(x) for x in (
            value.account_namespace, value.account, value.installation, value.store,
        ))
    )


def _attested(proof):
    return (
        type(proof) is LocalOwnerAttestation and _identity(proof.identity)
        and _id(proof.session) and type(proof.ingress) is str
        and proof.ingress == "local_terminal"
        and proof.ordinary_chat is True and proof.os_owner_verified is True
    )


def _valid_enrollment(current):
    return (
        type(current) is OwnerEnrollment and _identity(current.identity)
        and type(current.revision) is int and 0 < current.revision <= _MAX_REVISION
        and type(current.active) is bool
        and (not current.active or current.revision < _MAX_REVISION)
    )


def _confirmed(proof, action):
    return _attested(proof) and type(proof.confirmed_action) is str and proof.confirmed_action == action


def propose_enrollment_change(current, proof, *, action):
    """Return a proposed exact successor; no mutation or replay protection here.

    A future writer must consume a fresh confirmation and compare-and-swap
    against the actual current revision. Revoked tombstones are retained so
    re-enrollment never restores a prior session's authority.
    """
    if type(action) is not str or action not in ("enroll", "revoke") or not _confirmed(proof, action):
        return None
    if current is None:
        return OwnerEnrollment(proof.identity, 1, True) if action == "enroll" else None
    if (
        not _valid_enrollment(current) or current.identity != proof.identity
        or current.revision == _MAX_REVISION or current.active == (action == "enroll")
        or (action == "enroll" and current.revision == _MAX_REVISION - 1)
    ):
        return None
    return OwnerEnrollment(current.identity, current.revision + 1, action == "enroll")


def begin_enrollment_session(current, proof):
    """Attach fresh explicit opt-in to the exact active enrollment and session."""
    if not _confirmed(proof, "enable_session") or not _valid_enrollment(current):
        return None
    if current.active is not True or proof.identity != current.identity:
        return None
    return EnrollmentSession(current.identity, current.revision, proof.session)


def enrollment_session_current(bound, current, proof):
    """Check current local-owner scope; not sufficient to authorize recall."""
    return (
        type(bound) is EnrollmentSession and _identity(bound.identity)
        and type(bound.enrollment_revision) is int and _id(bound.session)
        and _valid_enrollment(current) and current.active is True and _attested(proof)
        and bound.identity == current.identity == proof.identity
        and bound.enrollment_revision == current.revision and bound.session == proof.session
    )


def recall_audience_key(bound, current, proof, *, persona, selection):
    """Bind an attested session to one Core selection, not a client credential.

    The selection must be freshly issued even when returning to a persona.
    A caller still needs independent current policy, scope and route checks.
    """
    if not (enrollment_session_current(bound, current, proof)
            and _id(persona) and _id(selection)):
        return None
    owner = bound.identity
    parts = (
        "historical-recall:v1", owner.platform, owner.account_namespace, owner.account,
        owner.installation, owner.store, bound.enrollment_revision, bound.session,
        persona, selection,
    )
    return sha256(json.dumps(parts, separators=(",", ":")).encode("ascii")).hexdigest()
