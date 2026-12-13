"""M07 read-only readiness for pinned, closed, disposable stores.

Not a production adapter, enrollment flow, or permission to open for writes.
A ready result applies to the checked snapshot only. M08 owns WAL/restore.
"""

from contextlib import closing
from dataclasses import dataclass, field
import os
from pathlib import Path
import platform
import re
import sqlite3
import stat

from pipeline.memory_local_owner import enrollment_session_current


_APPLICATION_ID = 0x53464631
_MAX_BYTES = 128 * 1024
_STORE_NAME = "memory-fixture.sqlite"
_FIXTURE_SCHEMA = "CREATE TABLE fixture_identity (installation TEXT NOT NULL, store TEXT NOT NULL)"
_REPARSE = getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400)


@dataclass(frozen=True)
class ReadinessPin:
    root: Path = field(repr=False)
    root_id: tuple[int, int]
    store_id: tuple[int, int]
    installation: str
    store: str


def file_identity(record):
    if not record.st_ino:
        raise ValueError("file identity unavailable")
    return (record.st_dev, record.st_ino)


def _unlinked(path, *, directory):
    record = path.lstat()
    if (getattr(record, "st_file_attributes", 0) & _REPARSE
            or not (stat.S_ISDIR if directory else stat.S_ISREG)(record.st_mode)
            or (not directory and record.st_nlink != 1)):
        raise ValueError("unexpected file object")
    return record


def _wsl_local_path(path):
    # Longest visible mount wins; unknown filesystem types are unsupported.
    matches = []
    with open("/proc/self/mountinfo", encoding="utf-8") as mountinfo:
        for line in mountinfo:
            head, sep, tail = line.partition(" - ")
            if not sep:
                continue
            mount = re.sub(r"\\([0-7]{3})", lambda m: chr(int(m[1], 8)), head.split()[4])
            if path.is_relative_to(mount):
                matches.append((len(mount), tail.split()[0]))
    return bool(matches) and max(matches)[1] in ("ext4", "tmpfs")


def _windows_owners(root, stream):
    """Return token user and owners of the named root and already-open store."""
    import ctypes as c
    from ctypes import wintypes as w
    import msvcrt

    kernel = c.WinDLL("kernel32", use_last_error=True)
    security = c.WinDLL("advapi32", use_last_error=True)
    ptr = c.c_void_p

    def bind(lib, name, result, *args):
        fn = getattr(lib, name)
        fn.restype, fn.argtypes = result, args
        return fn

    process = bind(kernel, "GetCurrentProcess", w.HANDLE)
    close = bind(kernel, "CloseHandle", w.BOOL, w.HANDLE)
    free = bind(kernel, "LocalFree", ptr, ptr)
    drive_type = bind(kernel, "GetDriveTypeW", w.UINT, w.LPCWSTR)
    open_token = bind(security, "OpenProcessToken", w.BOOL, w.HANDLE, w.DWORD, c.POINTER(w.HANDLE))
    token_info = bind(security, "GetTokenInformation", w.BOOL, w.HANDLE, w.DWORD, ptr, w.DWORD,
                      c.POINTER(w.DWORD))
    file_security = bind(security, "GetSecurityInfo", w.DWORD, w.HANDLE, w.DWORD, w.DWORD,
                         c.POINTER(ptr), ptr, ptr, ptr, c.POINTER(ptr))
    named_security = bind(security, "GetNamedSecurityInfoW", w.DWORD, w.LPCWSTR, w.DWORD, w.DWORD,
                          c.POINTER(ptr), ptr, ptr, ptr, c.POINTER(ptr))
    sid_string = bind(security, "ConvertSidToStringSidW", w.BOOL, ptr, c.POINTER(ptr))

    def identity(sid):
        result = ptr()
        if not sid or not sid_string(sid, c.byref(result)):
            raise OSError("SID unavailable")
        try:
            return c.wstring_at(result)
        finally:
            free(result)

    if not re.fullmatch(r"[A-Za-z]:", root.drive) or drive_type(root.anchor) != 3:
        raise ValueError("unsupported Windows volume")
    token = w.HANDLE()
    if not open_token(process(), 8, c.byref(token)):  # TOKEN_QUERY
        raise OSError("token unavailable")
    try:
        size = w.DWORD()
        token_info(token, 1, None, 0, c.byref(size))  # TokenUser
        if not 0 < size.value <= 4096:
            raise OSError("token user unavailable")
        data = c.create_string_buffer(size.value)
        if not token_info(token, 1, data, size.value, c.byref(size)):
            raise OSError("token user unavailable")
        account = identity(c.cast(data, c.POINTER(ptr))[0])
    finally:
        close(token)

    def owner(fn, target):
        sid, descriptor = ptr(), ptr()
        try:
            if fn(target, 1, 1, c.byref(sid), None, None, None, c.byref(descriptor)):
                raise OSError("fixture owner unavailable")
            return identity(sid)
        finally:
            if descriptor:
                free(descriptor)

    return account, owner(named_security, str(root)), owner(file_security, msvcrt.get_osfhandle(stream.fileno()))


