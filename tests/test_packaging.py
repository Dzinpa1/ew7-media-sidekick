"""Tests for portable Windows USB packaging, launcher resolution, and update-safe upgrades."""

from __future__ import annotations

import zipfile
from pathlib import Path

import pytest

from app.config import PROJECT_ROOT
from scripts.package_portable import (
    FORBIDDEN_BUNDLE_PATHS,
    REQUIRED_BINARIES,
    REQUIRED_REFERENCE_ASSETS,
    REQUIRED_RUNTIME_PACKAGES,
    PackagingError,
    build_portable_bundle,
    upgrade_installation,
)


def _create_stub_embed_zip(dest: Path) -> Path:
    with zipfile.ZipFile(dest, "w") as zf:
        zf.writestr("python.exe", b"MZ-stub-python-3.12")
        zf.writestr("pythonw.exe", b"MZ-stub-pythonw-3.12")
        zf.writestr("python312.zip", b"PK-stub-stdlib")
        zf.writestr("python312._pth", "python312.zip\n.\n#import site\n")
    return dest


def _create_fake_project(root: Path, *, omit_binary: str | None = None, omit_pkg: str | None = None) -> None:
    # App & static with __pycache__ noise
    (root / "app" / "__pycache__").mkdir(parents=True)
    (root / "app" / "main.py").write_text("app = 'v2'\n", encoding="utf-8")
    (root / "app" / "desktop.py").write_text("desktop = 'v2'\n", encoding="utf-8")
    (root / "app" / "__pycache__" / "main.cpython-312.pyc").write_bytes(b"pyc")
    (root / "app" / "services").mkdir()
    (root / "app" / "services" / "exports.py").write_text("version = 1", encoding="utf-8")
    (root / "app" / "services" / "designer.py").write_text("version = 1", encoding="utf-8")
    (root / "app" / "services" / "scripture.py").write_text("version = 1", encoding="utf-8")
    (root / "static").mkdir(parents=True)
    (root / "static" / "index.html").write_text("<html>v2</html>", encoding="utf-8")
    (root / "static" / "styles.css").write_text("body{}", encoding="utf-8")
    (root / "static" / "app.js").write_text("console.log('ok');", encoding="utf-8")
    (root / "static" / "sidekick.ico").write_bytes(b"\x00\x00\x01\x00stub-ico")

    (root / "static" / "fonts").mkdir()
    for filename in (
        "exports.js", "exports.css", "designer.css", "designer.js", "scripture.css", "scripture.js", "horizon.svg", "favicon.svg", "fonts/Inter-LICENSE.txt",
        "fonts/inter-latin-wght-normal.woff2", "fonts/inter-latin-ext-wght-normal.woff2",
    ):
        (root / "static" / filename).write_bytes(b"mock asset")

    # Launchers & booth docs
    (root / "start_sidekick.bat").write_text("@echo off\n", encoding="utf-8")
    (root / "start_sidekick_console.bat").write_text("@echo off\n", encoding="utf-8")
    (root / "stop_sidekick.bat").write_text("@echo off\n", encoding="utf-8")
    (root / "create_desktop_shortcut.bat").write_text("@echo off\n", encoding="utf-8")
    (root / "update_sidekick.bat").write_text("@echo off\n", encoding="utf-8")
    (root / "README.md").write_text("# Sidekick\n", encoding="utf-8")
    (root / "README_CHURCH_BOOTH.md").write_text("# Guide\n", encoding="utf-8")
    (root / "docs").mkdir(parents=True)
    (root / "docs" / "USER_GUIDE.md").write_text("# User Guide\n", encoding="utf-8")
    (root / "docs" / "DEPLOYMENT_GUIDE.md").write_text("# Deploy Guide\n", encoding="utf-8")

    (root / "docs" / "EW7_REHEARSAL.html").write_text("<title>Rehearsal</title>", encoding="utf-8")
    (root / "docs" / "TECHNICAL_REFERENCE.md").write_text("# Reference", encoding="utf-8")
    # Portable /bin executables
    (root / "bin").mkdir(parents=True)
    for binary in REQUIRED_BINARIES:
        if binary == omit_binary:
            continue
        (root / "bin" / binary).write_bytes(b"MZ-binary-" + binary.encode("ascii"))

    # Read-only reference_v1_1 assets (plus legacy .py which should NOT be required/copied)
    (root / "reference_v1_1").mkdir(parents=True)
    for asset in REQUIRED_REFERENCE_ASSETS:
        (root / "reference_v1_1" / asset).write_bytes(b"asset-" + asset.encode("utf-8"))
    (root / "reference_v1_1" / "iphc_slide_generator.py").write_text("# legacy\n", encoding="utf-8")

    # Fake .venv site-packages with required runtime packages + excluded dev packages
    sp = root / ".venv" / "Lib" / "site-packages"
    sp.mkdir(parents=True)
    for pkg in REQUIRED_RUNTIME_PACKAGES:
        if pkg == omit_pkg:
            continue
        pkg_dir = sp / pkg
        pkg_dir.mkdir(parents=True)
        (pkg_dir / "__init__.py").write_text("# pkg\n", encoding="utf-8")
        (pkg_dir / "__pycache__").mkdir()
        (pkg_dir / "__pycache__" / "__init__.cpython-312.pyc").write_bytes(b"pyc")
    # Excluded dev packages
    for dev_pkg in ("pytest", "_pytest", "pip", "pluggy", "iniconfig"):
        d = sp / dev_pkg
        d.mkdir(parents=True)
        (d / "__init__.py").write_text("# dev\n", encoding="utf-8")

    # Dev/runtime artifacts that MUST be excluded from the bundle
    (root / ".git").mkdir()
    (root / ".git" / "HEAD").write_text("ref: refs/heads/main\n", encoding="utf-8")
    (root / "tests").mkdir()
    (root / "tests" / "test_dummy.py").write_text("pass\n", encoding="utf-8")
    (root / ".pytest_cache").mkdir()
    (root / "data" / "dev_ew7" / "Videos").mkdir(parents=True)
    (root / "data" / "exports").mkdir(parents=True)
    (root / "data" / "templates").mkdir(parents=True)
    (root / "data" / "vault.db").write_bytes(b"dev-vault")
    (root / "data" / "vault.db-wal").write_bytes(b"dev-wal")
    (root / "data" / "config.json").write_text("{}", encoding="utf-8")
    (root / "data" / "slide_config.json").write_text("{}", encoding="utf-8")
    (root / "data" / "corrections.txt").write_text("a => b\n", encoding="utf-8")
    (root / "data" / "bible_cache.json").write_text("{}", encoding="utf-8")


