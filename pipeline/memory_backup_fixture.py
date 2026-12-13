"""M08 disposable SQLite backup and restore; no installed/runtime caller."""

from contextlib import closing, contextmanager
from hashlib import sha256
from pathlib import Path
import os
from secrets import token_hex
import sqlite3
import stat
from time import monotonic


_MAX_BYTES = 512 * 1024
_MAGIC = b"STARFUR-FIXTURE-BACKUP-1\n"
_SNAPSHOT = "verified.snapshot"
_RESTORE = "restored-fixture.sqlite"


class BackupFixtureError(RuntimeError):
    pass


def _identity(path, *, directory, ancestor=False):
    info = path.lstat()
    expected = stat.S_ISDIR if directory else stat.S_ISREG
    if (not expected(info.st_mode) or (not ancestor and not info.st_ino)
            or getattr(info, "st_file_attributes", 0) & 0x400
            or (not directory and info.st_nlink != 1)):
        raise BackupFixtureError("Fixture object unavailable.")
    return info.st_dev, info.st_ino


def _safe_area(path, attest_private):
    if not path.is_absolute() or ".." in path.parts:
        raise BackupFixtureError("Fixture area unavailable.")
    for parent in reversed(path.parents):
        _identity(parent, directory=True, ancestor=True)
    if not attest_private(path):
        raise BackupFixtureError("Private fixture area unavailable.")
    return _identity(path, directory=True)


def _read_bounded(path, limit):
    pinned = _identity(path, directory=False)
    with path.open("rb") as stream:
        info = os.fstat(stream.fileno())
        if (info.st_dev, info.st_ino) != pinned or info.st_nlink != 1:
            raise BackupFixtureError("Fixture file changed.")
        data = stream.read(limit + 1)
    if not data or len(data) > limit:
        raise BackupFixtureError("Fixture file size unsupported.")
    return data


def _validate_image(path, verify):
    # verification is over a closed rollback-mode fixture, never the live WAL store.
    with closing(sqlite3.connect(path.as_uri() + "?mode=ro&immutable=1", uri=True)) as check:
        check.execute("PRAGMA trusted_schema = OFF")
        check.execute("PRAGMA query_only = ON")
        if check.execute("PRAGMA integrity_check").fetchmany(2) != [("ok",)] or verify(check) is not True:
            raise BackupFixtureError("Fixture snapshot validation failed.")


@contextmanager
def _scratch(root, attest, prefix, names):
    """Create under the pinned private parent; inherit its ACL on Windows."""
    stage = root / (prefix + token_hex(16))
    stage.mkdir(mode=0o777 if os.name == "nt" else 0o700)
    try:
        _safe_area(stage, attest)
        yield stage
    finally:
        for name in names:
            path = stage / name
            if os.path.lexists(path):
                _identity(path, directory=False)
                path.unlink()
        stage.rmdir()


