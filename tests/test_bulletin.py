"""Stage 5 regressions using small, synthetic bulletins. No church files required."""

from io import BytesIO
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from pptx import Presentation
from pydantic import ValidationError
from pypdf import PdfWriter
from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject

from app.config import ConfigManager
from app.main import create_app
from app.models import SlideGenerateRequest, SlideItem, SlidePreviewRequest
from app.services.bulletin import FirstPage, calendar_date, detect_date
from app.services.slide_generator import SlideGeneratorError, SlideGeneratorService

SAMPLE = """13th Dec., 2026 / 8:30AM-11:30AM
ORDER OF SERVICE
➢ Welcome
➢ SERMON OF THE WEEK
➢ Choir song (during
offering)
SERMON OF THE WEEK
Fresh Oil 2026
Theme: Crowned with Glory – Ps. 8:4-5
Date: Wed. 9th – Sun. 13th Dec. 2026
Host: Minister
PRAYER POINTS FOR THE WEEK
1. Read Ezek. 37:3. Pray together. (Acts 1:14)
2. A second prayer. (Isa. 43:6-7, Isa. 61)
VISION /MANDATE
1) Outreach
2) Discipleship
CONGREGATIONAL (SONG)
1ST SONG: Mɛkra
A line with ɔ and ŋ.

Refrain:
We sing together.

2. Another line.
(REFRAIN)

2ND SONG: A second song
A different verse.
PROPHECTIC DECLARATION
We declare peace.
CONFESSIONS FOR THE WEEK
We give thanks.
Current Events
1. Outreach 25th December 2026
2. Next gathering
OUR SLOGAN
End of bulletin"""


@pytest.fixture
def service(tmp_path):
    mgr = ConfigManager(tmp_path)
    mgr.ensure_runtime_dirs()
    yield SlideGeneratorService(mgr)
    assert not list(mgr.temp_dir.iterdir())


@pytest.mark.parametrize("value,iso", [
    ("6th Dec., 2026", "2026-12-06"), ("13 December 2026", "2026-12-13"),
    ("29 Feb 2028", "2028-02-29"), ("2026-12-13", "2026-12-13"),
    ("13/12/2026", "2026-12-13"), ("1st Sept. 2027", "2027-09-01"),
    ("29 Feb 2027", None), ("31 April 2026", None), ("19 Decoy 2026", None),
    ("2026-00-03", None), ("", None), ("Tomorrow", None),
])
def test_date_validation(value, iso):
    d = calendar_date(value)
    assert (d.isoformat() if d else None) == iso


@pytest.mark.parametrize("text", [
    "ANNOUNCEMENTS\n6 December 2026",
    "SERMON OF THE WEEK\nDATE: 6 December 2026",
    "WED. 9TH – SUN. 13TH DEC. 2026\nORDER OF SERVICE",
    "Outreach 6 December 2026\nORDER OF SERVICE",
    "6 Dec 2026\nORDER OF SERVICE\n13 Dec 2026\nORDER OF SERVICE",
    "No service date\f13th Dec 2026\nORDER OF SERVICE",
    "31 February 2026\nORDER OF SERVICE",
])
def test_missing_invalid_event_and_conflicting_dates_are_not_silent_guesses(text):
    assert detect_date(text).confidence == "missing"


def test_confirmation_and_date_precedence():
    assert detect_date("Service date: 6 December 2026").confidence == "review"
    assert detect_date("06/12/2026\nORDER OF SERVICE").confidence == "review"
    day = detect_date("6 December 2026\n" + SAMPLE)
    assert day.iso == "2026-12-13" and day.confidence == "high"
    assert day.time == "8:30AM-11:30AM"
    assert detect_date(SAMPLE, FirstPage()).confidence == "review"


