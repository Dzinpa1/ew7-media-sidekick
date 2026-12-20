"""Offline preparation, bounded parsing and multi-operator safety."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from pptx import Presentation

from app.config import ConfigManager
from app.main import create_app
from app.services.scripture import Prepare, extract, lookup, prepare
from app.services.slide_generator import SlideGeneratorError, SlideGeneratorService

API = "/api/slides/scriptures"
BULLETIN = """1. Pray for peace. (Ps. 23:1-2)
2. Pray for the children. (Isa. 43:6-7, Isa. 61)
WEEKDAY MEETINGS
6 December 2026 / 8:30AM-11:30AM
ORDER OF SERVICE
➢ SERMON OF THE WEEK
SERMON OF THE WEEK
1. Title: ARE WE SAVED?
2. Scripture Reference:  Gen. 43:27-28,
Jer. 8:20, Rom. 6:6-14, Rom. 10:9,
Acts 4:12, Eph. 4:22-32, 2 Cor. 5:17,
Col. 3:9-10
VISION /MANDATE
1) Prayer - Isa. 56:7–8
\fCONGREGATIONAL (SONG)
1ST SONG: Praise
Read John 3:16
PROPHECTIC DECLARATION
(I SAM. 30:6-8)
CONFESSIONS FOR THE WEEK
We rejoice. (Ps 23:1-2)
Current Events
THEME: Joy – PS. 8:4-5"""


@pytest.fixture(scope="module")
def bible(tmp_path_factory):
    service = SlideGeneratorService(ConfigManager(tmp_path_factory.mktemp("offline")))
    return {b["name"]: b["chapters"] for b in service.load_kjv_bible()}


@pytest.fixture
def client(tmp_path):
    with TestClient(create_app(ConfigManager(tmp_path))) as c:
        yield c
    assert not list((tmp_path / "temp").iterdir())


def test_offline_rehearsal_matches_operator_instructions(bible):
    path = Path(__file__).resolve().parents[1] / "docs" / "EW7_REHEARSAL.html"
    text = path.read_text(encoding="utf-8").split('<pre id="sample">', 1)[1].split("</pre>", 1)[0]
    entries = extract(text, bible)
    sermon = [item for item in entries if item.source == "Sermon"]
    assert len(sermon) == 8 and sum(item.count for item in sermon) == 28
    assert sermon[2].reference == "Romans 6:6-14" and sermon[2].count == 9
    assert [item.reference for item in entries[8:]] == [
        "Psalms 8:4-5", "Psalms 8:4-5", "Isaiah 61", "John 3:35-4:2", "John 3:99"]
    assert entries[10].note and entries[11].count == 4 and not entries[12].valid


def test_all_sections_in_source_order_and_sermon_count(bible):
    entries = extract(BULLETIN, bible)
    assert [s.source for s in entries] == (
        ["Prayer points"] * 3 + ["Sermon"] * 8 + ["Vision & mandate", "Hymns",
         "Prophetic declaration", "Confessions", "Announcements"])
    assert [e.page for e in entries] == [1] * 12 + [2] * 4
    sermon = [s for s in entries if s.source == "Sermon"]
    assert [s.count for s in sermon] == [2, 1, 9, 1, 1, 11, 1, 2]
    assert sum(len(lookup(e.reference, bible, preview=True).verses) for e in sermon) == 28
    assert entries[-1].reference == "Psalms 8:4-5"
    assert entries[2].note and entries[2].reference == "Isaiah 61"


@pytest.mark.parametrize("text,expected", [
    ("I Cor. 15:58; II Tim 1:7", ["1 Corinthians 15:58", "2 Timothy 1:7"]),
    ("1Jn.5:4 / III John 1:2", ["1 John 5:4", "3 John 1:2"]),
    ("Rom. 6:6–14; 10:9", ["Romans 6:6-14", "Romans 10:9"]),
    ("Jn. 3:16,18-20, 1 Jn 5:4", ["John 3:16", "John 3:18-20", "1 John 5:4"]),
    ("Isa. 43:6-7, Isa. 61", ["Isaiah 43:6-7", "Isaiah 61"]),
    ("Ps. 23 : 1 — 2; Col.\n3:9-10", ["Psalms 23:1-2", "Colossians 3:9-10"]),
    ("Jn 3:16, 18 and 20. Read on.", ["John 3:16", "John 3:18", "John 3:20"]),
    ("Jn 3:16,\n18-20; 4:1-3", ["John 3:16", "John 3:18-20", "John 4:1-3"]),
    ("John 3:16,\n2. Pray for peace", ["John 3:16"]),
    ("Is 40:31, 7:00 PM", ["Isaiah 40:31"]),
    ("Song of Songs 2:1", ["Song of Solomon 2:1"]),
    ("Jude 1:3 and Psalm 1:1", ["Jude 1:3", "Psalms 1:1"]),
    ("John 3:35-4:2", ["John 3:35-4:2"]),
    ("6th Dec., 2026 / 8:30AM-11:30AM. Time is 2:30 PM", []),
    ("TEL: 0222222222\n2026-12-13. 1. Sing. 2. Pray at 7:00.", []),
    ("Jn 3:16-999999999; Ps 2:1234567", []),
])
def test_reference_grammar(text, expected, bible):
    assert [e.reference for e in extract(text, bible)] == expected


def test_every_kjv_book_name_and_no_reversed_range(bible):
    assert len(bible) == 66
    for book in bible:
        passage = lookup(book + " 1:1", bible, preview=True)
        assert passage.reference == book + " 1:1" and len(passage.verses) == 1
    for ref in ["Jn 0:1", "Isa 999", "Psalm 23:7", "John 3:20-16", "Jn 5:1-4:1", "John 3:16-0"]:
        item = lookup(ref, bible, preview=True)
        assert item.note and not item.valid and not item.verses
    assert not lookup("John 3:16", {}).valid


def test_cross_chapter_preview_and_bounded_ranges(client):
    lookup_url = API + "/lookup"
    data = client.post(lookup_url, json={"reference":"Jn 3:35-4:2"}).json()
    assert [v[0] for v in data["verses"]] == ["3:35", "3:36", "4:1", "4:2"]
    assert data["count"] == 4
    for ref in ("Gen 1:1-50:12", "John 3:16; Acts 1:8", "../Bible", "Madeup 6:7", " "):
        assert client.post(lookup_url, json={"reference":ref}).status_code == 422
    assert client.post(API, json={"raw_text": "John 3:16\n" * 501}).status_code == 422


def test_selection_does_not_change_plan_or_checkmarks(client):
    plan = client.post(API, json={"raw_text":BULLETIN}).json()
    preview = client.post("/api/slides/preview", json={"raw_text":BULLETIN}).json()
    chosen = [s for s in preview["slides"] if s["type"] == "confession"]
    assert chosen
    assert client.post("/api/slides/preview", json={"slides":chosen, "raw_text":BULLETIN}).is_success
    assert client.post(API, json={"raw_text":BULLETIN}).json() == plan
    decks = client.post("/api/slides/generate", json={"raw_text":BULLETIN}).json()["files"]
    assert [d["deck_type"] for d in decks] == ["prayer_points", "confessions"]
    text = [s.text for d in decks for slide in Presentation(d["path"]).slides
            for s in slide.shapes if s.has_text_frame]
    assert not any("Are We Saved?" in s for s in text)
    assert client.post(API, json={"raw_text":BULLETIN}).json() == plan


def test_duplicate_marks_corrections_and_restart(client, tmp_path):
    raw = "Theme: Jn 3:16\nCurrent Events\nJohn 3:16\nPrivate words here"
    def send(action="scan", status=200, **kwargs):
        request = dict(raw_text=raw, action=action, **kwargs)
        result = client.post(API, json=request)
        assert result.status_code == status
        return result.json()
    data = send()
    assert data["unique"] == 1 and len(data["entries"]) == 2
    assert all(e["repeats"] == 2 for e in data["entries"])
    assert not (tmp_path / "data" / "scripture_prep").exists()
    data = send("mark", revision=data["revision"], index=0, prepared=True)
    assert data["prepared"] == 1 and all(e["prepared"] for e in data["entries"])
    send("edit", 422, revision=data["revision"], index=1, reference="Genesis 2:999")
    data = send("edit", revision=data["revision"], index=1, reference="Psalm 8:4-5")
    assert data["prepared"] == 1 and not data["entries"][1]["prepared"]
    assert data["entries"][1]["original"] == "John 3:16"
    assert data["entries"][1]["source"] == "Announcements"
    data = send("add", revision=data["revision"], reference="2 Cor 4:4")
    assert data["unique"] == 3 and data["entries"][-1]["source"] == "Added manually"
    data = send("remove", revision=data["revision"], index=0)
    assert data["prepared"] == 0 and data["unique"] == 2
    data = send("reset", revision=data["revision"])
    assert send() == data
    service = SlideGeneratorService(ConfigManager(tmp_path))
    assert prepare(Prepare(raw_text=raw.replace("\n","\r\n")), service).model_dump() == data
    assert prepare(Prepare(raw_text="Next week\n" + raw), service).unique == 1
    saved, = (tmp_path / "data" / "scripture_prep").iterdir()
    assert saved.suffix == ".json" and "Private words" not in saved.read_text()


def test_concurrent_writers_preserve_first_change(tmp_path):
    svc = SlideGeneratorService(ConfigManager(tmp_path))
    rev = prepare(Prepare(raw_text=BULLETIN), svc).revision
    def mark(i):
        try:
            return prepare(Prepare(raw_text=BULLETIN, action="mark", prepared=True, index=i, revision=rev), svc).prepared
        except SlideGeneratorError as exc:
            return exc.status_code
    with ThreadPoolExecutor(max_workers=2) as pool:
        assert sorted(pool.map(mark, [0, 1])) == [1, 409]
    assert prepare(Prepare(raw_text=BULLETIN), svc).prepared == 1


def test_storage_rejects_redirection_and_preserves_bad_data(tmp_path, client):
    folder = tmp_path / "data" / "scripture_prep"
    data = client.post(API, json={"raw_text": BULLETIN}).json()
    assert client.post(API, json={"raw_text":BULLETIN, "action":"mark", "revision":data["revision"],
                                  "index":0, "prepared":True}).status_code == 200
    path, = folder.iterdir()
    path.write_bytes(b"broken")
    assert client.post(API, json={"raw_text":BULLETIN}).status_code == 503
    assert path.read_bytes() == b"broken"
    path.unlink()
    outside = tmp_path / "outside.json"
    outside.write_text("{}")
    try:
        path.symlink_to(outside)
    except OSError:
        pytest.skip("File symlink unavailable")
    assert client.post(API, json={"raw_text":BULLETIN}).status_code == 503
    assert outside.read_text() == "{}"
