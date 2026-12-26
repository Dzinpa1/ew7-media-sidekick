"""Unit and Windows integration tests for the windowless desktop & system tray host."""

from __future__ import annotations

import os
import socket
import uuid
from pathlib import Path

import pytest
from PIL import Image

from app import desktop
from app.config import PROJECT_ROOT


def test_sidekick_ico_is_valid_multi_size_icon() -> None:
    ico_path = PROJECT_ROOT / "static" / "sidekick.ico"
    assert ico_path.is_file()
    with Image.open(ico_path) as img:
        assert img.format == "ICO"
        assert img.size[0] >= 16 and img.size[1] >= 16


def test_resolve_pythonw_executable_prioritizes_portable_runtime(tmp_path: Path) -> None:
    venv_pw = tmp_path / ".venv" / "Scripts" / "pythonw.exe"
    venv_pw.parent.mkdir(parents=True)
    venv_pw.write_bytes(b"venv")
    assert desktop.resolve_pythonw_executable(tmp_path) == venv_pw.resolve()

    portable_pw = tmp_path / "runtime" / "pythonw.exe"
    portable_pw.parent.mkdir(parents=True)
    portable_pw.write_bytes(b"portable")
    assert desktop.resolve_pythonw_executable(tmp_path) == portable_pw.resolve()


def test_configure_desktop_logging_rotates_oversized_log(tmp_path: Path) -> None:
    data_dir = tmp_path / "data"
    data_dir.mkdir(parents=True)
    log_path = data_dir / "sidekick.log"
    log_path.write_bytes(b"A" * (desktop.MAX_LOG_BYTES + 128))

    returned = desktop.configure_desktop_logging(data_dir, force_file_streams=False)
    assert returned == log_path
    assert (data_dir / "sidekick.log.1").is_file()
    assert (data_dir / "sidekick.log.1").stat().st_size == desktop.MAX_LOG_BYTES + 128


def test_pid_file_write_and_conditional_remove(tmp_path: Path) -> None:
    data_dir = tmp_path / "data"
    pid_path = desktop.write_pid_file(data_dir, pid=42424)
    assert pid_path.read_text(encoding="utf-8").strip() == "42424"

    # Mismatched PID should not delete another instance's PID file
    desktop.remove_pid_file(data_dir, expected_pid=99999)
    assert pid_path.is_file()

    # Matching PID deletes cleanly
    desktop.remove_pid_file(data_dir, expected_pid=42424)
    assert not pid_path.exists()


@pytest.mark.skipif(os.name != "nt", reason="Windows named mutex test")
def test_single_instance_mutex_prevents_duplicate_on_windows() -> None:
    mutex_name = rf"Local\EW7SidekickTest_{uuid.uuid4().hex}"
    first = desktop.SingleInstanceLock(mutex_name)
    second = desktop.SingleInstanceLock(mutex_name)
    try:
        assert first.acquire() is True
        assert second.acquire() is False
        assert second.already_running is True
    finally:
        first.release()
        second.release()

    # After release, mutex can be acquired again cleanly
    third = desktop.SingleInstanceLock(mutex_name)
    try:
        assert third.acquire() is True
    finally:
        third.release()