def test_start_sidekick_bat_prioritizes_portable_runtime_and_quotes_paths() -> None:
    bat = (PROJECT_ROOT / "start_sidekick.bat").read_text(encoding="utf-8")
    assert 'cd /d "%~dp0"' in bat
    portable_pos = bat.index(r".\runtime\pythonw.exe")
    venv_pos = bat.index(r".\.venv\Scripts\pythonw.exe")
    assert portable_pos < venv_pos
    assert '"%PYTHONW_EXE%" -m app.desktop' in bat

    console_bat = (PROJECT_ROOT / "start_sidekick_console.bat").read_text(encoding="utf-8")
    assert r".\runtime\python.exe" in console_bat
    assert '"%PYTHON_EXE%" -m app.main' in console_bat
    assert "http://127.0.0.1:8000" in console_bat

    stop_bat = (PROJECT_ROOT / "stop_sidekick.bat").read_text(encoding="utf-8")
    assert "-m app.desktop --stop" in stop_bat

    shortcut_bat = (PROJECT_ROOT / "create_desktop_shortcut.bat").read_text(encoding="utf-8")
    assert "-m app.desktop --create-shortcut" in shortcut_bat


def test_update_sidekick_bat_preserves_data_and_creates_backup() -> None:
    bat = (PROJECT_ROOT / "update_sidekick.bat").read_text(encoding="utf-8")
    assert "TARGET_DIR" in bat
    assert "_BACKUP" in bat
    assert "DisableDelayedExpansion" in bat
    assert "package_portable.py" in bat and '--source-bundle "." --upgrade "%TARGET_DIR%\\."' in bat
    assert "/MIR" not in bat and "robocopy" not in bat


