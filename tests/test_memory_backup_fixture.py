from contextlib import closing
import os
from pathlib import Path
import sqlite3
import stat
import subprocess
import tempfile
import unittest

from pipeline.memory_backup_fixture import BackupFixtureError, DisposableBackupSlot


class MemoryBackupFixtureTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory(prefix="sf-m08-"))).resolve()
        if os.name == "nt":
            self.windows_acl(self.root, initialize=True)
        self.live_area, self.backups, self.restore = [self.root / x for x in ("live", "private", "restored")]
        for p in (self.live_area, self.backups, self.restore):
            p.mkdir(mode=0o777 if os.name == "nt" else 0o700)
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
        if os.name == "nt":
            return self.windows_acl(path)
        return False

    def windows_acl(self, path, *, initialize=False):
        # The only permission change is on the freshly created, empty root.
        # Every descendant must inherit, and is checked against the token SID.
        self.assertTrue(path.is_relative_to(self.root) and path.resolve() == path)
        self.assertTrue(not initialize or (path == self.root and not any(path.iterdir())))
        shell = Path(os.environ["SystemRoot"]) / "System32/WindowsPowerShell/v1.0/powershell.exe"
        commands = [
            "$ErrorActionPreference='Stop'",
            "$p=$env:SF_M08_TEST_ACL_PATH",
            "$sid=[Security.Principal.WindowsIdentity]::GetCurrent().User",
        ]
        if initialize:
            commands += [
                "$acl=[IO.Directory]::GetAccessControl($p)",
                "$acl.SetAccessRuleProtection($true,$false)",
                "$acl.SetOwner($sid)",
                "$rule=[Security.AccessControl.FileSystemAccessRule]::new("
                "$sid,'FullControl','ContainerInherit,ObjectInherit','None','Allow')",
                "foreach($old in @($acl.Access)) { $acl.RemoveAccessRuleSpecific($old) }",
                "$acl.AddAccessRule($rule)",
                "[IO.Directory]::SetAccessControl($p,$acl)",
            ]
        commands += [
            "$acl=if([IO.Directory]::Exists($p)) { [IO.Directory]::GetAccessControl($p) } "
            "else { [IO.File]::GetAccessControl($p) }",
            "$rules=@($acl.GetAccessRules($true,$true,[Security.Principal.SecurityIdentifier]))",
            "$bad=@($rules | Where-Object { $_.IdentityReference.Value -ne $sid.Value"
            " -or $_.AccessControlType -ne 'Allow' })",
            "$valid=$acl.GetOwner([Security.Principal.SecurityIdentifier]).Value -eq $sid.Value"
            " -and $rules.Count -gt 0 -and $bad.Count -eq 0",
            "if($valid) { 'owner-only' } else { 'not-owner-only' }",
        ]
        result = subprocess.run(
            [str(shell), "-NoProfile", "-NonInteractive", "-Command", "; ".join(commands)],
            env=os.environ | {"SF_M08_TEST_ACL_PATH": str(path)},
            check=True, capture_output=True, text=True, timeout=15,
        )
        valid = result.stdout.strip() == "owner-only"
        if initialize:
            self.assertTrue(valid)
        return valid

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

    def test_wal_snapshot_excludes_uncommitted_rows_and_preserves_receipt_and_version(self):
        wal = self.live.with_name(self.live.name + "-wal")
        self.assertGreater(wal.stat().st_size, 0)
        self.writer.execute("BEGIN IMMEDIATE")
        self.writer.execute("INSERT INTO evidence VALUES ('pending', 'not committed')")
        self.assertEqual(self.slot.snapshot(self.source), "verified")
        self.writer.execute("ROLLBACK")
        restored = self.make_slot().restore_fixture(self.restore)
        self.assertTrue(self.private(restored))
        self.assertTrue(self.private(next(self.backups.iterdir())))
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
        if os.name == "posix":
            self.restore.chmod(0o755)
        else:
            # Deny the attestation without broadening the fixture ACL.
            self.slot = DisposableBackupSlot(
                self.backups, source_fixture=self.live, verify=self.verify,
                attest_private=lambda path: path != self.restore and self.private(path),
            )
        with self.assertRaises(BackupFixtureError):
            self.slot.restore_fixture(self.restore)
        self.assertEqual(list(self.restore.iterdir()), [])