@pytest.mark.skipif(os.name != "nt", reason="Windows HKCU Run registry test")
def test_autostart_registry_roundtrip_on_isolated_value(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    import winreg

    test_value = f"EW7SidekickTest_{uuid.uuid4().hex[:8]}"
    try:
        assert desktop.is_autostart_enabled(value_name=test_value) is False
        assert desktop.set_autostart_enabled(True, base_dir=tmp_path, value_name=test_value) is True
        assert desktop.is_autostart_enabled(value_name=test_value) is True
        assert desktop.set_autostart_enabled(False, base_dir=tmp_path, value_name=test_value) is False
        assert desktop.is_autostart_enabled(value_name=test_value) is False
    except PermissionError:
        # Sandboxed test runs restrict HKCU\Run writes; exercise exact winreg logic via in-memory store
        store: dict[str, str] = {}

        class FakeKey:
            def __enter__(self) -> "FakeKey":
                return self

            def __exit__(self, *_args: object) -> None:
                return None

        def fake_open(_root: object, _path: str, _res: int = 0, _access: int = 0) -> FakeKey:
            return FakeKey()

        def fake_query(_key: object, name: str) -> tuple[str, int]:
            if name not in store:
                raise FileNotFoundError(name)
            return store[name], winreg.REG_SZ

        def fake_set(_key: object, name: str, _res: int, _typ: int, val: str) -> None:
            store[name] = val

        def fake_del(_key: object, name: str) -> None:
            if name not in store:
                raise FileNotFoundError(name)
            del store[name]

        monkeypatch.setattr(winreg, "OpenKey", fake_open)
        monkeypatch.setattr(winreg, "CreateKeyEx", fake_open)
        monkeypatch.setattr(winreg, "QueryValueEx", fake_query)
        monkeypatch.setattr(winreg, "SetValueEx", fake_set)
        monkeypatch.setattr(winreg, "DeleteValue", fake_del)

        assert desktop.is_autostart_enabled(value_name=test_value) is False
        assert desktop.set_autostart_enabled(True, base_dir=tmp_path, value_name=test_value) is True
        assert desktop.is_autostart_enabled(value_name=test_value) is True
        assert "--no-browser" in store[test_value]
        assert desktop.set_autostart_enabled(False, base_dir=tmp_path, value_name=test_value) is False
        assert desktop.is_autostart_enabled(value_name=test_value) is False
    else:
        desktop.set_autostart_enabled(False, base_dir=tmp_path, value_name=test_value)


@pytest.mark.skipif(os.name != "nt", reason="Windows .lnk shortcut test")
def test_create_desktop_shortcut_creates_valid_lnk_in_tmp_path(tmp_path: Path) -> None:
    (tmp_path / "static").mkdir(parents=True)
    (tmp_path / "static" / "sidekick.ico").write_bytes(
        (PROJECT_ROOT / "static" / "sidekick.ico").read_bytes()
    )
    shortcut_file = tmp_path / "Desktop" / "EW7 Media Sidekick.lnk"
    created = desktop.create_desktop_shortcut(tmp_path, shortcut_path=shortcut_file)
    assert created == shortcut_file.resolve()
    assert created.is_file() and created.stat().st_size > 100


def test_server_runner_starts_serves_health_and_stops_gracefully(tmp_path: Path) -> None:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]

    runner = desktop.SidekickServerRunner(tmp_path, port=port)
    runner.start()
    try:
        assert desktop.wait_for_server_ready(port=port, timeout=10.0, abort_check=lambda: not runner.is_alive())
        assert "DEV MODE" in runner.status_label()
        assert runner.has_active_work() is False
        assert runner.lan_summary() is None
    finally:
        runner.stop(timeout=8.0)

    assert not runner.is_alive()
    assert runner.error is None


@pytest.mark.parametrize("location", ["Desktop", "OneDrive - IPHC/Desktop", "Redirected/Mɛkra ɔ ŋ"])
def test_shell_desktop_path(tmp_path, monkeypatch, location):
    import ctypes
    from unittest.mock import Mock

    folder = tmp_path / location
    folder.mkdir(parents=True)
    buffer = ctypes.create_unicode_buffer(str(folder))

    def lookup(guid, flags, token, out):
        assert uuid.UUID(bytes_le=bytes(guid)) == uuid.UUID("b4bfcc3a-db2c-424c-b029-7fe99a87c641")
        assert flags == 0 and token is None
        ctypes.cast(out, ctypes.POINTER(ctypes.c_void_p))[0] = ctypes.addressof(buffer)
        return 0

    dll = Mock()
    dll.shell32.SHGetKnownFolderPath.side_effect = lookup
    monkeypatch.setattr(ctypes, "windll", dll, raising=False)
    assert desktop._desktop_folder() == folder
    dll.ole32.CoTaskMemFree.assert_called_once()
    assert dll.ole32.CoTaskMemFree.call_args.args[0].value == str(folder)


@pytest.mark.parametrize("status", [-2147024894, 0])
def test_shell_failure_never_guesses_desktop(tmp_path, monkeypatch, status):
    import ctypes
    from unittest.mock import Mock

    monkeypatch.setenv("USERPROFILE", str(tmp_path))
    dll = Mock()
    dll.shell32.SHGetKnownFolderPath.return_value = status
    monkeypatch.setattr(ctypes, "windll", dll, raising=False)
    with pytest.raises(RuntimeError, match="Desktop"):
        desktop._desktop_folder()
    dll.ole32.CoTaskMemFree.assert_called_once()
    assert not (tmp_path / "Desktop").exists()


