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