def test_portable_bundle_includes_required_and_excludes_dev_artifacts(tmp_path: Path) -> None:
    proj = tmp_path / "src_project"
    _create_fake_project(proj)
    embed_zip = _create_stub_embed_zip(tmp_path / "embed.zip")
    out = tmp_path / "dist" / "EW7-Sidekick"

    built = build_portable_bundle(proj, out, embed_zip=embed_zip)
    assert built == out
    sums = (out / "SHA256SUMS").read_text(encoding="utf-8").splitlines()
    assert any(line.endswith("  app/main.py") for line in sums)
    assert any(line.endswith("  docs/TECHNICAL_REFERENCE.md") for line in sums)
    assert any(line.endswith("  docs/EW7_REHEARSAL.html") for line in sums)

    # Required runtime, ._pth config, binaries, reference assets, and empty data/temp
    assert (out / "runtime" / "python.exe").is_file()
    pth = (out / "runtime" / "python312._pth").read_text(encoding="utf-8")
    assert r"Lib\site-packages" in pth
    assert "\n..\n" in pth
    assert "import site" in pth

    for binary in REQUIRED_BINARIES:
        assert (out / "bin" / binary).is_file()
    for asset in REQUIRED_REFERENCE_ASSETS:
        assert (out / "reference_v1_1" / asset).is_file()
    assert not (out / "reference_v1_1" / "iphc_slide_generator.py").exists()

    assert (out / "app" / "main.py").is_file()
    assert (out / "static" / "index.html").is_file()
    assert (out / "README.md").is_file()
    assert (out / "README_CHURCH_BOOTH.md").is_file()
    assert (out / "docs" / "USER_GUIDE.md").is_file()
    assert (out / "docs" / "DEPLOYMENT_GUIDE.md").is_file()
    assert (out / "VERSION.txt").is_file()
    assert list((out / "data").iterdir()) == []
    assert list((out / "temp").iterdir()) == []

    # Dev packages excluded from runtime/Lib/site-packages
    assert not (out / "runtime" / "Lib" / "site-packages" / "pytest").exists()
    assert not (out / "runtime" / "Lib" / "site-packages" / "pip").exists()
    assert (out / "runtime" / "Lib" / "site-packages" / "fastapi" / "__init__.py").is_file()

    # Forbidden dev/test/runtime files excluded
    for rel in FORBIDDEN_BUNDLE_PATHS:
        assert not (out / rel).exists()
    assert list(out.rglob("__pycache__")) == []


@pytest.mark.parametrize("asset", ["designer.js", "designer.css", "scripture.js", "scripture.css", "horizon.svg", "fonts/inter-latin-ext-wght-normal.woff2", "fonts/Inter-LICENSE.txt"])
def test_packaging_requires_offline_design_assets(tmp_path: Path, asset: str) -> None:
    project = tmp_path / "project"
    _create_fake_project(project)
    (project / "static" / asset).unlink()
    embed = _create_stub_embed_zip(tmp_path / "embed.zip")
    with pytest.raises(PackagingError, match="missing or empty file"):
        build_portable_bundle(project, tmp_path / "bundle", embed_zip=embed)


def test_packaging_fails_loudly_on_missing_binary_or_dependency(tmp_path: Path) -> None:
    embed_zip = _create_stub_embed_zip(tmp_path / "embed.zip")

    proj_no_deno = tmp_path / "no_deno"
    _create_fake_project(proj_no_deno, omit_binary="deno.exe")
    with pytest.raises(PackagingError) as exc1:
        build_portable_bundle(proj_no_deno, tmp_path / "out1", embed_zip=embed_zip)
    assert "deno.exe" in str(exc1.value)

    proj_no_pptx = tmp_path / "no_pptx"
    _create_fake_project(proj_no_pptx, omit_pkg="pptx")
    with pytest.raises(PackagingError) as exc2:
        build_portable_bundle(proj_no_pptx, tmp_path / "out2", embed_zip=embed_zip)
    assert "pptx" in str(exc2.value)


