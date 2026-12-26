"""Presentation retrieval, consent, isolation and recovery on the real filesystem."""

import json
import os
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from pptx import Presentation

from app.config import ConfigManager
from app.main import create_app
from app.models import AppSettings
from app.services import exports

API = "/api/slides/"
HISTORY = API + "exports"
GENERATE = API + "generate"
DAY = "2026-12-06"
REQUEST = {
    "service_date": DAY,
    "service_name": "Morning",
    "deck_name": "IPHC",
    "theme": "Mɛkra Ɔhene ŋ",
    "slides": [{"type": "confession", "body": "We give thanks."}],
    "on_conflict": "ask",
}
SPLIT = dict(REQUEST, raw_text="1. Thank God.\nCONFESSIONS FOR THE WEEK\nWe give thanks.", split_decks=True)
del SPLIT["slides"]


@pytest.fixture
def client(tmp_path):
    with TestClient(create_app(ConfigManager(tmp_path))) as c:
        yield c
    assert not list((tmp_path / "temp").iterdir())
    for pattern in ("*.bak", "pending.json", "*.tmp"):
        assert not list((tmp_path / "data").rglob(pattern))


def save(client, body=REQUEST, endpoint=GENERATE):
    result = client.post(endpoint, json=body)
    assert result.status_code == 200, result.text
    return result.json()


def link(file, action):
    return f"{HISTORY}/{file['id']}/{action}"


def test_history_search_copy_and_download_across_restart(client, tmp_path):
    (original,) = save(client)["files"]
    src = Path(original["path"])
    save(client, dict(REQUEST, service_name="Evening"))
    save(client, dict(REQUEST, service_date="2026-12-13"))
    response = client.get(link(original, "download"))
    assert response.content == src.read_bytes()
    assert "attachment" in response.headers["content-disposition"]
    assert response.headers["cache-control"] == "no-store"
    (copied,) = save(client, {"name": "Nhyira ŋ.pptx"}, link(original, "copy"))["files"]
    assert Path(copied["path"]) == src.with_name("Nhyira ŋ.pptx")
    assert Path(copied["path"]).read_bytes() == response.content
    with TestClient(create_app(ConfigManager(tmp_path))) as other:
        page = other.get(HISTORY, params={"q": "mƐkra morning", "day": DAY}).json()
        assert page["total"] == 2
        assert {f["id"] for f in page["files"]} == {original["id"], copied["id"]}
        assert all("path" not in f and f["slide_count"] == 1 for f in page["files"])
        assert "Nhyira%20%C5%8B.pptx" in other.get(link(copied, "download")).headers["content-disposition"]
    assert client.get(HISTORY, params={"day": "../"}).status_code == 422
    assert client.get(HISTORY, params={"q": "no matches"}).json()["total"] == 0


def test_cancel_replace_and_stale_confirmation(client):
    (first,) = save(client)["files"]
    path = Path(first["path"])
    prior = path.read_bytes()
    update = dict(REQUEST, slides=[{"type": "confession", "body": "Changed text."}])
    prompt = save(client, update)
    assert not prompt["files"] and prompt["conflict"]["filenames"] == [path.name]
    assert path.read_bytes() == prior
    replace = dict(update, on_conflict="replace")
    assert client.post(GENERATE, json=replace).status_code == 409
    replace["confirmation"] = prompt["conflict"]["confirmation"]
    path.touch()
    os.utime(path, (100, 100))
    assert client.post(GENERATE, json=replace).status_code == 409
    assert path.read_bytes() == prior
    replace["confirmation"] = save(client, update)["conflict"]["confirmation"]
    lock = path.with_name("~$" + path.name)
    lock.touch()
    assert not save(client, update)["conflict"]["confirmation"]
    assert client.post(GENERATE, json=replace).status_code == 423
    lock.unlink()
    (result,) = save(client, replace)["files"]
    assert result["path"] == first["path"] and result["id"] != first["id"]
    assert "Changed text." in Presentation(path).slides[0].shapes[0].text
    assert client.get(link(first, "download")).status_code == 404
    assert client.post(GENERATE, json=replace).status_code == 409


def test_save_as_rejects_paths_and_unsafe_windows_names(client):
    (first,) = save(client)["files"]
    for name in [
        "",
        " ",
        "CON",
        "NUL.pptx",
        ".pptx",
        "../Sunday",
        "A\\B",
        "C:abc",
        "a:b",
        "~$open",
        "a.",
        "A\x00B",
        "COM1.doc",
        first["filename"],
    ]:
        assert client.post(link(first, "copy"), json={"name": name}).status_code == 422, name
    assert client.get(HISTORY).json()["total"] == 1
    assert client.get(HISTORY + "/invalid/download").status_code == 422
    assert client.get(HISTORY + "/" + "0" * 64 + "/download").status_code == 404


