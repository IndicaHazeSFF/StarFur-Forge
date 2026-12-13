"""M10 explicit remember transaction; disposable callers only.

Trusted Core supplies the enrolled session, authorization callback and pinned
store. No runtime ingress, command parser, real data path or model is attached.
"""

from dataclasses import dataclass, field
from hashlib import sha256
import json
import math
import re
from secrets import token_urlsafe
import sqlite3
from threading import Lock
from time import monotonic

from pipeline.memory_local_owner import EnrollmentSession, LocalOwnerIdentity, enrollment_session_current
from pipeline.memory_timeline_authority import TimelineWrite
from pipeline.memory_timeline_store import TimelineDenied


_REVISION = re.compile(r"[A-Za-z0-9_.:-]{1,96}")
_LIFETIME = 60


@dataclass(frozen=True)
class RememberRequest:
    owner: EnrollmentSession
    policy_revision: str
    write: TimelineWrite = field(repr=False)


def _valid(request):
    return (
        type(request) is RememberRequest and type(request.owner) is EnrollmentSession
        and type(request.owner.identity) is LocalOwnerIdentity
        and type(request.policy_revision) is str and _REVISION.fullmatch(request.policy_revision) is not None
        and type(request.write) is TimelineWrite and request.write.action == "append"
        and request.write.principal == request.owner.identity.account
        and request.write.session == request.owner.session
    )


def _effect(request):
    """The receipt survives a restart; the confirmation never does."""
    w = request.write
    return sha256(json.dumps(
        [w.namespace, w.fact, w.operation, w.action, w.record_id, w.effective_at.isoformat(), w.evidence_ref],
        ensure_ascii=True, separators=(",", ":"),
    ).encode("ascii")).hexdigest()


def _receipt_key(request):
    owner, w = request.owner.identity, request.write
    return (owner.platform, owner.account_namespace, owner.account, owner.installation,
            owner.store, w.namespace, w.fact, w.operation)


_COLUMNS = "platform, account_namespace, account, installation, store, namespace, fact, operation"


class DisposableRememberWriter:
    """Compose one already-designated timeline store with an expiring preview.

    `read_authority(db, request, action)` supplies current enrollment, OS
    attestation and policy admission under the borrowed transaction.
    `write` and `receipt` are distinct actions. No acknowledgement can cause
    an automatic second attempt.
    """

    def __init__(self, store, *, read_authority, clock=monotonic):
        self._store = store
        self._db = store._connection
        self._read_authority = read_authority
        self._clock = clock
        self._pending = None
        self._lock = Lock()

    def initialize_fixture_receipts(self):
        with self._store._transaction(write=True):
            self._db.execute(f"""CREATE TABLE fixture_remember_receipts (
                platform TEXT, account_namespace TEXT, account TEXT, installation TEXT,
                store TEXT, namespace TEXT, fact TEXT, operation TEXT,
                effect TEXT NOT NULL, evidence_id TEXT NOT NULL, PRIMARY KEY ({_COLUMNS})
            )""")

    def _allowed(self, request, action):
        enrollment, proof, allowed_revision = self._read_authority(self._db, request, action)
        return (type(allowed_revision) is str and allowed_revision == request.policy_revision
                and enrollment_session_current(request.owner, enrollment, proof))

    def _now(self):
        value = self._clock()
        if type(value) not in (int, float) or not math.isfinite(value):
            raise TimelineDenied("Fixture confirmation unavailable.")
        return value

    def preview(self, request):
        """Create one local pending preview; a new preview replaces the old one."""
        with self._lock:
            self._pending = None
            if not _valid(request):
                return None
            with self._store._transaction(write=False):
                if not self._allowed(request, "write"):
                    return None
            token = token_urlsafe(24)
            self._pending = (token, request, self._now() + _LIFETIME)
            return token

    def _existing(self, request):
        where = " AND ".join(f"{name} = ?" for name in _COLUMNS.split(", "))
        return self._db.execute(
            f"SELECT effect, evidence_id FROM fixture_remember_receipts WHERE {where}",
            _receipt_key(request),
        ).fetchone()

    def confirm(self, token, request):
        """Consume once, recheck, append and receipt in one transaction."""
        with self._lock:
            entry, self._pending = self._pending, None
            if (entry is None or type(token) is not str or token != entry[0] or not _valid(request)
                    or request != entry[1] or self._now() >= entry[2]):
                return "denied"
            try:
                with self._store._transaction(write=True):
                    if self._now() >= entry[2] or not self._allowed(request, "write"):
                        return "denied"
                    existing = self._existing(request)
                    effect = _effect(request)
                    if existing is not None:
                        return "already_committed" if existing[0] == effect else "conflict"
                    w = request.write
                    # Do not mint a new receipt for an orphaned or legacy effect.
                    if self._db.execute(
                        """SELECT 1 FROM memory_timeline_evidence_v1
                           WHERE namespace=? AND fact=? AND operation=?""",
                        (w.namespace, w.fact, w.operation),
                    ).fetchone() is not None:
                        return "conflict"
                    record = self._store._append_in_transaction(
                        w.namespace, w.fact, operation=w.operation, record_id=w.record_id,
                        effective_at=w.effective_at, evidence_ref=w.evidence_ref,
                    )
                    self._db.execute(
                        "INSERT INTO fixture_remember_receipts VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                        (*_receipt_key(request), effect, record.record_id),
                    )
            except TimelineDenied:
                return "denied"
            except sqlite3.Error as error:
                code = getattr(error, "sqlite_errorcode", 0)
                if code and (code & 255) in (sqlite3.SQLITE_BUSY, sqlite3.SQLITE_LOCKED):
                    return "busy"
                return "uncertain"
            return "committed"

    def read_receipt(self, request):
        """A separate, read-only policy decision; return no raw evidence."""
        if not _valid(request):
            return None
        with self._lock, self._store._transaction(write=False):
            if not self._allowed(request, "receipt"):
                return None
            row = self._existing(request)
            return row[1] if row is not None and row[0] == _effect(request) else None
