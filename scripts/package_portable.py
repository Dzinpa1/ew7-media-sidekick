"""Build a self-contained portable Windows USB release of EasyWorship 7 Media Sidekick.

Usage:
    .venv\\Scripts\\python.exe scripts\\package_portable.py
    .venv\\Scripts\\python.exe scripts\\package_portable.py --upgrade C:\\EW7-Sidekick
    .venv\\Scripts\\python.exe scripts\\package_portable.py --embed-zip path\\to\\python-3.12.10-embed-amd64.zip
"""

from __future__ import annotations

import argparse
import ctypes
import hashlib
import os
import shutil
import subprocess
import sys
import tempfile
import urllib.request
import uuid
import zipfile
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

PYTHON_EMBED_VERSION = "3.12.10"
PYTHON_EMBED_FILENAME = f"python-{PYTHON_EMBED_VERSION}-embed-amd64.zip"
PYTHON_EMBED_URL = f"https://www.python.org/ftp/python/{PYTHON_EMBED_VERSION}/{PYTHON_EMBED_FILENAME}"

REQUIRED_BINARIES = ("yt-dlp.exe", "deno.exe", "ffmpeg.exe", "ffprobe.exe")
REQUIRED_REFERENCE_ASSETS = (
    "IPHC_Prayer_Points_6_Slides_New Template.pptx",
    "kjv_bible.json",
)
REQUIRED_TOP_FILES = (
    "start_sidekick.bat",
    "start_sidekick_console.bat",
    "stop_sidekick.bat",
    "create_desktop_shortcut.bat",
    "update_sidekick.bat",
    "README.md",
    "README_CHURCH_BOOTH.md",
)
REQUIRED_DOC_FILES = (
    "docs/USER_GUIDE.md",
    "docs/DEPLOYMENT_GUIDE.md",
    "docs/TECHNICAL_REFERENCE.md",
    "docs/EW7_REHEARSAL.html",
)
UPGRADE_DIRS = ("app", "static", "bin", "runtime", "reference_v1_1", "docs")
UPGRADE_FILES = (
    "start_sidekick.bat",
    "start_sidekick_console.bat",
    "stop_sidekick.bat",
    "create_desktop_shortcut.bat",
    "update_sidekick.bat",
    "README.md",
    "README_CHURCH_BOOTH.md",
    "VERSION.txt",
    "SHA256SUMS",
    "package_portable.py",
)

# Top-level importable packages/modules verified inside runtime/Lib/site-packages
REQUIRED_RUNTIME_PACKAGES = (
    "fastapi",
    "uvicorn",
    "pydantic",
    "httpx",
    "bs4",
    "ddgs",
    "pypdf",
    "pptx",
    "PIL",
    "python_multipart",
    "annotated_doc", "annotated_types", "anyio", "certifi", "click", "colorama",
    "h11", "httpcore", "idna", "lxml", "opentelemetry", "primp", "pydantic_core",
    "soupsieve", "starlette", "typing_extensions", "typing_inspection", "xlsxwriter",
)

# Dev/test packages excluded when staging site-packages from .venv
EXCLUDED_SITE_PREFIXES = (
    "pip",
    "setuptools",
    "wheel",
    "pkg_resources",
    "pytest",
    "_pytest",
    "pluggy",
    "iniconfig",
    "pygments",
    "httpx2",
    "httpcore2",
    "truststore",
    "ruff",
    "playwright",
    "__pycache__",
)

FORBIDDEN_BUNDLE_PATHS = (
    ".git",
    ".venv",
    "tests",
    ".pytest_cache",
    "dist",
    ".build_cache",
    "data/dev_ew7",
    "data/vault.db",
    "data/vault.db-wal",
    "data/vault.db-shm",
    "data/config.json",
    "data/slide_config.json",
    "data/corrections.txt",
    "data/bible_cache.json",
    "data/exports",
    "data/templates",
)


class PackagingError(RuntimeError):
    """Raised when required binaries, assets, or runtime dependencies fail validation."""


def _copy_ignore_pycache(_dir: str, names: list[str]) -> set[str]:
    return {n for n in names if n == "__pycache__" or n.endswith((".pyc", ".pyo"))}


