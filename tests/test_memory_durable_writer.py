"""Disposable SQLite ordering proofs, not installed storage or authentication."""

from contextlib import closing
from dataclasses import dataclass, replace
from datetime import datetime, timedelta, timezone
from multiprocessing import get_context
import os
from pathlib import Path
import platform
from secrets import token_hex
import sqlite3
import stat
import tempfile
import unittest
from unittest.mock import Mock

from pipeline.memory_timeline_authority import TimelineWrite
from pipeline.memory_timeline_store import MemoryTimelineStore, TimelineDenied


class FixtureAuthority:
    def __init__(self, connection, *, session, clock):
        self.db = connection
        self.session = session
        self.pending = None
        self.store = MemoryTimelineStore(connection, authorize=self.allowed, clock=clock)

    def policy(self, namespace, fact):
        return self.db.execute(
            "SELECT enabled, revision FROM fixture_policy WHERE namespace=? AND fact=?",
            (namespace, fact),
        ).fetchone()

    def allowed(self, action, namespace, fact):
        policy = self.policy(namespace, fact)
        return policy is not None and policy[0] == 1

    def confirm(self, request):
        if request.session != self.session or request.principal != "fixture-operator":
            raise TimelineDenied("fixture write unavailable")
        policy = self.policy(request.namespace, request.fact)
        if policy is None or policy[0] != 1:
            raise TimelineDenied("fixture write unavailable")
        self.pending = (request, policy)

    def execute(self, request, *, while_locked=None):
        pending, self.pending = self.pending, None
        if pending is None or pending[0] != request:
            raise TimelineDenied("fixture write unavailable")
        with self.store._transaction(write=True):
            scope = request.namespace, request.fact
            if self.policy(*scope) != pending[1]:
                raise TimelineDenied("fixture write unavailable")
            record = self.store._append_in_transaction(
                *scope, operation=request.operation, record_id=request.record_id,
                effective_at=request.effective_at, evidence_ref=request.evidence_ref,
            )
            if while_locked is not None:
                while_locked()
            return record


