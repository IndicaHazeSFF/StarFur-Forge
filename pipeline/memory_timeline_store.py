"""Isolated timeline adapter. Not registered with Core startup or chat."""

from contextlib import contextmanager
from datetime import datetime
import re
import sqlite3
from typing import Callable

from pipeline.memory_timeline import MAX_TIMELINE_RECORDS, MemoryTimelineRecord, select_memory_at

_KEY = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.:-]{0,63}")


class TimelineDenied(PermissionError):
    """The operation is not permitted under current policy."""


def _key(value):
    if not isinstance(value, str) or _KEY.fullmatch(value) is None:
        raise ValueError("invalid timeline key")
    return value


class MemoryTimelineStore:
    """Borrows a dedicated SQLite connection and trusted Core policy/clock."""

    def __init__(self, connection: sqlite3.Connection, *,
                 authorize: Callable[[str, str, str], bool], clock: Callable[[], datetime]):
        self._connection = connection
        self._authorize = authorize
        self._clock = clock

    @contextmanager
    def _transaction(self, *, write):
        db = self._connection
        if db.in_transaction:
            raise RuntimeError("timeline adapter requires an idle connection")
        db.execute("BEGIN IMMEDIATE" if write else "BEGIN")
        try:
            yield
            db.execute("COMMIT")
        except BaseException:
            if db.in_transaction:
                db.execute("ROLLBACK")
            raise

    def initialize(self):
        """Explicit adapter setup; no caller does this during app startup."""
        with self._transaction(write=True):
            self._initialize_in_transaction()

    def _initialize_in_transaction(self):
        if not self._connection.in_transaction:
            raise RuntimeError("timeline schema requires an owned transaction")
        self._connection.execute("""
                CREATE TABLE IF NOT EXISTS memory_timeline_evidence_v1 (
                    namespace TEXT NOT NULL, fact TEXT NOT NULL, operation TEXT NOT NULL,
                    id TEXT NOT NULL, effective_at TEXT NOT NULL, learned_at TEXT NOT NULL,
                    corrects TEXT, evidence_ref TEXT NOT NULL,
                    PRIMARY KEY (namespace, fact, id), UNIQUE (namespace, fact, operation)
                )
        """)
        self._connection.execute("""
                CREATE TABLE IF NOT EXISTS memory_timeline_forgotten_v1 (
                    namespace TEXT NOT NULL, fact TEXT NOT NULL,
                    PRIMARY KEY (namespace, fact)
                )
        """)

    def _forgotten(self, scope):
        return self._connection.execute(
            "SELECT 1 FROM memory_timeline_forgotten_v1 WHERE namespace=? AND fact=?", scope,
        ).fetchone() is not None

    @staticmethod
    def _record(row):
        key, effective, learned, predecessor = row
        return MemoryTimelineRecord(key, datetime.fromisoformat(effective),
                                    datetime.fromisoformat(learned), predecessor)

    def _records(self, scope):
        return [
            self._record(row)
            for row in self._connection.execute("""
                SELECT id, effective_at, learned_at, corrects FROM memory_timeline_evidence_v1
                WHERE namespace=? AND fact=? LIMIT ?
            """, (*scope, MAX_TIMELINE_RECORDS + 1))
        ]

    def append(self, namespace, fact, *, operation, record_id, effective_at,
               evidence_ref, corrects=None):
        with self._transaction(write=True):
            return self._append_in_transaction(
                namespace, fact, operation=operation, record_id=record_id,
                effective_at=effective_at, evidence_ref=evidence_ref, corrects=corrects,
            )

    def _append_in_transaction(self, namespace, fact, *, operation, record_id, effective_at,
                               evidence_ref, corrects=None):
        if not self._connection.in_transaction:
            raise RuntimeError("timeline append requires an owned transaction")
        scope = (_key(namespace), _key(fact))
        _key(operation)
        if not isinstance(evidence_ref, str) or not 0 < len(evidence_ref) <= 256 or not evidence_ref.isprintable():
            raise ValueError("invalid approved evidence reference")
        if self._authorize("append", *scope) is not True or self._forgotten(scope):
            raise TimelineDenied("timeline append denied")
        existing = self._connection.execute("""
            SELECT id, effective_at, learned_at, corrects, evidence_ref FROM memory_timeline_evidence_v1
            WHERE namespace=? AND fact=? AND operation=?
        """, (*scope, operation)).fetchone()
        learned = datetime.fromisoformat(existing[2]) if existing else self._clock()
        record = MemoryTimelineRecord(record_id, effective_at, learned, corrects)
        if existing:
            if self._record(existing[:4]) != record or existing[4] != evidence_ref:
                raise ValueError("conflicting timeline operation replay")
            return record
        select_memory_at([*self._records(scope), record],
                         effective_as_of=record.effective_at, known_as_of=record.learned_at)
        self._connection.execute("""
            INSERT INTO memory_timeline_evidence_v1
            (namespace, fact, operation, id, effective_at, learned_at, corrects, evidence_ref)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (*scope, operation, record.record_id, record.effective_at.isoformat(),
              record.learned_at.isoformat(), record.corrects, evidence_ref))
        return record

    def select(self, namespace, fact, *, effective_as_of, known_as_of):
        scope = (_key(namespace), _key(fact))
        with self._transaction(write=False):
            return self._select_in_transaction(scope, effective_as_of=effective_as_of,
                                               known_as_of=known_as_of)

    def _select_in_transaction(self, scope, *, effective_as_of, known_as_of):
        if self._authorize("read", *scope) is not True or self._forgotten(scope):
            return None
        return select_memory_at(self._records(scope), effective_as_of=effective_as_of,
                                known_as_of=known_as_of)

    def forget(self, namespace, fact):
        scope = (_key(namespace), _key(fact))
        with self._transaction(write=True):
            self._forget_in_transaction(*scope)

    def _forget_in_transaction(self, namespace, fact):
        if not self._connection.in_transaction:
            raise RuntimeError("timeline forget requires an owned transaction")
        scope = (_key(namespace), _key(fact))
        if self._authorize("forget", *scope) is not True:
            raise TimelineDenied("timeline forget denied")
        self._connection.execute("""
            INSERT OR IGNORE INTO memory_timeline_forgotten_v1 (namespace, fact) VALUES (?, ?)
        """, scope)