class DisposableBackupSlot:
    """A single private snapshot per fixture store, with no background deletion.

    All inputs and validators are trusted test harness arguments. The caller
    owns the source connection and serialization of competing operator actions.
    No filename, provider or backup-area authority is accepted from chat.
    """

    def __init__(self, area, *, source_fixture, attest_private, verify):
        self._area = Path(area)
        self._attest = attest_private
        self._verify = verify
        self._pin = _safe_area(self._area, attest_private)
        self._source = Path(source_fixture)
        if (self._source.name != "live-fixture.sqlite" or not self._source.is_absolute()
                or self._source.parent == self._area or ".." in self._source.parts):
            raise BackupFixtureError("Expected a separate disposable source.")
        self._source_parent = _safe_area(self._source.parent, attest_private)
        self._source_id = _identity(self._source, directory=False)

    def _check_area(self):
        if _safe_area(self._area, self._attest) != self._pin:
            raise BackupFixtureError("Fixture area changed.")

    def snapshot(self, source):
        """Copy committed SQLite pages (including WAL); promote only after verification."""
        if source.in_transaction or source.execute("PRAGMA query_only").fetchone() != (1,):
            raise BackupFixtureError("Expected an idle read-only fixture connection.")
        source_path = source.execute("PRAGMA database_list").fetchone()[2]
        self._check_area()
        if (not source_path or Path(source_path) != self._source
                or _safe_area(self._source.parent, self._attest) != self._source_parent
                or _identity(self._source, directory=False) != self._source_id):
            raise BackupFixtureError("Expected a separate disposable source.")
        slot = self._area / _SNAPSHOT
        old = _identity(slot, directory=False) if os.path.lexists(slot) else None
        with _scratch(self._area, self._attest, "candidate-", (
            "snapshot.sqlite", "snapshot.sqlite-wal", "snapshot.sqlite-shm",
            "snapshot.sqlite-journal", "bundle",
        )) as staging:
            candidate = staging / "snapshot.sqlite"
            deadline = monotonic() + 3.0

            def progress(status, remaining, total):
                if monotonic() >= deadline or total * page_size > _MAX_BYTES:
                    raise BackupFixtureError("Fixture snapshot budget exceeded.")

            page_size = source.execute("PRAGMA page_size").fetchone()[0]
            with closing(sqlite3.connect(candidate)) as destination:
                source.backup(destination, pages=32, progress=progress, sleep=0.01)
                if destination.execute("PRAGMA journal_mode=DELETE").fetchone() != ("delete",):
                    raise BackupFixtureError("Expected a self-contained image.")
            image = _read_bounded(candidate, _MAX_BYTES)
            _validate_image(candidate, self._verify)

            envelope = staging / "bundle"
            fd = os.open(envelope, os.O_CREAT | os.O_EXCL | os.O_WRONLY | getattr(os, "O_BINARY", 0), 0o600)
            payload = _MAGIC + sha256(image).hexdigest().encode("ascii") + b"\n" + image
            with os.fdopen(fd, "wb") as out:
                out.write(payload)
                out.flush()
                os.fsync(out.fileno())
            if _read_bounded(envelope, len(payload)) != payload:
                raise BackupFixtureError("Staged snapshot changed.")
            self._check_area()
            if (_identity(slot, directory=False) if os.path.lexists(slot) else None) != old:
                raise BackupFixtureError("Previous snapshot changed.")
            os.replace(envelope, slot)
        return "verified"

    def restore_fixture(self, destination_area):
        """Restore to one previously nonexistent file, never replace live data."""
        self._check_area()
        root = Path(destination_area)
        root_id = _safe_area(root, self._attest)
        if (root.is_relative_to(self._area) or self._area.is_relative_to(root)
                or any(root.iterdir())):
            raise BackupFixtureError("Restore needs an empty independent fixture area.")
        slot = self._area / _SNAPSHOT
        raw = _read_bounded(slot, len(_MAGIC) + 65 + _MAX_BYTES)
        digest, sep, image = raw[len(_MAGIC):].partition(b"\n")
        if not raw.startswith(_MAGIC) or not sep or sha256(image).hexdigest().encode("ascii") != digest:
            raise BackupFixtureError("Snapshot digest mismatch.")
        with _scratch(root, self._attest, "restore-", ("copy.sqlite",)) as stage:
            candidate = stage / "copy.sqlite"
            fd = os.open(candidate, os.O_CREAT | os.O_EXCL | os.O_WRONLY | getattr(os, "O_BINARY", 0), 0o600)
            with os.fdopen(fd, "wb") as file:
                file.write(image)
                file.flush()
                os.fsync(file.fileno())
            _validate_image(candidate, self._verify)
            if _safe_area(root, self._attest) != root_id:
                raise BackupFixtureError("Restore fixture area changed.")
            # Atomic no-replace publication; temporary link is removed by scoped fixture cleanup.
            os.link(candidate, root / _RESTORE)
            candidate.unlink()
        return root / _RESTORE
