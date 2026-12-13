"""M11 reconciliation of current withdrawals onto an isolated restored fixture."""

from dataclasses import dataclass
from pathlib import Path
import sqlite3

from pipeline.memory_local_owner import LocalOwnerIdentity
from pipeline.memory_timeline_store import MemoryTimelineStore, _key


_LIMIT = 512


@dataclass(frozen=True)
class RestoreBinding:
    identity: LocalOwnerIdentity
    operation: str


def reconcile_fixture_withdrawals(authority, restored, *, binding, attest_current):
    """Overlay all current tombstones before any prospective use of the copy.

    Both stores are trusted disposable inputs. The caller must attest the
    exact source/target/binding while the current authority is locked. Holding
    this short fixture transaction is not a production activation or proof
    that the copied file remains current after the lock is released.
    """
    if (
        type(authority) is not MemoryTimelineStore or type(restored) is not MemoryTimelineStore
        or authority is restored or type(binding) is not RestoreBinding
        or type(binding.identity) is not LocalOwnerIdentity
    ):
        return "diagnostic_only"
    current_db, copy_db = authority._connection, restored._connection
    if current_db is copy_db:
        return "diagnostic_only"
    try:
        _key(binding.operation)
        source_path = current_db.execute("PRAGMA database_list").fetchone()[2]
        target_path = copy_db.execute("PRAGMA database_list").fetchone()[2]
        # These fixtures are explicitly file-backed; a second connection to
        # the same store is not a restore target.
        if (not source_path or not target_path
                or Path(source_path).samefile(target_path)):
            return "diagnostic_only"
        with authority._transaction(write=True):
            if attest_current(current_db, copy_db, binding) is not True:
                return "diagnostic_only"
            rows = current_db.execute("""
                SELECT namespace, fact FROM memory_timeline_forgotten_v1
                ORDER BY namespace, fact LIMIT ?
            """, (_LIMIT + 1,)).fetchall()
            if len(rows) > _LIMIT:
                return "diagnostic_only"
            with restored._transaction(write=True):
                for namespace, fact in rows:
                    restored._forget_in_transaction(namespace, fact)
        return "reconciled_fixture"
    except (OSError, sqlite3.Error, ValueError, PermissionError):
        return "diagnostic_only"