class DurableWriterFixtureTests(unittest.TestCase):
    def setUp(self):
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.path = root / "starfur-timeline-only-fixture.sqlite"
        self.a = self.enterContext(closing(self.connect()))
        self.b = self.enterContext(closing(self.connect()))
        self.at = datetime(2042, 1, 1, tzinfo=timezone.utc)
        self.owner = self.authority(self.a, "fixture-cli-1")
        self.owner.store.initialize()
        self.a.executescript("""
            CREATE TABLE fixture_policy (
                namespace TEXT NOT NULL, fact TEXT NOT NULL, enabled INTEGER NOT NULL,
                revision INTEGER NOT NULL, PRIMARY KEY (namespace, fact)
            );
            INSERT INTO fixture_policy VALUES ('project:starfur', 'hatch-review', 1, 1);
        """)
        self.request = TimelineWrite(
            "fixture-operator", "fixture-cli-1", "project:starfur", "hatch-review",
            "link-001", "append", "E1", self.at, "fixture:starfur-reviewed-hatch",
        )

    def connect(self):
        return sqlite3.connect(self.path, timeout=0, isolation_level=None)

    def authority(self, connection, session):
        return FixtureAuthority(connection, session=session, clock=lambda: self.at)

    def set_access(self, enabled):
        self.b.execute("BEGIN IMMEDIATE")
        try:
            self.b.execute(
                "UPDATE fixture_policy SET enabled=?, revision=revision+1 WHERE namespace=? AND fact=?",
                (enabled, self.request.namespace, self.request.fact),
            )
            self.b.execute("COMMIT")
        except BaseException:
            self.b.execute("ROLLBACK")
            raise

    def count(self):
        return self.b.execute("SELECT count(*) FROM memory_timeline_evidence_v1").fetchone()[0]

    def test_revoke_then_restore_still_invalidates_old_confirmation(self):
        self.owner.confirm(self.request)
        self.set_access(False)
        self.set_access(True)
        with self.assertRaises(TimelineDenied):
            self.owner.execute(self.request)
        self.assertEqual(self.count(), 0)

    def test_commit_wins_once_then_revocation_denies_receipt_and_read(self):
        self.owner.confirm(self.request)

        def revoke_while_writing():
            with self.assertRaises(sqlite3.OperationalError) as busy:
                self.set_access(False)
            self.assertEqual(busy.exception.sqlite_errorcode, sqlite3.SQLITE_BUSY)

        self.owner.execute(self.request, while_locked=revoke_while_writing)
        self.owner.confirm(self.request)
        self.set_access(False)
        with self.assertRaises(TimelineDenied):
            self.owner.execute(self.request)
        self.assertEqual(self.count(), 1)
        self.assertIsNone(self.owner.store.select(
            self.request.namespace, self.request.fact, effective_as_of=self.at, known_as_of=self.at,
        ))

    def test_busy_attempt_does_not_retry_or_leave_a_confirmation(self):
        self.owner.confirm(self.request)
        self.b.execute("BEGIN IMMEDIATE")
        try:
            with self.assertRaises(sqlite3.OperationalError) as busy:
                self.owner.execute(self.request)
            self.assertEqual(busy.exception.sqlite_errorcode, sqlite3.SQLITE_BUSY)
        finally:
            self.b.execute("ROLLBACK")
        with self.assertRaises(TimelineDenied):
            self.owner.execute(self.request)
        self.assertEqual(self.count(), 0)

    def test_reopen_cannot_restore_confirmation_or_replace_operation_evidence(self):
        self.owner.confirm(self.request)
        committed = self.owner.execute(self.request)
        with closing(self.connect()) as connection:
            reopened = self.authority(connection, "fixture-cli-2")
            with self.assertRaises(TimelineDenied):
                reopened.execute(self.request)
            with self.assertRaises(TimelineDenied):
                reopened.confirm(self.request)
            new_confirmation = replace(self.request, session="fixture-cli-2")
            reopened.confirm(new_confirmation)
            self.assertEqual(reopened.execute(new_confirmation), committed)
            tampered = replace(new_confirmation, evidence_ref="fixture:changed")
            reopened.confirm(tampered)
            with self.assertRaisesRegex(ValueError, "conflicting"):
                reopened.execute(tampered)
        self.assertEqual(self.count(), 1)


_FIXTURE_DB = "starfur-timeline-only-fixture.sqlite"


def _fixture_worker(channel, root, identity, writer, lose_reply):
    """Only the test harness supplies a directory, role and private channel."""
    with channel:
        root = Path(root)
        metadata = root.lstat()
        path = root / _FIXTURE_DB
        if (
            root.resolve(strict=True) != root
            or not stat.S_ISDIR(metadata.st_mode)
            or (metadata.st_dev, metadata.st_ino) != identity
            or set(root.iterdir()) != {path}
            or not stat.S_ISREG(path.lstat().st_mode)
            or path.lstat().st_nlink != 1
        ):
            channel.send_bytes(b"storage_denied")
            return
        with closing(sqlite3.connect(path.as_uri() + "?mode=rw", uri=True,
                                     timeout=0, isolation_level=None)) as db:
            now = datetime(2042, 1, 1, tzinfo=timezone.utc)
            session = token_hex(16)
            request = TimelineWrite(
                "fixture-operator", session, "project:starfur", "hatch-review",
                "link-001", "append", "E1", now, "fixture:starfur-reviewed-hatch",
            )
            authority = FixtureAuthority(db, session=session, clock=lambda: now)
            ticket = None
            channel.send_bytes(b"ready")
            while True:
                command = channel.recv_bytes(80).decode("ascii")
                if command == "stop":
                    return
                status = "denied"
                try:
                    if writer and command == "confirm":
                        ticket = None
                        authority.confirm(request)
                        ticket = token_hex(16)
                        status = ticket
                    elif writer and ticket is not None and command == "run " + ticket:
                        ticket = None
                        authority.execute(request)
                        if lose_reply:
                            # The test-owned worker exits after SQLite commits
                            # but before any result reaches its caller.
                            os._exit(27)
                        status = "committed"
                    elif not writer and command in {"revoke", "allow"}:
                        db.execute(
                            "UPDATE fixture_policy SET enabled=?, revision=revision+1 "
                            "WHERE namespace=? AND fact=?",
                            (int(command == "allow"), request.namespace, request.fact),
                        )
                        status = "changed"
                    elif not writer and command == "lock":
                        db.execute("BEGIN IMMEDIATE")
                        status = "locked"
                    elif not writer and command == "unlock":
                        db.execute("ROLLBACK")
                        status = "unlocked"
                except TimelineDenied:
                    pass
                except sqlite3.OperationalError as error:
                    if error.sqlite_errorcode != sqlite3.SQLITE_BUSY:
                        raise
                    status = "busy"
                channel.send_bytes(status.encode("ascii"))


class DurableWriterProcessTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        metadata = self.root.stat()
        self.identity = (metadata.st_dev, metadata.st_ino)
        self.path = self.root / _FIXTURE_DB
        with closing(sqlite3.connect(self.path, isolation_level=None)) as db:
            MemoryTimelineStore(
                db, authorize=lambda *_: False,
                clock=lambda: datetime(2042, 1, 1, tzinfo=timezone.utc),
            ).initialize()
            db.executescript("""
                CREATE TABLE fixture_policy (namespace TEXT, fact TEXT, enabled INTEGER, revision INTEGER);
                INSERT INTO fixture_policy VALUES ('project:starfur', 'hatch-review', 1, 1);
            """)

    def receive(self, channel):
        self.assertTrue(channel.poll(5), "fixture worker did not respond")
        return channel.recv_bytes(80).decode("ascii")

    def start(self, writer, expected="ready", *, lose_reply=False):
        context = get_context("spawn")
        parent, child = context.Pipe()
        process = context.Process(
            target=_fixture_worker, args=(child, self.root, self.identity, writer, lose_reply),
        )
        with child:
            process.start()
        self.addCleanup(self.cleanup_worker, parent, process)
        self.assertEqual(self.receive(parent), expected)
        return parent, process

    @staticmethod
    def cleanup_worker(channel, process):
        channel.close()
        if process.is_alive():
            process.terminate()
        process.join(5)
        if process.is_alive():
            process.kill()
            process.join(5)
        process.close()

    def send(self, worker, command):
        channel, _ = worker
        channel.send_bytes(command.encode("ascii"))
        return self.receive(channel)

    def stop(self, worker):
        channel, process = worker
        channel.send_bytes(b"stop")
        process.join(5)
        self.assertEqual(process.exitcode, 0)

    def test_process_owner_revocation_contention_and_restart(self):
        writer = self.start(True)
        peer = self.start(False)
        ticket = self.send(writer, "confirm")
        self.assertRegex(ticket, r"^[0-9a-f]{32}$")
        self.assertEqual(self.send(peer, "confirm"), "denied")
        self.assertEqual(self.send(peer, "run " + ticket), "denied")
        self.assertEqual(self.send(peer, "revoke"), "changed")
        self.assertEqual(self.send(peer, "allow"), "changed")
        self.assertEqual(self.send(writer, "run " + ticket), "denied")
        ticket = self.send(writer, "confirm")
        self.assertEqual(self.send(peer, "lock"), "locked")
        self.assertEqual(self.send(writer, "run " + ticket), "busy")
        self.assertEqual(self.send(peer, "unlock"), "unlocked")
        self.assertEqual(self.send(writer, "run " + ticket), "denied")
        old = self.send(writer, "confirm")
        self.stop(writer)
        writer = self.start(True)
        self.assertEqual(self.send(writer, "run " + old), "denied")
        current = self.send(writer, "confirm")
        self.assertNotEqual(current, old)
        self.assertEqual(self.send(writer, "run " + current), "committed")
        self.assertEqual(self.send(peer, "revoke"), "changed")
        self.assertEqual(self.send(writer, "confirm"), "denied")
        self.stop(writer)
        self.stop(peer)
        with closing(sqlite3.connect(self.path.as_uri() + "?mode=ro", uri=True)) as db:
            self.assertEqual(db.execute("SELECT count(*) FROM memory_timeline_evidence_v1").fetchone(), (1,))

    def fixture_receipt(self, *, status_authorized, operation):
        """Fixture-only status read; it never calls a writer or shows raw evidence."""
        if status_authorized is not True:
            return None
        with closing(sqlite3.connect(self.path.as_uri() + "?mode=ro", uri=True)) as db:
            row = db.execute("""
                SELECT e.id FROM memory_timeline_evidence_v1 e
                JOIN fixture_policy p USING (namespace, fact)
                WHERE e.namespace = 'project:starfur' AND e.fact = 'hatch-review'
                  AND p.enabled = 1 AND e.operation = ?
                  AND NOT EXISTS (
                      SELECT 1 FROM memory_timeline_forgotten_v1 f
                      WHERE f.namespace = e.namespace AND f.fact = e.fact
                  )
            """, (operation,)).fetchone()
            return row[0] if row else None

    def test_lost_post_commit_reply_reconciles_without_resubmission(self):
        writer = self.start(True, lose_reply=True)
        ticket = self.send(writer, "confirm")
        self.assertRegex(ticket, r"^[0-9a-f]{32}$")
        channel, process = writer
        channel.send_bytes(("run " + ticket).encode("ascii"))
        with self.assertRaises(EOFError):
            self.receive(channel)
        process.join(5)
        self.assertEqual(process.exitcode, 27)
        self.assertIsNone(self.fixture_receipt(status_authorized=False, operation="link-001"))
        self.assertIsNone(self.fixture_receipt(status_authorized=True, operation="other"))
        self.assertEqual(self.fixture_receipt(status_authorized=True, operation="link-001"), "E1")

        peer = self.start(False)
        self.assertEqual(self.send(peer, "revoke"), "changed")
        self.assertIsNone(self.fixture_receipt(status_authorized=True, operation="link-001"))
        self.stop(peer)
        with closing(sqlite3.connect(self.path.as_uri() + "?mode=ro", uri=True)) as db:
            self.assertEqual(db.execute(
                "SELECT count(*) FROM memory_timeline_evidence_v1",
            ).fetchone(), (1,))

    def test_unexpected_storage_is_refused_before_open(self):
        unexpected = self.root / "unexpected.sqlite"
        unexpected.write_bytes(b"not the fixture")
        _, process = self.start(True, expected="storage_denied")
        process.join(5)
        self.assertEqual(process.exitcode, 0)
        self.assertEqual(unexpected.read_bytes(), b"not the fixture")