def test_upgrade_installation_overwrites_code_and_preserves_church_data(tmp_path: Path) -> None:
    proj = tmp_path / "src_project"
    _create_fake_project(proj)
    embed_zip = _create_stub_embed_zip(tmp_path / "embed.zip")
    bundle = build_portable_bundle(proj, tmp_path / "usb_bundle", embed_zip=embed_zip)

    # Existing church PC install with real /data/ files
    church = tmp_path / "Church PC" / "EW7-Sidekick"
    (church / "app").mkdir(parents=True)
    (church / "app" / "main.py").write_text("app = 'v1-old'\n", encoding="utf-8")
    (church / "static").mkdir(parents=True)
    (church / "static" / "index.html").write_text("<html>v1-old</html>", encoding="utf-8")
    (church / "bin").mkdir(parents=True)
    (church / "bin" / "yt-dlp.exe").write_bytes(b"old-ytdlp")

    data_dir = church / "data"
    (data_dir / "exports").mkdir(parents=True)
    (data_dir / "templates").mkdir(parents=True)
    (data_dir / "slide_designs").mkdir()
    (data_dir / "scripture_prep").mkdir()
    (data_dir / "export_history" / "original").mkdir(parents=True)
    protected_files = {
        data_dir / "export_history" / "original" / "catalog.json": b'{"records":{}}',
        data_dir / "export_history" / "original" / "pending.json": b'ORIGINAL-JOURNAL',
        data_dir / "export_history" / "original" / "file.bak": b'ORIGINAL-BACKUP',
        data_dir / "slide_designs" / "presets.json": b'[]',
        data_dir / "slide_designs" / "logo.png": b'ORIGINAL',
        data_dir / "scripture_prep" / "checklist.json": b'{"ready":["John 3:16"]}',
        data_dir / "vault.db": b"CHURCH-VAULT-SQLITE-DATA",
        data_dir / "vault.db-wal": b"CHURCH-WAL-DATA",
        data_dir / "config.json": b'{"ew7_videos_dir":"D:\\\\EW7\\\\Videos"}',
        data_dir / "slide_config.json": b'{"max_chars_text":190}',
        data_dir / "corrections.txt": b"wrong => right\n",
        data_dir / "bible_cache.json": b'{"Psalms 23:1":"The LORD is my shepherd"}',
        data_dir / "exports" / "Sunday_Prayer_Points.pptx": b"EXISTING-PPTX",
        data_dir / "templates" / "IPHC_Special.pptx": b"CUSTOM-TEMPLATE",
    }
    for fpath, content in protected_files.items():
        fpath.write_bytes(content)

    backup = upgrade_installation(bundle, church, create_backup=True)
    assert backup is not None and backup.is_dir()
    assert (backup / "app" / "main.py").read_text(encoding="utf-8") == "app = 'v1-old'\n"

    # Code, static, bin, runtime updated to v2
    assert (church / "app" / "main.py").read_text(encoding="utf-8") == "app = 'v2'\n"
    assert (church / "static" / "index.html").read_text(encoding="utf-8") == "<html>v2</html>"
    assert (church / "bin" / "yt-dlp.exe").read_bytes() == b"MZ-binary-yt-dlp.exe"
    assert (church / "runtime" / "python.exe").is_file()

    # Every single /data/ file remained byte-for-byte untouched!
    for fpath, expected in protected_files.items():
        assert fpath.is_file()
        assert fpath.read_bytes() == expected


def _test_release(tmp_path):
    project = tmp_path / "source"
    _create_fake_project(project)
    return build_portable_bundle(
        project, tmp_path / "USB ! copy", embed_zip=_create_stub_embed_zip(tmp_path / "runtime.zip")
    )


def test_upgrade_preserves_references_and_older_backup(tmp_path):
    import shutil

    release = _test_release(tmp_path)
    install = tmp_path / "Church ! PC"
    shutil.copytree(release, install)
    origin = install / "reference_v1_1"
    stamps = {asset: asset.stat().st_mtime_ns for asset in origin.iterdir()}
    (origin / "notes.txt").write_bytes(b"keep")
    (install / "data" / "vault.db-shm").write_bytes(b"preserve")
    prior = install.with_name(install.name + "_BACKUP")
    prior.mkdir()
    (prior / "keep").write_bytes(b"keep")
    backup = upgrade_installation(release, install)
    assert backup != prior and (prior / "keep").is_file()
    assert (origin / "notes.txt").read_bytes() == b"keep"
    assert (install / "data/vault.db-shm").read_bytes() == b"preserve"
    assert all(file.stat().st_mtime_ns == stamp for file, stamp in stamps.items())


