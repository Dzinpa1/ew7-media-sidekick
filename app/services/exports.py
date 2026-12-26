"""Local PowerPoint library and recoverable publication of one complete build."""

from __future__ import annotations

import os
import re
import shutil
import stat
import subprocess
import uuid
import zipfile
from collections.abc import Callable
from hashlib import file_digest, sha256
from pathlib import Path
from threading import RLock

from pydantic import BaseModel, Field, ValidationError

from app.config import ConfigManager, require_local_storage
from app.models import (
    ExportConflict,
    ExportOptions,
    GeneratedDeckFile,
    SlideGenerateResponse,
)
from app.services.media_engine import _publish_new, sanitize_filename

DAY = re.compile(r"20[0-9]{2}-[0-9]{2}-[0-9]{2}")
LOCK = RLock()
CHANGED = "The files changed. Refresh service history and check the names before saving again."


class SlideGeneratorError(Exception):
    """Structured error raised by SlideGeneratorService."""

    def __init__(self, message: str, status_code: int = 400) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code


class SaveCopy(ExportOptions, extra="forbid"):
    name: str = Field(min_length=1, max_length=125)


class Details(BaseModel):
    theme: str
    service: str
    slides: int
    kind: str
    stamp: str


class Catalog(BaseModel):
    batch: str = ""
    records: dict[str, Details] = Field(default_factory=dict)


class Change(BaseModel):
    name: str
    before: str
    after: str
    inode: int


class Journal(BaseModel):
    batch: str = Field(pattern=r"^[a-f0-9]{32}$")
    day: str = Field(pattern=r"^(?:20[0-9]{2}-[0-9]{2}-[0-9]{2})?$")
    changes: list[Change] = Field(min_length=1, max_length=40)


def _write(path: Path, data: BaseModel):
    require_local_storage(path.parent, path)
    tmp = path.with_suffix(".tmp")
    require_local_storage(tmp)
    tmp.unlink(missing_ok=True)
    try:
        with tmp.open("xb") as stream:
            stream.write(data.model_dump_json().encode())
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)


def _digest(path: Path) -> str:
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def _hash(value: str) -> str:
    return sha256(value.encode()).hexdigest()


def _safe(name: str) -> bool:
    return (
        name.lower().endswith(".pptx")
        and not name.startswith(("~$", "."))
        and name == sanitize_filename(name, 255)
        and len(name.encode()) <= 255
    )


def _stamp(info: os.stat_result) -> str:
    return f"{info.st_size}:{info.st_mtime_ns}"


def _id(path: Path, info: os.stat_result) -> str:
    return _hash(f"{path}|{info.st_ino}|{info.st_ctime_ns}|{_stamp(info)}")


def _check_deck(path: Path):
    require_local_storage(path.parent, path)
    try:
        with zipfile.ZipFile(path) as archive:
            archive.getinfo("ppt/presentation.xml")
            archive.getinfo("[Content_Types].xml")
    except (zipfile.BadZipFile, KeyError) as exc:
        raise SlideGeneratorError("This file is not a readable PowerPoint presentation.", 422) from exc


def atomic_deliver(src: Path, folder: Path, stem: str, ext: str):
    # Both locations are on the same local volume. Never pick another name
    # after the rollback journal is written, even if Explorer races us.
    _publish_new(src, folder / (stem + ext))


def _launch(path: Path, folder: bool):
    if os.name != "nt":
        raise SlideGeneratorError("Open on a Windows booth PC or choose Download.", 400)
    try:
        if folder:
            os.startfile(str(path.parent))
            return
        import winreg

        key = r"SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths\POWERPNT.EXE"
        for hive in (winreg.HKEY_LOCAL_MACHINE, winreg.HKEY_CURRENT_USER):
            for view in (winreg.KEY_WOW64_64KEY, winreg.KEY_WOW64_32KEY):
                try:
                    with winreg.OpenKey(hive, key, 0, winreg.KEY_READ | view) as app:
                        exe = Path(os.path.expandvars(winreg.QueryValueEx(app, "")[0].strip('"')))
                except FileNotFoundError:
                    continue
                if exe.is_absolute() and exe.name.lower() == "powerpnt.exe" and exe.is_file():
                    subprocess.Popen([str(exe), str(path)], cwd=exe.parent, shell=False)
                    return
        raise FileNotFoundError
    except OSError as exc:
        raise SlideGeneratorError(
            "Could not open the folder." if folder else "Check desktop PowerPoint or choose Download.", 503
        ) from exc