@dataclass(frozen=True)
class _FixtureEnrollment:
    owner: tuple[str, str, str]  # platform, installation, account
    store: tuple[str, str]  # installation, store identity
    schema: int


def _fixture_admit(enrollment, *, ingress, enabled, interactive, read_identity,
                   inspect_store, open_writer, fresh_until, now):
    """Synthetic readiness ordering only; no platform proof or storage opener."""
    if (
        enrollment is None or enabled is not True or interactive is not True
        or ingress != "dedicated-local-cli" or now >= fresh_until
    ):
        raise TimelineDenied("fixture writer unavailable")
    if read_identity() != enrollment.owner:
        raise TimelineDenied("fixture writer unavailable")
    if inspect_store() != (enrollment.store, enrollment.schema):
        raise TimelineDenied("fixture writer unavailable")
    return open_writer(enrollment.store)


class DurableWriterAdmissionTests(unittest.TestCase):
    def setUp(self):
        self.enrollment = _FixtureEnrollment(
            ("fixture-wsl", "forge-installation", "1000"),
            ("forge-installation", "hatch-review-fixture"), 1,
        )
        self.identity = Mock(return_value=self.enrollment.owner)
        self.inspect = Mock(return_value=(self.enrollment.store, 1))
        self.open_writer = Mock()
        self.inputs = dict(
            enrollment=self.enrollment, ingress="dedicated-local-cli", enabled=True,
            interactive=True, read_identity=self.identity, inspect_store=self.inspect,
            open_writer=self.open_writer, fresh_until=120, now=119,
        )

    def admit(self, **changes):
        return _fixture_admit(**(self.inputs | changes))

    def test_ineligible_entry_and_expired_session_do_not_even_inspect(self):
        for changes in (
            {"enrollment": None}, {"enabled": False}, {"interactive": False},
            {"ingress": "assistant-chat"}, {"ingress": "shared-api"},
            {"ingress": "dashboard"}, {"ingress": "model"}, {"now": 120},
        ):
            with self.subTest(changes=changes), self.assertRaises(TimelineDenied):
                self.admit(**changes)
        self.identity.assert_not_called()
        self.inspect.assert_not_called()
        self.open_writer.assert_not_called()

    def test_account_or_installation_mismatch_never_probes_storage(self):
        for identity in (
            None, ("fixture-wsl", "forge-installation", "1001"),
            ("fixture-wsl", "other-installation", "1000"),
            ("fixture-windows", "forge-installation", "1000"),
        ):
            self.identity.return_value = identity
            with self.subTest(identity=identity), self.assertRaises(TimelineDenied):
                self.admit()
        self.inspect.assert_not_called()
        self.open_writer.assert_not_called()

    def test_replaced_store_and_unknown_schema_never_open_writer(self):
        for probe in (
            None, (("forge-installation", "replacement"), 1),
            (("other-installation", "hatch-review-fixture"), 1),
            (self.enrollment.store, 0), (self.enrollment.store, 2),
        ):
            self.inspect.return_value = probe
            with self.subTest(probe=probe), self.assertRaises(TimelineDenied):
                self.admit()
        self.open_writer.assert_not_called()

    def test_exact_match_reaches_only_the_injected_writer_spy(self):
        self.assertIs(self.admit(), self.open_writer.return_value)
        self.open_writer.assert_called_once_with(self.enrollment.store)