def test_upgrade_rejects_incomplete_or_changed_release(tmp_path):
    import shutil

    release = _test_release(tmp_path)
    install = tmp_path / "Church PC"
    shutil.copytree(release, install)
    (release / "static/app.js").write_bytes(b"changed")
    with pytest.raises(PackagingError, match="changed"):
        upgrade_installation(release, install)
    assert (install / "static/app.js").read_bytes() != b"changed"
    with pytest.raises(PackagingError):
        upgrade_installation(release, release / "data")


def test_rollback_after_locked_file(tmp_path, monkeypatch):
    import shutil

    release = _test_release(tmp_path)
    install = tmp_path / "Church PC"
    shutil.copytree(release, install)
    (install / "app/main.py").write_bytes(b"previous")
    (install / "data/config.json").write_bytes(b"preserve")
    rename = Path.rename

    def locked(source, target):
        if source == install / "runtime":
            raise PermissionError("in use")
        return rename(source, target)

    monkeypatch.setattr(Path, "rename", locked)
    with pytest.raises(PackagingError, match="rolled back"):
        upgrade_installation(release, install)
    assert (install / "app/main.py").read_bytes() == b"previous"
    assert (install / "data/config.json").read_bytes() == b"preserve"
    assert (install / "static/index.html").is_file()


def test_build_never_deletes_arbitrary_output_or_occupied_install(tmp_path):
    project = tmp_path / "project"
    _create_fake_project(project)
    embed = _create_stub_embed_zip(tmp_path / "python.zip")
    for target in (project, project / "data", project / "reference_v1_1", tmp_path):
        with pytest.raises(PackagingError):
            build_portable_bundle(project, target, embed_zip=embed)
    out = build_portable_bundle(project, tmp_path / "dist", embed_zip=embed)
    build_portable_bundle(project, out, embed_zip=embed)
    (out / "data/vault.db").write_bytes(b"keep")
    with pytest.raises(PackagingError):
        build_portable_bundle(project, out, embed_zip=embed)
    assert (out / "data/vault.db").read_bytes() == b"keep"


def test_verified_release_rejects_root_extras_and_incomplete_runtime(tmp_path):
    from scripts.package_portable import verify_bundle

    release = _test_release(tmp_path)
    extra = release / "choir_notes.txt"
    extra.write_bytes(b"private")
    with pytest.raises(PackagingError, match="Unexpected"):
        verify_bundle(release)
    extra.unlink()
    (release / "runtime/Lib/site-packages/pydantic_core/__init__.py").unlink()
    with pytest.raises(PackagingError, match="pydantic_core"):
        verify_bundle(release)


def test_source_checks_happen_before_copying_linked_files(tmp_path):
    project = tmp_path / "project"
    _create_fake_project(project)
    private = tmp_path / "private"
    private.write_bytes(b"private")
    (project / "static/alias.txt").hardlink_to(private)
    with pytest.raises(PackagingError, match="shared"):
        build_portable_bundle(project, tmp_path / "release", embed_zip=tmp_path / "absent.zip")
    assert not (tmp_path / "release").exists()


def test_upgrade_rejects_redirected_target_parent_before_resolving(tmp_path, monkeypatch):
    import shutil

    release = _test_release(tmp_path)
    target = tmp_path / "alias" / "Church PC"
    shutil.copytree(release, target)
    original = Path.is_junction
    monkeypatch.setattr(Path, "is_junction", lambda path: path == target.parent or original(path))
    with pytest.raises(PackagingError, match="redirected"):
        upgrade_installation(release, target)
    assert not target.with_name("Church PC_BACKUP").exists()


