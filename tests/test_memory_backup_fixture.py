from contextlib import closing
import os
from pathlib import Path
import sqlite3
import stat
import tempfile
import unittest

from pipeline.memory_backup_fixture import BackupFixtureError, DisposableBackupSlot


class MemoryBackupFixtureTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory(prefix="sf-m08-"))).resolve()
        self.live_area, self.backups, self.restore = [self.root / x for x in ("live", "private", "restored")]
        for p in (self.live_area, self.backups, self.restore):
            p.mkdir(mode=0o700)
        self.live = self.live_area / "live-fixture.sqlite"
        self.writer = self.enterContext(closing(sqlite3.connect(self.live, isolation_level=None)))
        self.assertEqual(self.writer.execute("PRAGMA journal_mode=WAL").fetchone(), ("wal",))
        self.writer.execute("PRAGMA wal_autocheckpoint=0")
        self.writer.execute("PRAGMA user_version=1")
        self.writer.execute("CREATE TABLE evidence (id TEXT PRIMARY KEY, body TEXT)")
        self.writer.execute("CREATE TABLE receipt (id TEXT PRIMARY KEY, evidence TEXT NOT NULL)")
        self.writer.execute("PRAGMA wal_checkpoint(TRUNCATE)").fetchone()
        self.source = self.enterContext(closing(sqlite3.connect(self.live.as_uri() + "?mode=ro", uri=True)))
        self.source.execute("PRAGMA query_only=ON")
        self.slot = self.make_slot()
        self.commit_event("E-1")

    def private(self, path):
        if not path.is_relative_to(self.root):
            return False
        info = path.stat()
        if os.name == "posix":
            return info.st_uid == os.getuid() and not info.st_mode & (stat.S_IRWXG | stat.S_IRWXO)
        # The native rehearsal requires a separate owner-only fixture ACL check.
        return False

    @staticmethod
    def verify(check):
        version = check.execute("PRAGMA user_version").fetchone()
        evidence = check.execute("SELECT id FROM evidence ORDER BY id").fetchall()
        receipt = check.execute("SELECT evidence FROM receipt ORDER BY evidence").fetchall()
        return version == (1,) and bool(evidence) and evidence == receipt

    def make_slot(self, *, verify=None):
        return DisposableBackupSlot(self.backups, source_fixture=self.live,
                                    attest_private=self.private, verify=verify or self.verify)

    def commit_event(self, key):
        self.writer.execute("BEGIN IMMEDIATE")
        self.writer.execute("INSERT INTO evidence VALUES (?, 'Synthetic observation')", (key,))
        self.writer.execute("INSERT INTO receipt VALUES (?, ?)", (f"receipt-{key}", key))
        self.writer.execute("COMMIT")

    @unittest.skipUnless(os.name == "posix", "owner-only WSL fixture; native ACL check is a separate gate")
    def test_wal_snapshot_excludes_uncommitted_rows_and_preserves_receipt_and_version(self):
        wal = self.live.with_name(self.live.name + "-wal")
        self.assertGreater(wal.stat().st_size, 0)
        self.writer.execute("BEGIN IMMEDIATE")
        self.writer.execute("INSERT INTO evidence VALUES ('pending', 'not committed')")
        self.assertEqual(self.slot.snapshot(self.source), "verified")
        self.writer.execute("ROLLBACK")
        restored = self.make_slot().restore_fixture(self.restore)
        with closing(sqlite3.connect(restored)) as db:
            self.assertEqual(db.execute("PRAGMA user_version").fetchone(), (1,))
            self.assertEqual(db.execute("SELECT * FROM evidence").fetchall(), [("E-1", "Synthetic observation")])
            self.assertEqual(db.execute("SELECT * FROM receipt").fetchall(), [("receipt-E-1", "E-1")])
            # An interrupted upgrade is confined to the restored sibling.
            with self.assertRaises(InterruptedError), db:
                db.execute("BEGIN")
                db.execute("ALTER TABLE evidence ADD COLUMN reviewed INTEGER")
                db.execute("PRAGMA user_version=2")
                raise InterruptedError
            self.assertEqual(db.execute("PRAGMA user_version").fetchone(), (1,))
            self.assertEqual([r[1] for r in db.execute("PRAGMA table_info(evidence)")], ["id", "body"])
        self.assertEqual(self.writer.execute("PRAGMA user_version").fetchone(), (1,))

    @unittest.skipUnless(os.name == "posix", "owner-only WSL fixture; native ACL check is a separate gate")
    def test_failed_or_interrupted_refresh_retains_the_one_previous_snapshot(self):
        self.slot.snapshot(self.source)
        snapshot, = self.backups.iterdir()
        previous = snapshot.read_bytes()
        self.commit_event("E-2")

        def interrupt(_):
            raise InterruptedError

        with self.assertRaises(InterruptedError):
            self.make_slot(verify=interrupt).snapshot(self.source)
        with self.assertRaises(BackupFixtureError):
            self.make_slot(verify=lambda _: False).snapshot(self.source)
        self.assertEqual(list(self.backups.iterdir()), [snapshot])
        self.assertEqual(snapshot.read_bytes(), previous)
        self.slot.snapshot(self.source)
        self.assertEqual(list(self.backups.iterdir()), [snapshot])
        self.assertNotEqual(snapshot.read_bytes(), previous)
        restored = self.slot.restore_fixture(self.restore)
        with closing(sqlite3.connect(restored)) as db:
            self.assertEqual(db.execute("SELECT count(*) FROM receipt").fetchone(), (2,))

    @unittest.skipUnless(os.name == "posix", "owner-only WSL fixture; native ACL check is a separate gate")
    def test_corruption_existing_target_and_untrusted_directory_fail_closed(self):
        self.slot.snapshot(self.source)
        snapshot, = self.backups.iterdir()
        original = snapshot.read_bytes()
        snapshot.write_bytes(original[:-1] + bytes((original[-1] ^ 1,)))
        with self.assertRaises(BackupFixtureError):
            self.slot.restore_fixture(self.restore)
        self.assertEqual(list(self.restore.iterdir()), [])
        snapshot.write_bytes(original)
        with self.assertRaises(BackupFixtureError):
            self.slot.restore_fixture(self.live_area)
        self.restore.chmod(0o755)
        with self.assertRaises(BackupFixtureError):
            self.slot.restore_fixture(self.restore)
        self.assertEqual(list(self.restore.iterdir()), [])