def _account_matches(proof, root, stream):
    if os.name == "nt" and proof.identity.platform == "windows":
        accounts = _windows_owners(root, stream)
        return all(x == proof.identity.account for x in accounts)
    if os.name == "posix" and proof.identity.platform == "wsl" and "microsoft" in platform.release().casefold():
        uid = os.getuid()
        return (uid == os.geteuid() == root.lstat().st_uid == os.fstat(stream.fileno()).st_uid
                and _wsl_local_path(root) and proof.identity.account == f"uid-{uid}")
    return False


def inspect_disposable_store(pin, path, *, session, enrollment, proof):
    """Return a bounded status. No schemas, sidecars, grants or paths are written."""
    if not enrollment_session_current(session, enrollment, proof):
        return "enrollment_unavailable"
    if type(pin) is not ReadinessPin or (pin.installation, pin.store) != (
        proof.identity.installation, proof.identity.store,
    ):
        return "binding_mismatch"
    root = pin.root
    if (not isinstance(root, Path) or not isinstance(path, Path) or not root.is_absolute()
            or ".." in root.parts or path != root / _STORE_NAME):
        return "binding_mismatch"
    sidecars = [path.with_name(path.name + suffix) for suffix in ("-wal", "-shm", "-journal")]
    try:
        for parent in (*reversed(root.parents), root):
            _unlinked(parent, directory=True)
        if file_identity(root.lstat()) != pin.root_id:
            return "binding_mismatch"
        before = _unlinked(path, directory=False)
        if file_identity(before) != pin.store_id:
            return "binding_mismatch"
        if any(os.path.lexists(sidecar) for sidecar in sidecars):
            return "store_not_quiescent"
        flags = os.O_RDONLY | getattr(os, "O_BINARY", 0) | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
        with os.fdopen(os.open(path, flags), "rb") as stream:
            opened = os.fstat(stream.fileno())
            if (file_identity(opened) != pin.store_id or opened.st_nlink != 1
                    or not stat.S_ISREG(opened.st_mode) or opened.st_size > _MAX_BYTES):
                return "binding_mismatch"
            if not _account_matches(proof, root, stream):
                return "account_unavailable"
            image = stream.read(_MAX_BYTES + 1)
            after = os.fstat(stream.fileno())
            if (opened.st_size, opened.st_mtime_ns, opened.st_ctime_ns) != (
                len(image), after.st_mtime_ns, after.st_ctime_ns,
            ) or len(image) > _MAX_BYTES:
                return "store_not_quiescent"
        if (file_identity(_unlinked(path, directory=False)) != pin.store_id
                or file_identity(_unlinked(root, directory=True)) != pin.root_id):
            return "binding_mismatch"
        if any(os.path.lexists(sidecar) for sidecar in sidecars):
            return "store_not_quiescent"
    except (OSError, ValueError):
        return "store_unavailable"

    # Never point SQLite at the fixture path or at the installed database.
    if image[:16] != b"SQLite format 3\0" or image[18:20] != b"\x01\x01":
        return "schema_unavailable"
    try:
        with closing(sqlite3.connect(":memory:")) as db:
            db.deserialize(image)
            db.execute("PRAGMA trusted_schema = OFF")
            db.execute("PRAGMA query_only = ON")
            if (db.execute("PRAGMA application_id").fetchone() != (_APPLICATION_ID,)
                    or db.execute("PRAGMA user_version").fetchone() != (1,)
                    or db.execute("SELECT type, name, sql FROM sqlite_schema").fetchall() != [
                        ("table", "fixture_identity", _FIXTURE_SCHEMA),
                    ]):
                return "schema_unavailable"
            if db.execute("SELECT installation, store FROM fixture_identity LIMIT 2").fetchall() != [
                (pin.installation, pin.store),
            ]:
                return "binding_mismatch"
    except (sqlite3.Error, AttributeError):
        return "schema_unavailable"
    return "ready"