@pytest.mark.parametrize("failure", [False, True])
def test_refresh_redirected_shortcut(tmp_path, monkeypatch, failure):
    from types import SimpleNamespace

    folder = tmp_path / "OneDrive - IPHC" / "Desktop"
    folder.mkdir(parents=True)
    link = folder / "EW7 Media Sidekick.lnk"
    link.write_bytes(b"previous installation")
    root = tmp_path / "Church Media" / "Mɛkra"
    runtime = root / "runtime" / "pythonw.exe"
    runtime.parent.mkdir(parents=True)
    runtime.touch()
    monkeypatch.setattr(desktop, "os", SimpleNamespace(name="nt"))
    monkeypatch.setattr(desktop, "_desktop_folder", lambda: folder)

    def write(base, target, icon, staged):
        assert base == root and target == runtime
        assert icon == root / "static" / "sidekick.ico"
        assert staged.parent == folder and staged != link
        staged.write_bytes(b"new installation")
        if failure:
            raise PermissionError

    monkeypatch.setattr(desktop, "_write_shortcut", write)
    if failure:
        with pytest.raises(RuntimeError, match="write access"):
            desktop.create_desktop_shortcut(root)
        assert link.read_bytes() == b"previous installation"
    else:
        assert desktop.create_desktop_shortcut(root) == link
        assert link.read_bytes() == b"new installation"
    assert list(folder.iterdir()) == [link]


def test_shortcut_cli_error_includes_fallback(monkeypatch, capsys):
    def unavailable(root):
        raise RuntimeError("Desktop unavailable.")

    monkeypatch.setattr(desktop, "create_desktop_shortcut", unavailable)
    assert desktop.main(["--create-shortcut"]) == 1
    assert "start_sidekick.bat" in capsys.readouterr().err


@pytest.mark.skipif(os.name != "nt", reason="Windows shell lookup")
def test_real_windows_desktop_matches_shell():
    import subprocess

    # Independently resolve the shell location without creating anything on the real Desktop.
    script = ("[Console]::OutputEncoding = [Text.Encoding]::UTF8; "
              "[Environment]::GetFolderPath('DesktopDirectory')")
    path = subprocess.check_output(
        ["powershell.exe", "-NoProfile", "-Command", script], encoding="utf-8-sig"
    ).strip()
    assert path and desktop._desktop_folder() == Path(path)