def _is_excluded_site_entry(name: str) -> bool:
    low = name.lower()
    if low == "__pycache__" or low.endswith((".pyc", ".pyo")):
        return True
    for prefix in EXCLUDED_SITE_PREFIXES:
        if low == prefix or low.startswith(f"{prefix}-") or low.startswith(f"{prefix}."):
            return True
    return False


def _check_entry(path: Path, *, allow_shared_files: bool = False) -> None:
    if path.is_symlink() or path.is_junction():
        raise PackagingError(f"Refusing redirected release path: {path}")
    if not allow_shared_files and path.is_file() and path.stat().st_nlink > 1:
        raise PackagingError(f"Refusing shared release file: {path}")


def _check_root(path: Path) -> None:
    # Check before resolve() can erase a junction, including an alias above the target.
    path = path.absolute()
    for part in (*reversed(path.parents), path):
        _check_entry(part)


def _check_tree(root: Path, *, allow_shared_files: bool = False) -> None:
    _check_entry(root, allow_shared_files=allow_shared_files)
    if root.is_dir():
        # Check entries before descending, including Windows directory junctions.
        for child in root.iterdir():
            _check_tree(child, allow_shared_files=allow_shared_files)
    elif not root.is_file():
        raise PackagingError(f"Invalid release entry: {root}")


def validate_source_tree(project_root: Path) -> None:
    """Fail loudly if any required source folder, binary, or default asset is missing or empty."""
    for directory in ("bin", "reference_v1_1", "docs", ".venv", ".venv/Lib", ".build_cache"):
        _check_entry(project_root / directory)
    for folder in ("app", "static"):
        p = project_root / folder
        if not p.is_dir():
            raise PackagingError(f"Required directory missing: {p}")
        _check_tree(p)

    for filename in REQUIRED_TOP_FILES:
        p = project_root / filename
        _check_entry(p)
        if not p.is_file() or p.stat().st_size == 0:
            raise PackagingError(f"Required top-level file missing or empty: {p}")

    for doc_rel in REQUIRED_DOC_FILES:
        p = project_root / doc_rel
        _check_entry(p)
        if not p.is_file() or p.stat().st_size == 0:
            raise PackagingError(f"Required documentation file missing or empty: {p}")

    for binary in REQUIRED_BINARIES:
        p = project_root / "bin" / binary
        _check_entry(p)
        if not p.is_file() or p.stat().st_size == 0:
            raise PackagingError(f"Required portable binary missing or empty: {p}")

    for asset in REQUIRED_REFERENCE_ASSETS:
        p = project_root / "reference_v1_1" / asset
        _check_entry(p)
        if not p.is_file() or p.stat().st_size == 0:
            raise PackagingError(f"Required default reference asset missing or empty: {p}")


def ensure_embed_zip(cache_dir: Path, embed_zip_override: Path | None = None) -> Path:
    """Return path to Windows Embeddable Python 3.12 zip, downloading once to cache if needed."""
    if embed_zip_override is not None:
        resolved = embed_zip_override.resolve()
        if not resolved.is_file() or resolved.stat().st_size == 0:
            raise PackagingError(f"Specified embeddable Python zip missing or empty: {resolved}")
        return resolved

    cache_dir.mkdir(parents=True, exist_ok=True)
    cached = cache_dir / PYTHON_EMBED_FILENAME
    _check_entry(cached)
    if cached.is_file() and cached.stat().st_size > 0:
        return cached

    tmp = cache_dir / f"{PYTHON_EMBED_FILENAME}.{uuid.uuid4().hex}.tmp"
    print(f"Downloading official Embeddable Python {PYTHON_EMBED_VERSION} -> {cached} ...")
    try:
        req = urllib.request.Request(
            PYTHON_EMBED_URL,
            headers={"User-Agent": "EW7-Sidekick-Packager/1.0"},
        )
        with urllib.request.urlopen(req, timeout=120) as resp, tmp.open("xb") as out:
            shutil.copyfileobj(resp, out)
        if tmp.stat().st_size == 0:
            raise PackagingError("Downloaded Embeddable Python zip was empty.")
        os.replace(tmp, cached)
        return cached
    except Exception as exc:
        if tmp.exists():
            try:
                tmp.unlink()
            except OSError:
                pass
        raise PackagingError(f"Failed to download Embeddable Python {PYTHON_EMBED_VERSION}: {exc}") from exc