@unittest.skipUnless(
    platform.system() == "Linux" and "microsoft" in platform.release().lower(),
    "disposable WSL account and store readiness only",
)
class DurableWriterWslReadinessTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.path = self.root / _FIXTURE_DB
        with closing(sqlite3.connect(self.path)) as db:
            db.execute("PRAGMA user_version = 1")
        info = self.path.lstat()
        self.identity = (info.st_dev, info.st_ino)
        self.enrollment = _FixtureEnrollment(
            ("wsl-fixture", "isolated-installation", str(os.getuid())),
            ("isolated-installation", _FIXTURE_DB), 1,
        )

    def operator(self):
        return ("wsl-fixture", "isolated-installation", str(os.geteuid()))

    def inspect(self):
        root = self.root.lstat()
        current = self.path.lstat()
        if (
            self.root.resolve(strict=True) != self.root
            or not stat.S_ISDIR(root.st_mode) or stat.S_IMODE(root.st_mode) != 0o700
            or root.st_uid != os.geteuid()
            or not stat.S_ISREG(current.st_mode) or current.st_nlink != 1
            or current.st_uid != os.geteuid()
            or (current.st_dev, current.st_ino) != self.identity
        ):
            return None
        with closing(sqlite3.connect(self.path.as_uri() + "?mode=ro", uri=True)) as db:
            schema, = db.execute("PRAGMA user_version").fetchone()
        return self.enrollment.store, schema

    def inspect_admission(self, enrollment, *, inspect=None):
        # A successful readiness check returns a fixture label, never a writer.
        return _fixture_admit(
            enrollment, ingress="dedicated-local-cli", enabled=True, interactive=True,
            read_identity=self.operator, inspect_store=self.inspect if inspect is None else inspect,
            open_writer=lambda label: label, now=1, fresh_until=2,
        )

    def test_current_account_and_read_only_store_match(self):
        before = self.path.read_bytes()
        self.assertEqual(self.inspect_admission(self.enrollment), self.enrollment.store)
        self.assertEqual(self.path.read_bytes(), before)
        self.assertEqual(list(self.root.iterdir()), [self.path])

    def test_other_enrolled_account_stops_before_sqlite(self):
        probe = Mock(wraps=self.inspect)
        owner = replace(self.enrollment, owner=(
            "wsl-fixture", "isolated-installation", str(os.geteuid() + 1),
        ))
        with self.assertRaises(TimelineDenied):
            self.inspect_admission(owner, inspect=probe)
        probe.assert_not_called()

    def test_replaced_file_and_link_are_refused(self):
        original = self.root / "original.sqlite"
        self.path.rename(original)
        self.path.write_bytes(original.read_bytes())
        with self.assertRaises(TimelineDenied):
            self.inspect_admission(self.enrollment)
        self.path.unlink()  # This test owns both fixture entries.
        self.path.symlink_to(original)
        with self.assertRaises(TimelineDenied):
            self.inspect_admission(self.enrollment)