def test_batch_numbers_stay_together_and_concurrent_saves_are_unique(client):
    first = save(client, SPLIT)["files"]
    Path(first[1]["path"]).unlink()

    def build(_):
        return save(client, dict(SPLIT, on_conflict="version"))["files"]

    with ThreadPoolExecutor(3) as pool:
        builds = list(pool.map(build, range(3)))
    assert all(len(files) == 2 for files in builds)
    for n in (2, 3, 4):
        assert any(all(f["filename"].endswith(f" ({n}).pptx") for f in files) for files in builds)
    assert client.get(HISTORY).json()["total"] == 7


def test_legacy_history_paging_and_unsafe_entries(client, tmp_path):
    (original,) = save(client)["files"]
    src = Path(original["path"])
    root = src.parent.parent
    for i in range(42):
        (root / f"previous {i}.pptx").touch()
    shutil.copyfile(src, root / "Legacy.pptx")
    assert client.get(HISTORY).json()["total"] == 44
    assert len(client.get(HISTORY, params={"offset": 40}).json()["files"]) == 4
    (legacy,) = client.get(HISTORY, params={"q": "legacy"}).json()["files"]
    assert client.get(link(legacy, "download")).content == src.read_bytes()
    bad = client.get(HISTORY, params={"q": "previous"}).json()["files"][0]
    assert client.get(link(bad, "download")).status_code == 422
    outside = tmp_path / "outside"
    outside.mkdir()
    secret = outside / "private.pptx"
    secret.write_bytes(b"private")
    try:
        (root / "2027-01-01").symlink_to(outside, target_is_directory=True)
        (root / "alias.pptx").hardlink_to(secret)
        src.unlink()
        src.symlink_to(secret)
    except OSError:
        pytest.skip("Links unavailable")
    assert client.get(HISTORY).json()["total"] == 43
    assert client.get(link(original, "download")).status_code == 404
    assert client.post(GENERATE, json=REQUEST).status_code >= 400
    assert secret.read_bytes() == b"private"


def test_lan_permissions_and_desktop_dispatch(tmp_path, monkeypatch):
    manager = ConfigManager(tmp_path)
    manager.save_settings(AppSettings(lan_bind=True))
    app = create_app(manager)
    calls = []
    monkeypatch.setattr(exports, "_launch", lambda path, folder: calls.append((path, folder)))
    with (
        TestClient(app) as local,
        TestClient(app, base_url="http://192.168.1.4:8000", client=("192.168.1.6", 5000)) as paired,
    ):
        paired.auth = ("booth", app.state.lan_password)
        (orig,) = save(local)["files"]
        for target in ("powerpoint", "folder"):
            url = link(orig, "open?target=" + target)
            assert paired.post(url).status_code == 403
            assert local.post(url).status_code == 200
        assert calls == [(Path(orig["path"]), False), (Path(orig["path"]), True)]
        assert local.post(link(orig, "open?target=cmd")).status_code == 422
        assert (
            local.post(
                link(orig, "open?target=folder"), headers={"Origin": "https://example.org"}
            ).status_code
            == 403
        )
        assert not paired.get(HISTORY).json()["desktop"]
        assert not save(paired)["conflict"]["confirmation"]
        token = save(local)["conflict"]["confirmation"]
        assert (
            paired.post(GENERATE, json=dict(REQUEST, on_conflict="replace", confirmation=token)).status_code
            == 403
        )
        assert paired.get(link(orig, "download")).content == Path(orig["path"]).read_bytes()
        copied = save(paired, {"name": "Phone"}, link(orig, "copy"))["files"][0]
        assert copied["path"] == ""
        assert (
            paired.post(link(orig, "copy"), json={"name": "Phone", "on_conflict": "replace"}).status_code
            == 403
        )


def test_locked_second_file_rolls_back_first(client, monkeypatch):
    files = save(client, SPLIT)["files"]
    before = {Path(f["path"]): Path(f["path"]).read_bytes() for f in files}
    token = save(client, SPLIT)["conflict"]["confirmation"]
    replace = os.replace

    def locked(src, dest):
        if dest == Path(files[-1]["path"]):
            raise PermissionError
        return replace(src, dest)

    monkeypatch.setattr(os, "replace", locked)
    updated = dict(
        SPLIT,
        raw_text=SPLIT["raw_text"].replace("Thank God.", "Thank God again."),
        on_conflict="replace",
        confirmation=token,
    )
    assert client.post(GENERATE, json=updated).status_code == 423
    assert {path: path.read_bytes() for path in before} == before