def _configure_embed_pth(runtime_dir: Path) -> None:
    """Configure python312._pth so embeddable Python sees Lib\\site-packages and bundle root (..)."""
    pth_files = sorted(runtime_dir.glob("python*._pth"))
    if not pth_files:
        pth_path = runtime_dir / "python312._pth"
        zip_name = "python312.zip"
    else:
        pth_path = pth_files[0]
        existing = pth_path.read_text(encoding="utf-8").splitlines()
        zip_name = next((ln.strip() for ln in existing if ln.strip().endswith(".zip")), "python312.zip")

    lines = [
        zip_name,
        ".",
        r"Lib\site-packages",
        "..",
        "import site",
        "",
    ]
    pth_path.write_text("\n".join(lines), encoding="utf-8")


def _verify_runtime_packages(site_packages: Path) -> None:
    """Confirm every required runtime dependency is present and non-empty."""
    missing: list[str] = []
    for pkg in REQUIRED_RUNTIME_PACKAGES:
        pkg_dir = site_packages / pkg
        pkg_file = site_packages / f"{pkg}.py"
        if pkg_dir.is_dir() and any(pkg_dir.iterdir()):
            continue
        if pkg_file.is_file() and pkg_file.stat().st_size > 0:
            continue
        missing.append(pkg)

    if missing:
        raise PackagingError(
            "Portable runtime is missing required Python dependencies in Lib/site-packages: "
            + ", ".join(missing)
        )


