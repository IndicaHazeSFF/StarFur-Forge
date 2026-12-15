"""Disposable M06 ordering prototype; not registered to any runtime.

All workers must use the same gate database, and the trusted callbacks must
perform the actual bounded emission while the gate is held. A queue/SDK ACK
that can send later is not emission. No provider, deadline enforcement or
OS/store attestation is implemented here.
"""

from contextlib import closing, contextmanager
from dataclasses import dataclass, field
from hashlib import sha256
import re
import sqlite3


_KEY = re.compile(r"[a-zA-Z0-9][a-zA-Z0-9_.:-]{0,95}")
_DIGEST = re.compile(r"[a-f0-9]{64}")
_MAX_BODY = 8192


@dataclass(frozen=True)
class Disclosure:
    request_id: str
    scope: str
    revision: int
    route: str
    body_digest: str = field(repr=False)
    audience: str = field(repr=False)


def _key(value):
    return type(value) is str and _KEY.fullmatch(value) is not None


def _digest(value):
    return type(value) is str and _DIGEST.fullmatch(value) is not None


def _valid(request):
    return (
        type(request) is Disclosure
        and all(_key(v) for v in (request.request_id, request.scope, request.route))
        and type(request.revision) is int and 0 < request.revision < (1 << 63) - 1
        and _digest(request.body_digest) and _digest(request.audience)
    )


class DisposableDisclosureGate:
    def __init__(self, connect, *, current_audience):
        self._connect = connect
        self._current_audience = current_audience

    @contextmanager
    def _locked(self):
        with closing(self._connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            yield db

    def initialize_fixture(self, scope, route, *, audience):
        """Explicit initialization for a fresh disposable database only."""
        if not _key(scope) or not _key(route) or not _digest(audience):
            raise ValueError("invalid fixture scope, route or audience")
        with self._locked() as db:
            db.execute("CREATE TABLE policy (scope TEXT, revision INTEGER, route TEXT, active INTEGER, audience TEXT NOT NULL)")
            db.execute("INSERT INTO policy VALUES (?, 1, ?, 1, ?)", (scope, route, audience))
            db.execute("""CREATE TABLE receipt (
                id TEXT PRIMARY KEY, scope TEXT, revision INTEGER, route TEXT, digest TEXT,
                audience TEXT NOT NULL, sent INTEGER NOT NULL, release_claimed INTEGER NOT NULL
            )""")

    def _current(self, db, request):
        # Trusted current observation, never copied from the pending request.
        # All changes to the audience must be serialized by the same gate.
        observed = self._current_audience()
        if not _digest(observed) or observed != request.audience:
            return False
        return db.execute("SELECT scope, revision, route, active, audience FROM policy").fetchmany(2) == [
            (request.scope, request.revision, request.route, 1, request.audience),
        ]

    @staticmethod
    def _bound_receipt(db, request):
        return db.execute(
            """SELECT sent, release_claimed FROM receipt WHERE id=? AND scope=?
               AND revision=? AND route=? AND digest=? AND audience=?""",
            (request.request_id, request.scope, request.revision, request.route,
             request.body_digest, request.audience),
        ).fetchone()

    def revoke(self, *, scope, revision):
        """Accept only the exact current scope/revision supplied by trusted Core."""
        if not _key(scope) or type(revision) is not int or not 0 < revision < (1 << 63) - 1:
            return False
        try:
            with self._locked() as db:
                return db.execute(
                    """UPDATE policy SET active=0, revision=revision+1
                       WHERE scope=? AND revision=? AND active=1""", (scope, revision),
                ).rowcount == 1
        except sqlite3.Error:
            return False

    def replace_route(self, *, scope, revision, route):
        """Advance the fixture policy revision even for the same route name."""
        if (not _key(scope) or not _key(route) or type(revision) is not int
                or not 0 < revision < (1 << 63) - 1):
            return False
        try:
            with self._locked() as db:
                return db.execute(
                    """UPDATE policy SET route=?, revision=revision+1
                       WHERE scope=? AND revision=? AND active=1""", (route, scope, revision),
                ).rowcount == 1
        except sqlite3.Error:
            return False

    def send(self, request, body, emit):
        """Reserve once, recheck under the gate, and call the exact bounded sender.

        emit must not wait for inference or enqueue later work. True is explicit
        completion of emission; false/error is uncertain. The reservation is
        committed first, so crashes cannot turn uncertain delivery into a retry.
        """
        if (
            not _valid(request) or type(body) is not bytes or not 0 < len(body) <= _MAX_BODY
            or sha256(body).hexdigest() != request.body_digest
        ):
            return "denied"
        attempted = False
        try:
            with self._locked() as db:
                if not self._current(db, request):
                    return "denied"
                db.execute(
                    "INSERT INTO receipt VALUES (?, ?, ?, ?, ?, ?, 0, 0)",
                    (request.request_id, request.scope, request.revision, request.route,
                     request.body_digest, request.audience),
                )
            with self._locked() as db:
                if not self._current(db, request) or self._bound_receipt(db, request) != (0, 0):
                    return "denied"
                attempted = True
                if emit(request, body) is not True:
                    return "unknown"
                db.execute("UPDATE receipt SET sent=1 WHERE id=?", (request.request_id,))
            return "sent"
        except (Exception, KeyboardInterrupt):
            return "unknown" if attempted else "denied"

    def release(self, request, complete_reply, publish):
        """Once-only actual publication of a complete reply under a fresh gate.

        The reply validator and its authenticated association with the request
        belong to the future trusted caller. No buffered body leaves this API.
        """
        if (not _valid(request) or type(complete_reply) is not bytes
                or not 0 < len(complete_reply) <= _MAX_BODY):
            return "denied"
        attempted = False
        try:
            with self._locked() as db:
                if not self._current(db, request) or self._bound_receipt(db, request) != (1, 0):
                    return "denied"
                db.execute("UPDATE receipt SET release_claimed=1 WHERE id=?", (request.request_id,))
            with self._locked() as db:
                if not self._current(db, request) or self._bound_receipt(db, request) != (1, 1):
                    return "denied"
                attempted = True
                if publish(request, complete_reply) is not True:
                    return "unknown"
            return "released"
        except (Exception, KeyboardInterrupt):
            return "unknown" if attempted else "denied"
