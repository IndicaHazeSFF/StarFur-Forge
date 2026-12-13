from contextlib import closing
from dataclasses import replace
import os
from pathlib import Path
import sqlite3
import subprocess
import tempfile
import unittest

from pipeline.memory_local_owner import (
    LocalOwnerAttestation, LocalOwnerIdentity, OwnerEnrollment, begin_enrollment_session,
)
from pipeline.memory_store_readiness import (
    _APPLICATION_ID, _FIXTURE_SCHEMA, _STORE_NAME, _windows_owners,
    ReadinessPin, file_identity, inspect_disposable_store,
)


class MemoryStoreReadinessTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory(prefix="sf-m07-"))).resolve()
        self.path = self.root / _STORE_NAME
        self.write_fixture(self.path)
        if os.name == "nt":
            # Derive an actual SID from this test process; never print it.
            with self.path.open("rb") as stream:
                account, _, _ = _windows_owners(self.root, stream)
            system = "windows"
        else:
            account, system = f"uid-{os.getuid()}", "wsl"
        self.identity = LocalOwnerIdentity(system, "fixture-local-namespace", account, "fixture-install", "fixture-store")
        self.proof = LocalOwnerAttestation(self.identity, "fixture-session", "local_terminal", True,
                                           True, "enable_session")
        self.enrollment = OwnerEnrollment(self.identity, 1, True)
        self.session = begin_enrollment_session(self.enrollment, self.proof)
        self.pin = self.make_pin()

    @staticmethod
    def write_fixture(path, *, version=1, store="fixture-store", extra=False):
        with closing(sqlite3.connect(path)) as db, db:
            db.execute(f"PRAGMA application_id={_APPLICATION_ID}")
            db.execute(f"PRAGMA user_version={version}")
            db.execute(_FIXTURE_SCHEMA)
            db.execute("INSERT INTO fixture_identity VALUES ('fixture-install', ?)", (store,))
            if extra:
                db.execute("CREATE TABLE unexpected_extra (x TEXT)")

    def make_pin(self):
        return ReadinessPin(self.root, file_identity(self.root.lstat()), file_identity(self.path.lstat()),
                            "fixture-install", "fixture-store")

    def inspect(self, *, path=None, pin=None, **overrides):
        params = {"session": self.session, "enrollment": self.enrollment, "proof": self.proof} | overrides
        return inspect_disposable_store(pin or self.pin, path or self.path, **params)

    def test_platform_owner_and_exact_fixture_are_ready_without_writes(self):
        before = self.path.read_bytes(), self.path.stat().st_mtime_ns, tuple(self.root.iterdir())
        self.assertEqual(self.inspect(), "ready")
        self.assertEqual((self.path.read_bytes(), self.path.stat().st_mtime_ns,
                          tuple(self.root.iterdir())), before)

    def test_missing_enrollment_platform_install_and_store_deny(self):
        self.assertEqual(self.inspect(enrollment=None), "enrollment_unavailable")
        self.assertEqual(self.inspect(pin=replace(self.pin, installation="other")), "binding_mismatch")
        self.assertEqual(self.inspect(pin=replace(self.pin, store="other")), "binding_mismatch")
        self.assertEqual(self.inspect(path=self.root / "other.sqlite"), "binding_mismatch")
        other_platform = "wsl" if os.name == "nt" else "windows"
        for identity in (replace(self.identity, account="different-account"),
                         replace(self.identity, platform=other_platform)):
            proof = replace(self.proof, identity=identity)
            enrollment = OwnerEnrollment(identity, 1, True)
            session = begin_enrollment_session(enrollment, proof)
            self.assertEqual(self.inspect(proof=proof, enrollment=enrollment, session=session),
                             "account_unavailable")

    def test_file_and_install_replacement_or_hardlink_deny(self):
        replacement = self.root / "replacement.sqlite"
        self.write_fixture(replacement)
        self.path.rename(self.root / "old.sqlite")
        replacement.rename(self.path)
        self.assertEqual(self.inspect(), "binding_mismatch")
        pin = self.make_pin()
        self.assertEqual(self.inspect(pin=replace(pin, root_id=(0, 0))), "binding_mismatch")
        os.link(self.path, self.root / "linked.sqlite")
        self.assertEqual(self.inspect(pin=pin), "store_unavailable")

    @unittest.skipUnless(os.name == "posix", "WSL checks symlink handling without Windows developer privileges")
    def test_symlink_file_and_ancestor_are_denied(self):
        backup = self.root / "old.sqlite"
        self.path.rename(backup)
        self.path.symlink_to(backup)
        self.assertEqual(self.inspect(), "store_unavailable")
        actual = self.root / "actual"
        actual.mkdir()
        alias = self.root / "alias"
        alias.symlink_to(actual, target_is_directory=True)
        self.assertEqual(self.inspect(pin=replace(self.pin, root=alias),
                                      path=alias / _STORE_NAME), "store_unavailable")

    @unittest.skipUnless(os.name == "nt", "native Windows junction fixture")
    def test_windows_reparse_ancestor_is_denied(self):
        alias = self.root / "junction"
        actual = self.root / "actual"
        actual.mkdir()
        self.write_fixture(actual / _STORE_NAME)
        shell = Path(os.environ["SystemRoot"]) / "System32/WindowsPowerShell/v1.0/powershell.exe"
        subprocess.run(
            [str(shell), "-NoProfile", "-NonInteractive", "-Command",
             "$ErrorActionPreference='Stop'; New-Item -ItemType Junction "
             "-Path $env:SF_M07_FIXTURE_JUNCTION -Target $env:SF_M07_FIXTURE_TARGET | Out-Null"],
            env=os.environ | {"SF_M07_FIXTURE_JUNCTION": str(alias), "SF_M07_FIXTURE_TARGET": str(actual)},
            check=True, timeout=15,
        )
        # Non-recursive: remove the test-owned junction, never its target.
        self.addCleanup(alias.rmdir)
        pin = ReadinessPin(alias, file_identity(actual.lstat()),
                           file_identity((actual / _STORE_NAME).lstat()), self.pin.installation, self.pin.store)
        self.assertEqual(self.inspect(pin=pin, path=alias / _STORE_NAME), "store_unavailable")

    def test_absent_fixture_has_no_creation_side_effect(self):
        self.path.rename(self.root / "saved.sqlite")
        self.assertEqual(self.inspect(), "store_unavailable")
        self.assertFalse(os.path.lexists(self.path))

    def test_schema_drift_and_sidecars_are_not_opened_for_repair(self):
        original = self.root / "original.sqlite"
        self.path.rename(original)
        self.write_fixture(self.path, version=2)
        pin = self.make_pin()
        self.assertEqual(self.inspect(pin=pin), "schema_unavailable")
        self.path.rename(self.root / "changed.sqlite")
        self.write_fixture(self.path, extra=True)
        self.assertEqual(self.inspect(pin=self.make_pin()), "schema_unavailable")
        self.path.rename(self.root / "extra.sqlite")
        self.write_fixture(self.path, store="other-store")
        self.assertEqual(self.inspect(pin=self.make_pin()), "binding_mismatch")
        self.path.rename(self.root / "other-store.sqlite")
        original.rename(self.path)
        sidecar = self.path.with_name(self.path.name + "-wal")
        sidecar.write_bytes(b"test-owned placeholder")
        self.assertEqual(self.inspect(), "store_not_quiescent")
        self.assertEqual(sidecar.read_bytes(), b"test-owned placeholder")