class DurableWriterBackupFixtureTests(unittest.TestCase):
    def test_backup_and_fresh_restore_include_committed_wal_only(self):
        root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        source = root / "fixture-live.sqlite"
        snapshot = root / "fixture-backup.sqlite"
        restored = root / "fixture-restored.sqlite"
        now = datetime(2042, 1, 1, tzinfo=timezone.utc)
        with closing(sqlite3.connect(source, isolation_level=None)) as writer:
            self.assertEqual(writer.execute("PRAGMA journal_mode=WAL").fetchone(), ("wal",))
            writer.execute("PRAGMA wal_autocheckpoint=0")
            writer.execute("PRAGMA user_version=1")
            store = MemoryTimelineStore(writer, authorize=lambda *_: True, clock=lambda: now)
            store.initialize()
            # Pin the checkpoint before the committed record. A main-file-only
            # copy would miss the record while its transaction lives in the WAL.
            writer.execute("PRAGMA wal_checkpoint(TRUNCATE)").fetchone()
            committed = store.append(
                "project:starfur", "hatch-review", operation="op-first",
                record_id="E-committed", effective_at=now, evidence_ref="fixture:reviewed",
            )
            self.assertGreater((root / "fixture-live.sqlite-wal").stat().st_size, 0)
            with store._transaction(write=True):
                store._append_in_transaction(
                    "project:starfur", "hatch-review", operation="op-later",
                    record_id="E-pending", effective_at=now + timedelta(seconds=1),
                    evidence_ref="fixture:pending",
                )
                with closing(sqlite3.connect(source.as_uri() + "?mode=ro", uri=True)) as reader:
                    with closing(sqlite3.connect(snapshot)) as backup:
                        reader.backup(backup)
            self.assertEqual(
                writer.execute("SELECT count(*) FROM memory_timeline_evidence_v1").fetchone(), (2,),
            )
        with closing(sqlite3.connect(snapshot.as_uri() + "?mode=ro", uri=True)) as backup:
            with closing(sqlite3.connect(restored)) as target:
                backup.backup(target)
        with closing(sqlite3.connect(restored.as_uri() + "?mode=ro", uri=True)) as target:
            self.assertEqual(target.execute("PRAGMA integrity_check").fetchone(), ("ok",))
            self.assertEqual(target.execute("PRAGMA user_version").fetchone(), (1,))
            self.assertEqual(
                target.execute("SELECT count(*) FROM memory_timeline_evidence_v1").fetchone(), (1,),
            )
            store = MemoryTimelineStore(target, authorize=lambda *_: True, clock=lambda: now)
            self.assertEqual(
                store.select("project:starfur", "hatch-review", effective_as_of=now, known_as_of=now),
                committed,
            )