@pytest.mark.parametrize(("replace", "committed"), [(True, False), (False, False), (True, True)])
def test_process_exit_mid_batch_is_recovered_on_restart(tmp_path, replace, committed):
    with TestClient(create_app(ConfigManager(tmp_path))) as local:
        if replace:
            save(local, SPLIT)
            token = save(local, SPLIT)["conflict"]["confirmation"]
        else:
            token = ""
    folder = tmp_path / "data" / "exports" / DAY
    before = {p: p.read_bytes() for p in folder.glob("*.pptx")}
    payload = dict(
        SPLIT,
        raw_text=SPLIT["raw_text"].replace("Thank God.", "Thank God again."),
        on_conflict="replace" if replace else "version",
        confirmation=token,
    )
    script = """
import os,sys,json
from pathlib import Path
from app.config import ConfigManager
from app.services import slide_generator as slides
from app.models import SlideGenerateRequest
original = os.replace
publish = slides.atomic_deliver
def interrupted(src, dest):
    original(src,dest)
    if dest.name == 'catalog.json' or (dest.suffix == '.pptx' and sys.argv[3] == 'False'):
        os._exit(74)
def stopped(*args):
    publish(*args)
    os._exit(74)
os.replace = interrupted
slides.atomic_deliver = stopped
svc = slides.SlideGeneratorService(ConfigManager(Path(sys.argv[1])))
svc.generate_decks(SlideGenerateRequest.model_validate(json.loads(sys.argv[2])))
"""
    proc = subprocess.run(
        [sys.executable, "-c", script, str(tmp_path), json.dumps(payload), str(committed)],
        cwd=Path(__file__).resolve().parents[1],
        timeout=30,
        check=False,
    )
    assert proc.returncode == 74
    assert list(tmp_path.rglob("pending.json"))
    with TestClient(create_app(ConfigManager(tmp_path))) as restarted:
        assert restarted.get(HISTORY).json()["total"] == len(before)
        if committed:
            assert any(p.read_bytes() != data for p, data in before.items())
            assert "again" in " ".join(
                slide.shapes[0].text for p in before for slide in Presentation(p).slides
            )
        else:
            assert {p: p.read_bytes() for p in folder.glob("*.pptx")} == before
    assert not list(tmp_path.rglob("pending.json"))
    assert not list(tmp_path.rglob("*.bak"))
    assert not list((tmp_path / "temp").iterdir())


def test_powerpoint_registry_and_shell_arguments(tmp_path, monkeypatch):
    from contextlib import nullcontext
    from types import SimpleNamespace

    app = tmp_path / "Office 16" / "POWERPNT.EXE"
    app.parent.mkdir()
    app.touch()
    deck = tmp_path / "Sunday & Mɛkra ŋ.pptx"
    calls = []
    registry = SimpleNamespace(
        HKEY_LOCAL_MACHINE=1,
        HKEY_CURRENT_USER=2,
        KEY_WOW64_64KEY=4,
        KEY_WOW64_32KEY=8,
        KEY_READ=16,
        OpenKey=lambda *args: nullcontext(42),
        QueryValueEx=lambda *args: (f'"{app}"', 1),
    )
    monkeypatch.setitem(sys.modules, "winreg", registry)
    monkeypatch.setattr(exports, "os", SimpleNamespace(name="nt", path=os.path, startfile=calls.append))
    monkeypatch.setattr(subprocess, "Popen", lambda args, **kwargs: calls.append((args, kwargs)))
    exports._launch(deck, True)
    exports._launch(deck, False)
    assert calls == [str(tmp_path), ([str(app), str(deck)], {"cwd": app.parent, "shell": False})]
    app.unlink()
    with pytest.raises(exports.SlideGeneratorError, match="PowerPoint"):
        exports._launch(deck, False)


def test_inaccessible_or_tampered_recovery_record_blocks_exports_only(client, tmp_path):
    result = save(client)
    path = Path(result["files"][0]["path"])
    prior = path.read_bytes()
    (index,) = tmp_path.rglob("catalog.json")
    pending = index.with_name("pending.json")
    pending.write_text(
        json.dumps(
            {
                "batch": "0" * 32,
                "day": DAY,
                "changes": [{"name": "../../config.json", "before": "", "after": "", "inode": 0}],
            }
        )
    )
    try:
        assert client.get(HISTORY).status_code == 503
        assert client.get("/api/settings").status_code == 200
        assert path.read_bytes() == prior
    finally:
        pending.unlink()


def test_location_switch_and_no_clobber_race(client, tmp_path, monkeypatch):
    (row,) = save(client)["files"]
    manager = client.app.state.config_manager
    manager.save_settings(AppSettings(slides_output_dir="data/Choir Presentations"))
    assert client.get(HISTORY).json()["total"] == 0
    assert client.get(link(row, "download")).status_code == 404
    original = exports._publish_new

    def race(src, dest):
        dest.write_bytes(b"Saved by another operator")
        original(src, dest)

    monkeypatch.setattr(exports, "_publish_new", race)
    assert client.post(GENERATE, json=REQUEST).status_code == 423
    (created,) = manager.export_folder().rglob("*.pptx")
    assert created.read_bytes() == b"Saved by another operator"
    manager.save_settings(AppSettings())
    assert client.get(link(row, "download")).status_code == 200


