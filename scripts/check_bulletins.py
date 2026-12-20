"""Optional acceptance check for the two original December IPHC PDFs, in date order.

Supply local copies as arguments. No bulletin content or exports are retained.
"""
from __future__ import annotations

import argparse
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from pptx import Presentation

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.config import ConfigManager
from app.models import SlideGenerateRequest, SlidePreviewRequest
from app.services.bulletin import FirstPage
from app.services.designer import Layout, ScriptureDeck, layout as visual_layout, scripture_deck
from app.services.scripture import Prepare, lookup, prepare
from app.services.slide_generator import SlideGeneratorService


def check(service: SlideGeneratorService, path: Path, day: int):
    layout = FirstPage()
    text = service.extract_pdf_text(path.read_bytes(), layout=layout)
    result = service.preview_slides(SlidePreviewRequest(raw_text=text), layout=layout)
    plan = prepare(Prepare(raw_text=text), service)
    bible = {b["name"]: b["chapters"] for b in service.load_kjv_bible()}
    assert all(e.valid and len(lookup(e.reference, bible, preview=True).verses) == e.count for e in plan.entries)
    sermon = [e for e in plan.entries if e.source == "Sermon"]
    if day == 6:
        assert len(plan.entries) == plan.unique == 20
        assert [e.reference for e in sermon] == [
            "Genesis 43:27-28", "Jeremiah 8:20", "Romans 6:6-14", "Romans 10:9",
            "Acts 4:12", "Ephesians 4:22-32", "2 Corinthians 5:17", "Colossians 3:9-10"]
        assert sum(e.count for e in sermon) == 28
    else:
        assert len(plan.entries) == 15 and plan.unique == 14
        assert [e.source for e in plan.entries if e.reference == "Psalms 8:4-5"] == ["Sermon", "Announcements"]
        assert any(e.reference == "Isaiah 61" and e.note for e in plan.entries)
    print(day, "December", len(plan.entries), "references,", plan.unique, "unique,",
          len(sermon), "sermon passage" + ("s" if len(sermon) != 1 else "") + " covering", sum(e.count for e in sermon), "verses")
    expected = f"2026-12-{day:02d}"
    assert result.service_date.iso == expected and result.service_date.confidence == "high"
    assert result.service_date.time == "8:30AM-11:30AM"
    assert result.slides[0].title == ("Are We Saved?" if day == 6 else "Fresh Oil 2026")
    assert sum(s.type == "point" for s in result.slides) == 6
    assert sum(bool(g.hymn) for g in result.sections) == 2
    assert {g.name for g in result.sections if not g.hymn} == {
        "Order of service", "Vision & mandate", "Announcements", "Prophetic declaration"}
    assert len(result.warnings) == (0 if day == 6 else 1), result.warnings
    if day == 13:
        assert "Isaiah 61 names a chapter" in result.warnings[0]
        assert any("Ezekiel 37:3" in s.ref and "bones" in s.verse for s in result.slides)
        assert any("Isaiah 43:6-7" in s.ref and "north" in s.verse for s in result.slides)
    extra = [s for g in result.sections for s in g.slides]
    assert not service.preview_slides(SlidePreviewRequest(slides=extra)).warnings
    default = [s for s in result.slides if s.type != "title"]
    for label, slides in (("Morning", default), ("Evening", result.slides + extra)):
        built = service.generate_decks(SlideGenerateRequest(slides=slides, service_date=expected,
                                       service_name=label, deck_name=result.slides[0].title))
        assert len(built.files) == (2 if label == "Morning" else 3)
        assert sum(f.slide_count for f in built.files) == len(slides)
        for output in built.files:
            assert Path(output.path).parent.name == expected
            assert output.filename.startswith(f"{expected}_{label}_")
            deck = Presentation(output.path)
            assert len(deck.slides) == output.slide_count
            for slide in deck.slides:
                assert any(s.has_text_frame and s.text.strip() for s in slide.shapes)
        print(expected, label, len(slides), "slides in", len(built.files), "decks")
    scene = visual_layout(service, Layout(slides=result.slides + extra))
    assert len(scene["pages"]) == len(result.slides + extra)
    assert len(scene["pictures"]) == 2
    selected = [i for i, e in enumerate(plan.entries) if e.source == "Sermon"]
    request = dict(raw_text=text, revision=plan.revision, indices=selected, service_date=expected,
                   service_name="Morning")
    scripture_preview = scripture_deck(service, ScriptureDeck(**request))
    count = sum(e.count for e in sermon)
    assert len(scripture_preview["pages"]) == count == (28 if day == 6 else 2)
    for mode in ("combined", "individual"):
        built = scripture_deck(service, ScriptureDeck(
            **request, mode=mode, designs=[{"font":"Tahoma", "color":"#FFFFFF"}] * count))
        assert len(built.files) == (1 if mode == "combined" else len(selected))
        labels = []
        for deck in built.files:
            for slide in Presentation(deck.path).slides:
                heading, body = slide.shapes[0].text.split("\n",1)
                assert body.strip() and heading.endswith("KJV")
                labels.append(heading)
        assert labels == scripture_preview["labels"]
        print(expected, "KJV", mode, count, "slides across", len(built.files), "file" if len(built.files) == 1 else "files")
    assert prepare(Prepare(raw_text=text), service) == plan
    assert not list(service.config_manager.temp_dir.iterdir())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("december_6", type=Path)
    parser.add_argument("december_13", type=Path)
    args = parser.parse_args()
    with TemporaryDirectory(prefix="IPHC acceptance ") as directory:
        service = SlideGeneratorService(ConfigManager(Path(directory)))
        check(service, args.december_6, 6)
        check(service, args.december_13, 13)


if __name__ == "__main__":
    main()