class ExportStore:
    """Only the current export root and its immediate dated directories are visible."""

    def __init__(self, manager: ConfigManager):
        self.manager = manager

    def _state(self):
        root = self.manager.export_folder()
        history = self.manager.data_dir / "export_history"
        store = history / _hash(root.relative_to(self.manager.data_dir).as_posix())[:24]
        return root, store, self._load(root, store)

    def _load(self, root: Path, store: Path) -> Catalog:
        index = store / "catalog.json"
        pending = store / "pending.json"
        require_local_storage(self.manager.data_dir, store.parent, store, index, pending)
        try:
            catalog = Catalog.model_validate_json(index.read_bytes()) if index.exists() else Catalog()
            if pending.exists():
                self._recover(root, store, catalog)
        except (ValidationError, OSError) as exc:
            raise SlideGeneratorError(
                "Close open presentations and retry. If recovery still fails, "
                "preserve the data folder and ask the booth lead for help.",
                503,
            ) from exc
        return catalog

    def recover(self):
        # One server owns the installation. Only clean the export jobs that
        # can no longer be in progress when the server starts.
        with LOCK:
            require_local_storage(self.manager.temp_dir)
            for job in self.manager.temp_dir.glob("slides-*"):
                if re.fullmatch(r"slides-[0-9a-f]{32}", job.name):
                    require_local_storage(job)
                    self.manager.clear_staging(job)
            _, store, _ = self._state()
            if store.exists():
                for path in store.iterdir():
                    if re.fullmatch(r"[a-f0-9]{32}-[0-9]+\.bak|(?:pending|catalog)\.tmp", path.name):
                        require_local_storage(path)
                        path.unlink()

    @staticmethod
    def _recover(root: Path, store: Path, catalog: Catalog):
        pending = store / "pending.json"
        journal = Journal.model_validate_json(pending.read_bytes())
        target = root / journal.day
        require_local_storage(root, target)
        committed = catalog.batch == journal.batch
        for i, item in enumerate(journal.changes):
            if not _safe(item.name):
                raise OSError("Invalid recovery filename")
            dest = target / item.name
            backup = store / f"{journal.batch}-{i}.bak"
            require_local_storage(backup)
            if not committed:
                require_local_storage(dest)
                if dest.exists():
                    current = _digest(dest)
                    if current == item.before:
                        continue
                    if dest.stat().st_ino != item.inode or current != item.after:
                        # A different file appeared before a no-clobber publish.
                        if not item.before and dest.stat().st_ino != item.inode:
                            continue
                        raise OSError("Presentation changed during recovery")
                    if not item.before:
                        dest.unlink()
                        continue
                if item.before:
                    if _digest(backup) != item.before:
                        raise OSError("Incomplete recovery copy")
                    os.replace(backup, dest)
        pending.unlink()
        for i in range(len(journal.changes)):
            (store / f"{journal.batch}-{i}.bak").unlink(missing_ok=True)

    def _entries(self, root: Path, catalog: Catalog):
        folders = [root]
        for item in root.iterdir():
            if (
                DAY.fullmatch(item.name)
                and not item.is_symlink()
                and not item.is_junction()
                and item.is_dir()
            ):
                folders.append(item)
        for folder in folders:
            require_local_storage(root, folder)
            for path in folder.iterdir():
                if not _safe(path.name):
                    continue
                try:
                    require_local_storage(path)
                    if not path.is_file():
                        continue
                    info = path.stat()
                except OSError:
                    continue
                detail = catalog.records.get(path.relative_to(root).as_posix())
                yield (
                    path,
                    {
                        "id": _id(path, info),
                        "filename": path.name,
                        "modified": info.st_mtime,
                        "day": folder.name if folder != root else "",
                        "size": info.st_size,
                        "theme": detail.theme if detail else "",
                        "service": detail.service if detail else "",
                        "slide_count": detail.slides if detail and detail.stamp == _stamp(info) else 0,
                        "deck_type": detail.kind if detail else "combined",
                    },
                )

    def search(self, query: str, day: str, offset: int):
        with LOCK:
            root, _, catalog = self._state()
            words = query.casefold().split()
            rows = []
            for _, row in self._entries(root, catalog):
                if day and day != row["day"]:
                    continue
                haystack = " ".join(row[k] for k in ("day", "theme", "service", "filename")).casefold()
                if all(word in haystack for word in words):
                    rows.append(row)
            rows.sort(key=lambda row: (row["modified"], row["filename"]), reverse=True)
            return {"files": rows[offset : offset + 40], "total": len(rows)}

    def _lookup(self, key: str):
        root, _, catalog = self._state()
        for path, row in self._entries(root, catalog):
            if key == row["id"]:
                _check_deck(path)
                if _id(path, path.stat()) == key:
                    return path, row
        raise SlideGeneratorError("Presentation moved or changed. Refresh service history.", 404)

    def download(self, key: str):
        with LOCK:
            path, _ = self._lookup(key)
            stream = path.open("rb")
            try:
                # Compare handles with handles and paths with paths. A Windows
                # descriptor and Path.stat() can expose different file metadata.
                require_local_storage(path.parent, path)
                with path.open("rb") as current:
                    if (not os.path.sameopenfile(stream.fileno(), current.fileno())
                            or _id(path, path.stat()) != key):
                        raise SlideGeneratorError(CHANGED, 409)
            except BaseException:
                stream.close()
                raise
            return path.name, stream

    def launch(self, key: str, folder: bool):
        with LOCK:
            path, _ = self._lookup(key)
            _launch(path, folder)

    def copy(self, key: str, options: SaveCopy):
        with LOCK:
            path, row = self._lookup(key)
            stem = re.sub(r"(?i)\.pptx$", "", options.name.strip())
            if not stem or sanitize_filename(stem, 120) != stem or not _safe(stem + ".pptx"):
                raise SlideGeneratorError(
                    "Enter a valid Windows filename without folders or special characters.", 422
                )
            if stem.casefold() == path.stem.casefold():
                raise SlideGeneratorError("Choose a different name for your copy.", 422)

            def build(_, staged):
                shutil.copyfile(path, staged)
                if _id(path, path.stat()) != key:
                    raise SlideGeneratorError(CHANGED, 409)

            return self.save(
                path.parent,
                [(row["deck_type"], stem, row["slide_count"])],
                options,
                row["service"],
                row["theme"] or path.stem,
                build,
            )

    def save(
        self,
        folder: Path,
        items: list[tuple[str, str, int]],
        options: ExportOptions,
        service: str,
        theme: str,
        build: Callable,
        deliver=atomic_deliver,
    ):
        with LOCK:
            root, store, catalog = self._state()
            if folder != root and (folder.parent != root or not DAY.fullmatch(folder.name)):
                raise SlideGeneratorError("The export folder changed. Review your settings.", 409)
            require_local_storage(folder, self.manager.temp_dir)
            names = [stem + ".pptx" for _, stem, _ in items]
            if not all(map(_safe, names)) or len(set(map(str.casefold, names))) != len(names):
                raise SlideGeneratorError("Use a shorter, unique presentation name.", 422)
            original = [folder / n for n in names]
            require_local_storage(*original)
            existing = [p for p in original if p.exists()]
            if any(not stat.S_ISREG(p.stat().st_mode) for p in existing):
                raise SlideGeneratorError("A folder or device uses that name. Choose another name.", 409)
            before = {}
            if options.on_conflict != "version":
                try:
                    before = {p.name: _digest(p) for p in existing}
                except PermissionError as exc:
                    if options.on_conflict == "ask":
                        return SlideGenerateResponse(
                            files=[],
                            conflict=ExportConflict(filenames=[p.name for p in existing], confirmation=""),
                        )
                    raise SlideGeneratorError("Close the open file or choose New version.", 423) from exc
                token = _hash(repr((folder, names, before, [_id(p, p.stat()) for p in existing])))
                if existing and options.on_conflict == "ask":
                    if any((folder / ("~$" + p.name)).exists() for p in existing):
                        token = ""
                    return SlideGenerateResponse(
                        files=[],
                        conflict=ExportConflict(filenames=[p.name for p in existing], confirmation=token),
                    )
                if options.on_conflict == "replace":
                    if not existing or token != options.confirmation:
                        raise SlideGeneratorError(CHANGED, 409)
                    for p in existing:
                        _check_deck(p)
                        if (folder / ("~$" + p.name)).exists():
                            raise SlideGeneratorError(
                                "Close the presentation in PowerPoint and try again.", 423
                            )
            if existing and options.on_conflict == "version":
                for number in range(2, 10001):
                    candidates = [f"{p.stem} ({number}).pptx" for p in original]
                    if not all(map(_safe, candidates)):
                        raise SlideGeneratorError(
                            "Shorten the filename to leave room for a version number.", 422
                        )
                    if not any(os.path.lexists(folder / n) for n in candidates):
                        names = candidates
                        break
                else:
                    raise SlideGeneratorError("Choose a new presentation name.", 409)

            batch = uuid.uuid4().hex
            job = self.manager.temp_dir / ("slides-" + batch)
            pending = store / "pending.json"
            changes = []
            files = []
            try:
                job.mkdir(parents=True)
                for i, name in enumerate(names):
                    staged = job / f"{i}.pptx"
                    build(i, staged)
                    with staged.open("rb+") as output:
                        os.fsync(output.fileno())
                    changes.append(
                        Change(
                            name=name,
                            before=before.get(name, ""),
                            after=_digest(staged),
                            inode=staged.stat().st_ino,
                        )
                    )
                store.mkdir(parents=True, exist_ok=True)
                folder.mkdir(parents=True, exist_ok=True)
                require_local_storage(folder, store.parent, store)
                for i, change in enumerate(changes):
                    if change.before:
                        dest = folder / change.name
                        require_local_storage(dest)
                        backup = store / f"{batch}-{i}.bak"
                        with dest.open("rb") as original_stream, backup.open("xb") as recovery_stream:
                            shutil.copyfileobj(original_stream, recovery_stream)
                            recovery_stream.flush()
                            os.fsync(recovery_stream.fileno())
                        shutil.copystat(dest, backup)
                        if _digest(backup) != change.before:
                            raise SlideGeneratorError(CHANGED, 409)
                _write(
                    pending, Journal(batch=batch, day="" if folder == root else folder.name, changes=changes)
                )
                for i, change in enumerate(changes):
                    kind, _, count = items[i]
                    staged = job / f"{i}.pptx"
                    dest = folder / change.name
                    require_local_storage(folder, dest)
                    if change.before:
                        if (folder / ("~$" + dest.name)).exists():
                            raise SlideGeneratorError("Close the presentation and retry.", 423)
                        if _digest(dest) != change.before:
                            raise SlideGeneratorError(CHANGED, 409)
                        os.replace(staged, dest)
                    else:
                        deliver(staged, folder, dest.stem, ".pptx")
                    info = dest.stat()
                    files.append(
                        GeneratedDeckFile(
                            id=_id(dest, info),
                            deck_type=kind,
                            filename=dest.name,
                            path=str(dest),
                            slide_count=count,
                        )
                    )
                    rel_key = dest.relative_to(root).as_posix()
                    if change.before:
                        # Case folding alone cannot establish file identity. A second
                        # presentation with an equivalent spelling may still exist.
                        folded = rel_key.casefold()
                        aliases = {k for k in catalog.records if k != rel_key and k.casefold() == folded}
                        if aliases:
                            live = {p.relative_to(root).as_posix() for p in folder.iterdir()}
                            for stale in aliases - live:
                                del catalog.records[stale]
                    catalog.records[rel_key] = Details(
                        theme=theme, service=service, slides=count, kind=kind, stamp=_stamp(info)
                    )
                catalog.batch = batch
                _write(store / "catalog.json", catalog)
            except OSError as exc:
                raise SlideGeneratorError(
                    "Could not save. Check free space, close open presentations and retry.", 423
                ) from exc
            finally:
                self.manager.clear_staging(job)
                if pending.exists():
                    self._load(root, store)
                else:
                    for i in range(len(changes)):
                        (store / f"{batch}-{i}.bak").unlink(missing_ok=True)
            return SlideGenerateResponse(files=files)
