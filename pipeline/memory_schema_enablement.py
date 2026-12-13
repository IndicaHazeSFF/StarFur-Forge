"""Explicit M09 schema rehearsal, never an installed startup or migration caller."""

from contextlib import closing
from dataclasses import dataclass
import sqlite3

from pipeline.memory_legacy_binding_store import LegacyBindingTimelineStore
from pipeline.memory_local_owner import EnrollmentSession


@dataclass(frozen=True)
class SchemaEnableRequest:
    owner_session: EnrollmentSession
    policy_revision: str
    operation: str


def _create(store):
    store._initialize_in_transaction()
    store._initialize_bindings_in_transaction()


def _schema(connection):
    # Include extra triggers/indexes/views attached to the protected tables,
    # not just column names. Old non-timeline tables are outside this check.
    return tuple(connection.execute("""
        SELECT type, name, tbl_name, sql FROM main.sqlite_schema
        WHERE name GLOB 'memory_timeline_*' OR tbl_name GLOB 'memory_timeline_*'
        ORDER BY type, name LIMIT 33
    """).fetchall())


def _fixture_manifest():
    with closing(sqlite3.connect(":memory:")) as db:
        store = LegacyBindingTimelineStore(db, load_source=None, authorize=None, clock=None)
        with store._transaction(write=True):
            _create(store)
        return _schema(db)


def schema_readiness(connection):
    """Inspect an existing connection only; never acquire write access."""
    try:
        if any(row[1] not in ("main", "temp") for row in connection.execute("PRAGMA database_list")):
            return "unsupported"
        actual = _schema(connection)
        # Do not accept shadow names that could redirect unqualified DML.
        shadow = connection.execute("""
            SELECT 1 FROM temp.sqlite_schema
            WHERE name GLOB 'memory_timeline_*' OR tbl_name GLOB 'memory_timeline_*' LIMIT 1
        """).fetchone()
        if shadow is not None:
            return "unsupported"
        if not actual:
            return "disabled"
        return "ready" if tuple(map(tuple, actual)) == _fixture_manifest() else "unsupported"
    except sqlite3.Error:
        return "unsupported"


def enable_fixture_schema(store, request, *, confirmed, currently_eligible):
    """Use the trusted fixture's same-transaction principal/target/policy check.

    Exact confirmation here is not a wire credential. A production command,
    enrollment, verified store opener and confirmation lifecycle are not
    registered. Never call this at startup or on installed memory.
    """
    if (type(store) is not LegacyBindingTimelineStore or type(request) is not SchemaEnableRequest
            or type(confirmed) is not SchemaEnableRequest or request != confirmed
            or type(request.owner_session) is not EnrollmentSession
            or any(type(s) is not str or not 0 < len(s) <= 96 or not s.isprintable()
                   for s in (request.policy_revision, request.operation))):
        return "denied"
    db = store._connection
    with store._transaction(write=True):
        if schema_readiness(db) != "disabled" or currently_eligible(db, request) is not True:
            return "denied"
        _create(store)
        if schema_readiness(db) != "ready":
            raise RuntimeError("Fixture schema failed validation.")
    return "enabled"