def two_column_pdf():
    """Ink above ORDER wins even when a different column comes first in text order."""
    writer = PdfWriter()
    page = writer.add_blank_page(800, 600)
    font = DictionaryObject({NameObject("/Type"): NameObject("/Font"),
                             NameObject("/Subtype"): NameObject("/Type1"),
                             NameObject("/BaseFont"): NameObject("/Helvetica")})
    page[NameObject("/Resources")] = DictionaryObject({
        NameObject("/Font"): DictionaryObject({NameObject("/F1"): writer._add_object(font)})})
    stream = DecodedStreamObject()
    stream.set_data(b"""BT /F1 11 Tf
1 0 0 1 550 430 Tm (13th Dec., 2026 / 8:30AM-11:30AM) Tj
1 0 0 1 40 421 Tm (6th Dec., 2026) Tj
1 0 0 1 550 410 Tm (ORDER OF SERVICE) Tj
1 0 0 1 550 390 Tm (Welcome) Tj ET""")
    page[NameObject("/Contents")] = writer._add_object(stream)
    result = BytesIO()
    writer.write(result)
    return result.getvalue()


def test_real_pdf_coordinates_not_filename_or_stream_order(tmp_path):
    with TestClient(create_app(ConfigManager(tmp_path))) as client:
        result = client.post("/api/slides/parse-pdf",
                             files={"file": ("25 December 2026.pdf", two_column_pdf())})
        assert result.status_code == 200
        data = result.json()
        assert data["service_date"]["confidence"] == "high"
        assert data["service_date"]["iso"] == "2026-12-13"
        assert data["slides"][0]["date"] == "13th December, 2026"


def test_date_and_sermon_event_remain_distinct(service):
    preview = service.preview_slides(SlidePreviewRequest(raw_text=SAMPLE))
    title = preview.slides[0]
    assert title.title == "Fresh Oil 2026"
    assert title.date == "13th December, 2026"
    assert any(s.startswith("Event dates:") for s in title.details)
    assert all("Outreach" not in line for line in title.details)
    assert len([s for s in preview.slides if s.type == "point"]) == 2
    assert preview.slides[-1].body == "We give thanks."
    assert preview.service_date.iso == "2026-12-13"


def test_sections_are_opt_in_and_hymns_have_boundaries(service):
    preview = service.preview_slides(SlidePreviewRequest(raw_text=SAMPLE))
    assert all(s.type != "reading" for s in preview.slides)
    groups = {g.name: g for g in preview.sections}
    assert len(groups) == 6
    assert "Choir song (during offering)" in groups["Order of service"].slides[0].body
    assert "Discipleship" in groups["Vision & mandate"].slides[0].body
    assert groups["Prophetic declaration"].slides[0].body == "We declare peace."
    assert "End of bulletin" not in groups["Announcements"].slides[0].body
    song = groups["Mɛkra"]
    assert "ɔ and ŋ" in song.hymn
    assert song.hymn.count("We sing together.") == 2
    assert "different" not in song.hymn and "declare" not in groups["A second song"].hymn
    assert "(REFRAIN)" not in song.hymn
    assert all(len(s.body) <= 210 for g in groups.values() for s in g.slides)


def test_inline_and_partial_scripture_lookup(service):
    preview = service.preview_slides(SlidePreviewRequest(raw_text=SAMPLE))
    first, second = [s for s in preview.slides if s.type == "point"]
    assert first.ref == "Ezekiel 37:3; Acts 1:14"
    assert "bones" in first.verse and "supplication" in first.verse
    assert second.ref == "Isaiah 43:6-7; Isaiah 61"
    assert "north" in second.verse and "Isaiah 61" not in second.verse
    assert len(preview.warnings) == 1 and "names a chapter" in preview.warnings[0]
    second.ref = "Isaiah 61:1"
    second.verse = ""
    checked = service.preview_slides(SlidePreviewRequest(slides=preview.slides))
    assert "Spirit" in second.verse and not checked.warnings


def test_long_prayer_gets_editable_passage_continuation(service):
    text = "1. " + "Pray for our city. " * 30 + "(Isa. 43:6-7, Isa. 61)"
    preview = service.preview_slides(SlidePreviewRequest(raw_text=text))
    point, scripture = preview.slides[-2:]
    assert point.type == "point" and scripture.type == "passage"
    assert "north" in scripture.verse and scripture.n == point.n
    assert "overflow" not in " ".join(preview.warnings)
    result = service.generate_decks(SlideGenerateRequest(slides=[point, scripture]))
    deck = Presentation(result.files[0].path)
    assert len(deck.slides) == 2
    assert any("north" in shape.text for shape in deck.slides[1].shapes if shape.has_text_frame)


