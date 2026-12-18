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
from app.services.slide_generator import SlideGeneratorService


def check(service: SlideGeneratorService, path: Path, day: int):
    layout = FirstPage()
    text = service.extract_pdf_text(path.read_bytes(), layout=layout)
    result = service.preview_slides(SlidePreviewRequest(raw_text=text), layout=layout)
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
    for label, slides in (("Morning", result.slides), ("Evening", result.slides + extra)):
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