def test_combined_scripture_theme_conflict_and_save_as(client):
    text = "SERMON OF THE WEEK\nRom. 6:6-14"
    plan = client.post(API + "scriptures", json={"raw_text": text}).json()
    body = {
        "raw_text": text,
        "revision": plan["revision"],
        "indices": [0],
        "designs": [{}] * 9,
        "service_date": DAY,
        "service_name": "Second",
        "theme": "Are we saved?",
        "mode": "combined",
        "on_conflict": "ask",
    }
    endpoint = API + "designer/scriptures"
    (original,) = save(client, body, endpoint)["files"]
    conflict = save(client, body, endpoint)["conflict"]
    assert conflict["filenames"] == [original["filename"]]
    assert client.get(HISTORY, params={"q": "second saved"}).json()["total"] == 1
    url = link(original, "copy")
    (copy,) = save(client, {"name": "Choir"}, url)["files"]
    prompt = save(client, {"name": "Choir", "on_conflict": "ask"}, url)["conflict"]
    assert prompt["filenames"] == ["Choir.pptx"]
    (replaced,) = save(
        client, {"name": "Choir", "on_conflict": "replace", "confirmation": prompt["confirmation"]}, url
    )["files"]
    assert copy["path"] == replaced["path"]
    assert len(Presentation(copy["path"]).slides) == 9


def test_download_compares_open_handles_and_closes_on_mismatch(client, monkeypatch):
    (row,) = save(client)["files"]
    opened = []
    original = Path.open
    path = Path(row["path"])

    def keep_stream(self, *args, **kwargs):
        stream = original(self, *args, **kwargs)
        if self == path:
            opened.append(stream)
        return stream

    monkeypatch.setattr(Path, "open", keep_stream)
    monkeypatch.setattr(os.path, "sameopenfile", lambda first, second: False)
    assert client.get(link(row, "download")).status_code == 409
    assert len(opened) >= 2 and all(stream.closed for stream in opened)


def test_download_rechecks_path_after_open(client, monkeypatch):
    (row,) = save(client)["files"]
    same = os.path.sameopenfile

    def changed(first, second):
        assert same(first, second)
        monkeypatch.setattr(exports, "_id", lambda path, info: "0" * 64)
        return True

    monkeypatch.setattr(os.path, "sameopenfile", changed)
    assert client.get(link(row, "download")).status_code == 409


def test_case_changing_replace_cleans_stale_catalog_entry(client, tmp_path):
    (first,) = save(client)["files"]
    different_case = dict(
        REQUEST,
        service_name="morning",
        deck_name="iphc",
        theme="Updated Theme",
        slides=[{"type": "confession", "body": "Replaced with new case."}],
    )
    probe = save(client, different_case)
    if probe.get("conflict"):
        token = probe["conflict"]["confirmation"]
        assert token
        (replaced,) = save(client, dict(different_case, on_conflict="replace", confirmation=token))["files"]
        assert client.get(link(replaced, "download")).status_code == 200
        page = client.get(HISTORY).json()
        assert page["total"] == 1
        assert page["files"][0]["theme"] == "Updated Theme"
        (catalog_file,) = (tmp_path / "data" / "export_history").rglob("catalog.json")
        records = json.loads(catalog_file.read_text(encoding="utf-8"))["records"]
        assert len(records) == 1
        assert f"{DAY}/{replaced['filename']}" in records
    else:
        assert len(probe["files"]) == 1 and probe["files"][0]["filename"] != first["filename"]
        # A case-sensitive folder can hold both, with independent metadata.
        rows = client.get(HISTORY).json()["files"]
        assert {r["theme"] for r in rows} == {REQUEST["theme"], "Updated Theme"}


def test_distinct_unicode_filenames_keep_history_on_create_and_replace(client):
    # Python casefold expands the ligature, but these are different file names.
    first = dict(REQUEST, deck_name="Oﬃce", theme="First service")
    second = dict(REQUEST, deck_name="Office", theme="Second service")
    (a,) = save(client, first)["files"]
    (b,) = save(client, second)["files"]
    assert a["filename"] != b["filename"]
    assert a["filename"].casefold() == b["filename"].casefold()

    def check_both():
        rows = client.get(HISTORY).json()["files"]
        assert {r["filename"]: (r["theme"], r["slide_count"]) for r in rows} == {
            a["filename"]: ("First service", 1), b["filename"]: ("Second service", 1)
        }

    check_both()
    token = save(client, second)["conflict"]["confirmation"]
    save(client, dict(second, on_conflict="replace", confirmation=token))
    check_both()