def install_portable_runtime(
    embed_zip: Path,
    runtime_dir: Path,
    *,
    venv_site_packages: Path | None = None,
    pip_install: bool = False,
    requirements_path: Path | None = None,
    pip_exe: Path | None = None,
    verify_packages: bool = True,
) -> None:
    """Extract embeddable Python 3.12, patch ._pth, and populate Lib/site-packages."""
    if runtime_dir.exists():
        shutil.rmtree(runtime_dir)
    runtime_dir.mkdir(parents=True, exist_ok=True)

    try:
        with zipfile.ZipFile(embed_zip, "r") as zf:
            zf.extractall(runtime_dir)
    except zipfile.BadZipFile as exc:
        raise PackagingError(f"Invalid embeddable Python zip archive: {embed_zip}") from exc

    for runtime_bin in ("python.exe", "pythonw.exe"):
        exe_path = runtime_dir / runtime_bin
        if not exe_path.is_file() or exe_path.stat().st_size == 0:
            raise PackagingError(f"Embeddable runtime missing {runtime_bin} after extraction: {exe_path}")

    _configure_embed_pth(runtime_dir)
    site_packages = runtime_dir / "Lib" / "site-packages"
    site_packages.mkdir(parents=True, exist_ok=True)

    if pip_install:
        if not pip_exe or not pip_exe.is_file():
            raise PackagingError(f"pip executable not found for --pip-install: {pip_exe}")
        if not requirements_path or not requirements_path.is_file():
            raise PackagingError(f"requirements.txt not found: {requirements_path}")
        res = subprocess.run(
            [
                str(pip_exe),
                "install",
                "--target",
                str(site_packages),
                "--no-user",
                "--no-compile",
                "--prefer-binary",
                "-r",
                str(requirements_path),
            ],
            timeout=300,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
        if res.returncode != 0:
            raise PackagingError(f"pip install --target failed:\n{res.stderr or res.stdout}")
    else:
        if venv_site_packages is None or not venv_site_packages.is_dir():
            raise PackagingError(
                f"Virtual environment site-packages directory not found: {venv_site_packages}"
            )
        _check_entry(venv_site_packages)
        for entry in venv_site_packages.iterdir():
            if _is_excluded_site_entry(entry.name):
                continue
            _check_tree(entry, allow_shared_files=True)
            dest = site_packages / entry.name
            if entry.is_dir():
                shutil.copytree(entry, dest, ignore=_copy_ignore_pycache)
            elif entry.is_file():
                shutil.copy2(entry, dest)

    if pip_install:
        for entry in site_packages.iterdir():
            if _is_excluded_site_entry(entry.name) or entry.name.lower() == "bin":
                if entry.is_dir():
                    shutil.rmtree(entry)
                else:
                    entry.unlink()
    if verify_packages:
        _verify_runtime_packages(site_packages)


def _git_version_label(project_root: Path) -> str:
    try:
        res = subprocess.run(
            ["git", "describe", "--tags", "--always", "--dirty"],
            cwd=str(project_root),
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
        if res.returncode == 0 and res.stdout.strip():
            return res.stdout.strip()
    except (OSError, subprocess.TimeoutExpired):
        pass
    return "portable"


def audit_bundle(bundle_dir: Path) -> None:
    """Verify bundle integrity and confirm zero dev/test/runtime data leaked into the release."""
    for rel in FORBIDDEN_BUNDLE_PATHS:
        leaked = bundle_dir / rel
        if leaked.exists():
            raise PackagingError(f"Forbidden dev/runtime artifact leaked into bundle: {leaked}")

    for pycache in bundle_dir.rglob("__pycache__"):
        raise PackagingError(f"Forbidden __pycache__ leaked into bundle: {pycache}")

    required_checks = [
        bundle_dir / "runtime" / "python.exe",
        bundle_dir / "runtime" / "pythonw.exe",
        bundle_dir / "app" / "main.py",
        bundle_dir / "app" / "desktop.py",
        bundle_dir / "static" / "index.html",
        bundle_dir / "static" / "styles.css",
        bundle_dir / "static" / "app.js",
        bundle_dir / "static" / "exports.js",
        bundle_dir / "static" / "exports.css",
        bundle_dir / "app" / "services" / "exports.py",
        bundle_dir / "static" / "designer.js",
        bundle_dir / "static" / "designer.css",
        bundle_dir / "app" / "services" / "designer.py",
        bundle_dir / "static" / "scripture.js",
        bundle_dir / "static" / "scripture.css",
        bundle_dir / "app" / "services" / "scripture.py",
        bundle_dir / "static" / "sidekick.ico",
        bundle_dir / "static" / "favicon.svg",
        bundle_dir / "static" / "horizon.svg",
        bundle_dir / "static" / "fonts" / "Inter-LICENSE.txt",
        bundle_dir / "static" / "fonts" / "inter-latin-wght-normal.woff2",
        bundle_dir / "static" / "fonts" / "inter-latin-ext-wght-normal.woff2",
        bundle_dir / "VERSION.txt",
        *(bundle_dir / f for f in REQUIRED_TOP_FILES),
        *(bundle_dir / d for d in REQUIRED_DOC_FILES),
        *(bundle_dir / "bin" / b for b in REQUIRED_BINARIES),
        *(bundle_dir / "reference_v1_1" / a for a in REQUIRED_REFERENCE_ASSETS),
    ]
    for path in required_checks:
        if not path.is_file() or path.stat().st_size == 0:
            raise PackagingError(f"Bundle verification failed — missing or empty file: {path}")

    for empty_dir in ("data", "temp"):
        d = bundle_dir / empty_dir
        if not d.is_dir():
            raise PackagingError(f"Bundle missing required empty directory: {d}")
        if any(d.iterdir()):
            raise PackagingError(f"Bundle directory must be empty for clean USB deploy: {d}")


def _digest(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def manifest(root: Path) -> str:
    entries = []
    for name in (*UPGRADE_DIRS, *UPGRADE_FILES):
        if name == "SHA256SUMS":
            continue
        path = root / name
        if path.is_symlink() or path.is_junction():
            raise PackagingError(f"Linked bundle entry: {name}")
        for entry in sorted(path.rglob("*")) if path.is_dir() else [path]:
            if entry.is_symlink() or entry.is_junction():
                raise PackagingError(f"Linked bundle entry: {entry.name}")
            if entry.is_file():
                entries.append(f"{_digest(entry)}  {entry.relative_to(root).as_posix()}\n")
    return "".join(entries)


def verify_bundle(root: Path) -> None:
    _check_root(root)
    unexpected = {p.name for p in root.iterdir()} - {*UPGRADE_FILES, *UPGRADE_DIRS, "temp", "data"}
    if unexpected:
        raise PackagingError("Unexpected files in the release root. Use a clean release folder.")
    _check_tree(root)
    audit_bundle(root)
    _verify_runtime_packages(root / "runtime/Lib/site-packages")
    for name in ("SHA256SUMS", "package_portable.py"):
        if not (root / name).is_file():
            raise PackagingError(f"Missing release file: {name}. Build to a fresh directory.")
    if (root / "SHA256SUMS").read_bytes() != manifest(root).encode("utf-8"):
        raise PackagingError("USB files changed. Rebuild or recopy the clean release.")


def build_portable_bundle(
    project_root: Path,
    output_dir: Path,
    *,
    embed_zip: Path | None = None,
    pip_install: bool = False,
    verify_packages: bool = True,
) -> Path:
    _check_root(project_root)
    _check_root(output_dir)
    root, out = project_root.resolve(), output_dir.resolve()
    if (
        root.is_relative_to(out)
        or (out.is_relative_to(root) and not out.is_relative_to(root / "dist"))
        or any(part.casefold() in {"data", "reference_v1_1"} for part in out.parts)
    ):
        raise PackagingError("Choose an isolated release directory outside the source or under dist.")
    validate_source_tree(root)
    if out.exists() and any(out.iterdir()):
        verify_bundle(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent, prefix=".build-") as work:
        stage = Path(work) / "release"
        _assemble(root, stage, embed_zip=embed_zip, pip_install=pip_install, verify_packages=verify_packages)
        shutil.copy2(Path(__file__), stage / "package_portable.py")
        (stage / "SHA256SUMS").write_text(manifest(stage), encoding="utf-8", newline="\n")
        verify_bundle(stage)
        previous = Path(work) / "previous"
        if out.exists():
            out.rename(previous)
        try:
            stage.rename(out)
        except OSError:
            if previous.exists():
                previous.rename(out)
            raise
    return out


def _assemble(
    project_root: Path,
    output_dir: Path,
    *,
    embed_zip: Path | None = None,
    pip_install: bool = False,
    verify_packages: bool = True,
) -> Path:
    """Assemble a clean, verified portable USB release at output_dir."""
    root = project_root.resolve()
    out = output_dir.resolve()
    validate_source_tree(root)

    resolved_embed = ensure_embed_zip(root / ".build_cache", embed_zip_override=embed_zip)

    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True, exist_ok=True)

    # Copy application code & static UI (zero __pycache__)
    shutil.copytree(root / "app", out / "app", ignore=_copy_ignore_pycache)
    shutil.copytree(root / "static", out / "static", ignore=_copy_ignore_pycache)

    # Copy strictly required portable binaries
    (out / "bin").mkdir(parents=True, exist_ok=True)
    for binary in REQUIRED_BINARIES:
        shutil.copy2(root / "bin" / binary, out / "bin" / binary)

    # Copy strictly required read-only reference_v1_1 default assets
    (out / "reference_v1_1").mkdir(parents=True, exist_ok=True)
    for asset in REQUIRED_REFERENCE_ASSETS:
        shutil.copy2(root / "reference_v1_1" / asset, out / "reference_v1_1" / asset)

    # Copy launchers & church documentation
    for filename in REQUIRED_TOP_FILES:
        shutil.copy2(root / filename, out / filename)
    for doc_rel in REQUIRED_DOC_FILES:
        dest_doc = out / doc_rel
        dest_doc.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(root / doc_rel, dest_doc)

    # Write VERSION.txt metadata
    ts = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    version_text = (
        f"EasyWorship 7 Media Sidekick (Portable Windows Release)\n"
        f"Build: {_git_version_label(root)}\n"
        f"Python: {PYTHON_EMBED_VERSION} (Embeddable amd64)\n"
        f"Built UTC: {ts}\n"
    )
    (out / "VERSION.txt").write_text(version_text, encoding="utf-8")

    # Create clean empty /data and /temp directories
    (out / "data").mkdir(parents=True, exist_ok=True)
    (out / "temp").mkdir(parents=True, exist_ok=True)

    # Stage portable Python 3.12 runtime + verified site-packages
    install_portable_runtime(
        resolved_embed,
        out / "runtime",
        venv_site_packages=root / ".venv" / "Lib" / "site-packages",
        pip_install=pip_install,
        requirements_path=root / "requirements.txt",
        pip_exe=root / ".venv" / "Scripts" / "pip.exe",
        verify_packages=verify_packages,
    )

    audit_bundle(out)
    return out


def upgrade_installation(
    bundle_dir: Path,
    target_dir: Path,
    *,
    create_backup: bool = True,
) -> Path | None:
    """Update an existing church PC installation while strictly preserving <target_dir>/data/."""
    _check_root(bundle_dir)
    _check_root(target_dir)
    src = bundle_dir.resolve()
    dst = target_dir.resolve()

    if (
        src.is_relative_to(dst)
        or dst.is_relative_to(src)
        or any(part.casefold() in {"data", "reference_v1_1"} for part in dst.parts)
        or not (dst / "app/main.py").is_file()
        or not (dst / "data").is_dir()
    ):
        raise PackagingError("Choose a separate, existing Sidekick installation containing app and data.")
    verify_bundle(src)
    names = [*UPGRADE_DIRS, *UPGRADE_FILES]
    for name in (*names, "data"):
        part = dst / name
        _check_entry(part)
    # Leave all existing reference assets in place, including originals from older builds.
    if (dst / "reference_v1_1").exists():
        names.remove("reference_v1_1")
        for asset in REQUIRED_REFERENCE_ASSETS:
            path = dst / "reference_v1_1" / asset
            _check_entry(path)
            if (
                not path.is_file()
                or path.is_symlink()
                or _digest(path) != _digest(src / "reference_v1_1" / asset)
            ):
                raise PackagingError(
                    "Reference assets differ. Use a fresh installation and restore data separately."
                )

    backup = dst.parent / f"{dst.name}_BACKUP"
    if backup.exists() or backup.is_symlink():
        backup = backup.with_name(f"{backup.name}_{uuid.uuid4().hex[:8]}")
    with tempfile.TemporaryDirectory(dir=dst.parent, prefix=".upgrade-") as work:
        stage = Path(work)
        for name in names:
            source = src / name
            if source.is_dir():
                shutil.copytree(source, stage / name)
            else:
                shutil.copy2(source, stage / name)
        # Verify the staged bytes before touching the live code.
        if "reference_v1_1" not in names:
            shutil.copytree(src / "reference_v1_1", stage / "reference_v1_1")
        for folder in ("data", "temp"):
            (stage / folder).mkdir()
        verify_bundle(stage)
        backup.mkdir()
        moved, installed = [], []
        try:
            for name in names:
                if (dst / name).exists():
                    (dst / name).rename(backup / name)
                    moved.append(name)
                (stage / name).rename(dst / name)
                installed.append(name)
        except OSError as exc:
            try:
                for name in reversed(installed):
                    (dst / name).rename(stage / name)
                for name in reversed(moved):
                    (backup / name).rename(dst / name)
            except OSError as recovery:
                raise PackagingError(
                    f"Rollback incomplete. Keep the backup at {backup} and restore missing code folders."
                ) from recovery
            raise PackagingError("Upgrade rolled back. Close Sidekick and retry.") from exc
    if not create_backup:
        shutil.rmtree(backup)
        return None
    return backup


@contextmanager
def _upgrade_lock():
    """Hold the desktop/console mutex throughout a Windows CLI upgrade."""
    if os.name != "nt":
        yield
        return
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.CreateMutexW.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_wchar_p]
    kernel.CreateMutexW.restype = ctypes.c_void_p
    kernel.CloseHandle.argtypes = [ctypes.c_void_p]
    mutex = kernel.CreateMutexW(None, 0, r"Local\EW7MediaSidekick_SingleInstance")
    error = ctypes.get_last_error()
    if not mutex:
        raise PackagingError(f"Cannot check whether Sidekick is active (Windows error {error}).")
    try:
        if error == 183:  # ERROR_ALREADY_EXISTS
            raise PackagingError("Exit Sidekick from the tray and close any Sidekick consoles first.")
        yield
    finally:
        kernel.CloseHandle(mutex)


def smoke_windows_release(root: Path) -> None:
    """Exercise only an already verified, trusted Windows release, without starting a booth."""
    if os.name != "nt":
        raise PackagingError("Run the portable runtime smoke check on Windows.")
    root = root.resolve()
    imports = (
        "import sys, pathlib, sqlite3, ssl, app.main, app.desktop, primp, lxml.etree, PIL.Image, pptx, pypdf; "
        "assert sys.version_info[:2] == (3, 12); "
        "assert pathlib.Path(app.main.__file__).resolve() == pathlib.Path('app/main.py').resolve(); "
        "assert sqlite3.connect(':memory:').execute('SELECT 1').fetchone() == (1,)"
    )
    commands = [
        [root / "runtime/python.exe", "-B", "-c", imports],
        [root / "bin/yt-dlp.exe", "--ignore-config", "--version"],
        [root / "bin/deno.exe", "--version"],
        [root / "bin/ffmpeg.exe", "-version"],
        [root / "bin/ffprobe.exe", "-version"],
    ]
    for cmd in commands:
        proc = subprocess.run(cmd, cwd=root, capture_output=True, text=True, encoding="utf-8",
                              errors="replace", timeout=30, check=False)
        if proc.returncode:
            raise PackagingError(f"{cmd[0].name} failed verification: {(proc.stderr or proc.stdout)[-800:]}")
        print(f"[OK] {cmd[0].name} started.")
    verify_bundle(root)


def _configure_console_streams() -> None:
    """Emit UTF-8 even when Windows would encode redirected paths as CP1252."""
    for stream in (sys.stdout, sys.stderr):
        if stream is not None and hasattr(stream, "reconfigure"):
            try:
                stream.reconfigure(encoding="utf-8", errors="backslashreplace")
            except (OSError, ValueError):
                pass


def main(argv: list[str] | None = None) -> int:
    _configure_console_streams()
    parser = argparse.ArgumentParser(
        description="Build or upgrade a self-contained portable Windows release of EW7 Media Sidekick."
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=None,
        help="Output bundle directory (default: dist/EW7-Sidekick).",
    )
    parser.add_argument(
        "--embed-zip",
        type=Path,
        default=None,
        help="Optional local path to python-3.12.10-embed-amd64.zip.",
    )
    parser.add_argument(
        "--pip-install",
        action="store_true",
        help="Install packages into runtime via pip --target instead of copying verified .venv site-packages.",
    )
    parser.add_argument("--smoke", action="store_true",
                        help="With --verify, run the trusted release's Windows runtime and tool checks.")
    parser.add_argument("--verify", type=Path, help="Check a clean USB release before installation.")
    parser.add_argument(
        "--upgrade",
        type=Path,
        default=None,
        help="Upgrade an existing church PC installation directory while strictly preserving /data/.",
    )
    parser.add_argument(
        "--source-bundle",
        type=Path,
        default=None,
        help="Use an already-built portable bundle directory when running --upgrade.",
    )
    args = parser.parse_args(argv)

    project_root = Path(__file__).resolve().parent.parent
    output_dir = args.output or (project_root / "dist" / "EW7-Sidekick")

    try:
        if args.smoke and not args.verify:
            raise PackagingError("Use --smoke with --verify and a trusted clean release.")
        if args.verify:
            verify_bundle(args.verify)
            if args.smoke:
                smoke_windows_release(args.verify)
            print("[OK] Clean release and SHA-256 manifest verified.")
            return 0
        if args.upgrade is not None:
            if not args.source_bundle and (
                args.upgrade.resolve().is_relative_to(output_dir.resolve())
                or output_dir.resolve().is_relative_to(args.upgrade.resolve())
            ):
                raise PackagingError("Build output and installation must be separate.")
            bundle_dir = (
                args.source_bundle
                if args.source_bundle is not None
                else build_portable_bundle(
                    project_root,
                    output_dir,
                    embed_zip=args.embed_zip,
                    pip_install=args.pip_install,
                )
            )
            with _upgrade_lock():
                backup = upgrade_installation(bundle_dir, args.upgrade)
            print(f"[OK] Upgraded {args.upgrade.resolve()} (preserved /data/).")
            if backup:
                print(f"[OK] Backup saved to {backup}.")
        else:
            bundle_dir = build_portable_bundle(
                project_root,
                output_dir,
                embed_zip=args.embed_zip,
                pip_install=args.pip_install,
            )
            print(f"[OK] Portable USB bundle ready at: {bundle_dir}")
        return 0
    except (PackagingError, OSError, subprocess.TimeoutExpired) as exc:
        print(f"[ERROR] {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