def test_runtime_check_only_runs_after_integrity_check(tmp_path, monkeypatch):
    from unittest.mock import Mock

    from scripts import package_portable as package

    release = _test_release(tmp_path)
    smoke = Mock()
    monkeypatch.setattr(package, "smoke_windows_release", smoke)
    assert package.main(["--smoke"]) == 1
    args = ["--verify", str(release), "--smoke"]
    assert package.main(args) == 0
    smoke.assert_called_once_with(release)
    (release / "app/main.py").write_bytes(b"changed")
    assert package.main(args) == 1
    assert smoke.call_count == 1


def test_windows_upgrade_blocks_active_session_and_closes_handle(monkeypatch):
    from types import SimpleNamespace
    from unittest.mock import Mock

    from app.desktop import MUTEX_NAME
    from scripts import package_portable as package

    kernel = Mock()
    kernel.CreateMutexW.return_value = 42
    monkeypatch.setattr(package, "os", SimpleNamespace(name="nt"))
    monkeypatch.setattr(package.ctypes, "WinDLL", lambda *a, **kw: kernel, raising=False)
    monkeypatch.setattr(package.ctypes, "get_last_error", lambda: 183, raising=False)
    with pytest.raises(PackagingError, match="Exit Sidekick"), package._upgrade_lock():
        pytest.fail("must not enter the swap while the application is running")
    kernel.CreateMutexW.assert_called_once_with(None, 0, MUTEX_NAME)
    kernel.CloseHandle.assert_called_once_with(42)


@pytest.mark.parametrize("failure", [True, False])
def test_windows_runtime_checks_do_not_start_a_booth(tmp_path, monkeypatch, failure):
    from types import SimpleNamespace
    from unittest.mock import Mock

    from scripts import package_portable as package

    run = Mock(return_value=SimpleNamespace(returncode=int(failure), stderr="Missing DLL", stdout=""))
    monkeypatch.setattr(package, "os", SimpleNamespace(name="nt"))
    monkeypatch.setattr(package.subprocess, "run", run)
    verify = Mock()
    monkeypatch.setattr(package, "verify_bundle", verify)
    if failure:
        with pytest.raises(PackagingError, match="Missing DLL"):
            package.smoke_windows_release(tmp_path)
        assert run.call_count == 1
    else:
        package.smoke_windows_release(tmp_path)
        verify.assert_called_once_with(tmp_path.resolve())
        assert {call.args[0][0].name for call in run.call_args_list} == {"python.exe", *REQUIRED_BINARIES}
        assert run.call_args_list[0].args[0][1:3] == ["-B", "-c"]
        assert all(call.kwargs["timeout"] == 30 for call in run.call_args_list)
    assert not (tmp_path / "data").exists()


def test_packaging_cli_handles_ghanaian_path_on_cp1252_stdout(tmp_path: Path) -> None:
    import os
    import shutil
    import subprocess
    import sys

    release = _test_release(tmp_path)
    target = tmp_path / "Church Mɛkra ɔ ŋ" / "EW7 Sidekick"
    shutil.copytree(release, target)
    (target / "app" / "main.py").write_text("app = 'v1'\n", encoding="utf-8")
    (target / "data" / "vault.db").write_bytes(b"KEEP-VAULT")

    env = dict(os.environ, PYTHONUTF8="0", PYTHONIOENCODING="cp1252:strict")
    script = (
        "import sys; from contextlib import nullcontext; "
        "from scripts import package_portable as pp; "
        "pp._upgrade_lock = nullcontext; "
        "raise SystemExit(pp.main(['--source-bundle', sys.argv[1], '--upgrade', sys.argv[2]]))"
    )
    res = subprocess.run(
        [sys.executable, "-c", script, str(release), str(target)],
        cwd=str(PROJECT_ROOT),
        env=env,
        capture_output=True,
        timeout=30,
        check=False,
    )
    assert res.returncode == 0, res.stderr.decode("utf-8", errors="replace")
    assert str(target.resolve()) in res.stdout.decode("utf-8")
    assert (target / "data" / "vault.db").read_bytes() == b"KEEP-VAULT"
    assert (target / "app" / "main.py").read_text(encoding="utf-8") == "app = 'v2'\n"