@pytest.mark.skipif(os.name != "nt", reason="Windows COM IShellLinkW Unicode shortcut test")
def test_create_desktop_shortcut_preserves_ghanaian_unicode_and_apostrophes(tmp_path: Path) -> None:
    import ctypes
    from ctypes import wintypes

    root = tmp_path / "Choir's Mɛkra ɔ ŋ" / "EW7 Sidekick"
    (root / "runtime").mkdir(parents=True)
    (root / "static").mkdir(parents=True)
    pythonw = root / "runtime" / "pythonw.exe"
    pythonw.write_bytes(b"stub")
    icon = root / "static" / "sidekick.ico"
    icon.write_bytes((PROJECT_ROOT / "static" / "sidekick.ico").read_bytes())

    shortcut_file = tmp_path / "Desktop Mɛkra ɔ ŋ" / "Choir's EW7 Sidekick.lnk"
    created = desktop.create_desktop_shortcut(root, shortcut_path=shortcut_file)
    assert created == shortcut_file.resolve()
    assert created.is_file() and created.stat().st_size > 100

    class _GUID(ctypes.Structure):
        _fields_ = [
            ("Data1", wintypes.DWORD),
            ("Data2", wintypes.WORD),
            ("Data3", wintypes.WORD),
            ("Data4", ctypes.c_ubyte * 8),
        ]

    def _guid(val: str) -> _GUID:
        return _GUID.from_buffer_copy(uuid.UUID(val).bytes_le)

    def _vt(ptr: ctypes.c_void_p, idx: int, restype, *argtypes):
        vtbl = ctypes.cast(ptr, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p))).contents
        return ctypes.WINFUNCTYPE(restype, ctypes.c_void_p, *argtypes)(vtbl[idx])

    ole32 = ctypes.windll.ole32
    ole32.CoInitializeEx.argtypes = [ctypes.c_void_p, wintypes.DWORD]
    ole32.CoInitializeEx.restype = ctypes.c_long
    ole32.CoUninitialize.argtypes = []
    ole32.CoCreateInstance.argtypes = [
        ctypes.POINTER(_GUID), ctypes.c_void_p, wintypes.DWORD,
        ctypes.POINTER(_GUID), ctypes.POINTER(ctypes.c_void_p),
    ]
    ole32.CoCreateInstance.restype = ctypes.c_long
    hr_init = ole32.CoInitializeEx(None, 0x2)
    link_ptr = ctypes.c_void_p()
    pf_ptr = ctypes.c_void_p()
    try:
        clsid = _guid("00021401-0000-0000-C000-000000000046")
        iid_sl = _guid("000214F9-0000-0000-C000-000000000046")
        iid_pf = _guid("0000010b-0000-0000-C000-000000000046")
        assert ole32.CoCreateInstance(ctypes.byref(clsid), None, 1, ctypes.byref(iid_sl), ctypes.byref(link_ptr)) >= 0
        qi = _vt(link_ptr, 0, ctypes.c_long, ctypes.POINTER(_GUID), ctypes.POINTER(ctypes.c_void_p))
        assert qi(link_ptr, ctypes.byref(iid_pf), ctypes.byref(pf_ptr)) >= 0
        load = _vt(pf_ptr, 5, ctypes.c_long, wintypes.LPCWSTR, wintypes.DWORD)
        assert load(pf_ptr, str(created), 0) >= 0

        buf_target = ctypes.create_unicode_buffer(1024)
        buf_wd = ctypes.create_unicode_buffer(1024)
        buf_args = ctypes.create_unicode_buffer(1024)
        buf_icon = ctypes.create_unicode_buffer(1024)
        icon_idx = ctypes.c_int()
        assert _vt(link_ptr, 3, ctypes.c_long, wintypes.LPWSTR, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD)(link_ptr, buf_target, 1024, None, 0) >= 0
        assert _vt(link_ptr, 8, ctypes.c_long, wintypes.LPWSTR, ctypes.c_int)(link_ptr, buf_wd, 1024) >= 0
        assert _vt(link_ptr, 10, ctypes.c_long, wintypes.LPWSTR, ctypes.c_int)(link_ptr, buf_args, 1024) >= 0
        assert _vt(link_ptr, 16, ctypes.c_long, wintypes.LPWSTR, ctypes.c_int, ctypes.POINTER(ctypes.c_int))(link_ptr, buf_icon, 1024, ctypes.byref(icon_idx)) >= 0
        assert buf_target.value == str(pythonw.resolve())
        assert buf_wd.value == str(root.resolve())
        assert buf_args.value == "-m app.desktop"
        assert buf_icon.value == str(icon.resolve()) and icon_idx.value == 0
    finally:
        if pf_ptr.value:
            _vt(pf_ptr, 2, wintypes.ULONG)(pf_ptr)
        if link_ptr.value:
            _vt(link_ptr, 2, wintypes.ULONG)(link_ptr)
        if hr_init in (0, 1):
            ole32.CoUninitialize()


@pytest.mark.skipif(os.name != "nt", reason="Windows CP1252 piped CLI stdout test")
def test_desktop_cli_prints_ghanaian_path_on_cp1252_stdout(tmp_path: Path) -> None:
    import subprocess
    import sys

    root = tmp_path / "Church Mɛkra ɔ ŋ" / "EW7 Sidekick"
    desk = tmp_path / "Desktop Mɛkra ɔ ŋ"
    (root / "runtime").mkdir(parents=True)
    (root / "runtime" / "pythonw.exe").write_bytes(b"stub")
    desk.mkdir(parents=True)

    env = dict(os.environ, PYTHONUTF8="0", PYTHONIOENCODING="cp1252:strict")
    script = (
        "import sys; from pathlib import Path; from app import desktop; "
        "desktop._desktop_folder = lambda: Path(sys.argv[1]); "
        "raise SystemExit(desktop.main(['--create-shortcut', '--base-dir', sys.argv[2]]))"
    )
    res = subprocess.run(
        [sys.executable, "-c", script, str(desk), str(root)],
        cwd=str(PROJECT_ROOT),
        env=env,
        capture_output=True,
        timeout=20,
        check=False,
    )
    assert res.returncode == 0, res.stderr.decode("utf-8", errors="replace")
    shortcut = desk / "EW7 Media Sidekick.lnk"
    assert shortcut.is_file()
    assert str(shortcut) in res.stdout.decode("utf-8")