def test_sermon_references_checked_and_not_prayers(service):
    raw = """6 Dec 2026
ORDER OF SERVICE
➢ PRAYER POINTS
SERMON OF THE WEEK
1. Title: Another service
2. Scripture Reference: Gen. 1:1, Badbook 2:5
CURRENT EVENTS
1. A notice"""
    preview = service.preview_slides(SlidePreviewRequest(raw_text=raw))
    assert len(preview.slides) == 1 and preview.slides[0].title == "Another Service"
    assert any("Badbook 2:5" in w for w in preview.warnings)


def test_date_recheck_when_title_excluded(service):
    item = SlideItem(type="reading", title="Vision", body="Pray")
    checked = service.preview_slides(SlidePreviewRequest(slides=[item], service_date_text="13 Dec 2026"))
    assert checked.service_date.iso == "2026-12-13"
    bad = service.preview_slides(SlidePreviewRequest(slides=[item], service_date_text="31 April 2026"))
    assert not bad.service_date.iso and bad.warnings


def test_dated_services_distinct_and_versioned(service):
    preview = service.preview_slides(SlidePreviewRequest(raw_text=SAMPLE))
    song = next(g for g in preview.sections if g.name == "Mɛkra")
    req = SlideGenerateRequest(service_date="2026-12-13", service_name="Morning", deck_name="Mɛkra: Ɔhene",
                               slides=song.slides)
    first = service.generate_decks(req).files[0]
    second = service.generate_decks(req).files[0]
    req.service_name = "Evening"
    third = service.generate_decks(req).files[0]
    assert first.deck_type == "service"
    assert "Morning_Mɛkra Ɔhene_Bulletin" in first.filename
    assert "(2)" in second.filename and "Evening" in third.filename
    for deck in (first, second, third):
        assert Path(deck.path).parent == service.config_manager.exports_dir / "2026-12-13"
        prs = Presentation(deck.path)
        assert any("ɔ and ŋ" in s.text for s in prs.slides[0].shapes if s.has_text_frame)


def test_dated_combined_export_and_date_safety(service):
    p = service.preview_slides(SlidePreviewRequest(raw_text=SAMPLE))
    req = SlideGenerateRequest(service_date=p.service_date.iso, service_name="../aux:<ŋ>",
                               slides=p.slides + p.sections[0].slides, split_decks=False)
    deck, = service.generate_decks(req).files
    assert deck.deck_type == "combined"
    assert len(Presentation(deck.path).slides) == len(req.slides)
    assert Path(deck.path).parent == service.config_manager.exports_dir / p.service_date.iso
    for value in ["2026-02-30", "2026-12-06"]:
        with pytest.raises(SlideGeneratorError, match="service date"):
            service.generate_decks(SlideGenerateRequest(service_date=value, slides=p.slides))
    with pytest.raises(ValidationError):
        SlideGenerateRequest(service_date="../../temp")


def test_redirected_service_folder_rejected(service, tmp_path):
    folder = service.config_manager.export_folder() / "2026-12-13"
    outside = tmp_path / "outside"
    outside.mkdir()
    try:
        folder.symlink_to(outside, target_is_directory=True)
    except OSError:
        pytest.skip("Directory link unavailable")
    with pytest.raises(OSError):
        service.generate_decks(SlideGenerateRequest(service_date="2026-12-13",
                               slides=[SlideItem(type="confession", body="Thanks")]))
    assert not list(outside.iterdir())


def test_weekday_conflict_and_event_boundary():
    assert detect_date("Monday 13th December 2026\nORDER OF SERVICE").confidence == "review"
    assert detect_date("Current Events\n13th December 2026\nORDER OF SERVICE").confidence == "missing"


def test_invalid_chapter_and_numbered_book_never_substitute_another_passage(service):
    result = service.preview_slides(SlidePreviewRequest(raw_text=(
        "1. Pray. (Isa. 999)\n2. Give thanks. (2 Isaiah 43:6)\n3. Ask for help. (John Doe)")))
    first, second, third = result.slides[-3:]
    assert first.verse == second.verse == ""
    assert sum("no verified KJV" in w for w in result.warnings) == 2
    assert "(John Doe)" in third.body
