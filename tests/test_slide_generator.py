"""Unit tests for SlideGeneratorService: parity, KJV lookup, corrections, warnings, and atomic .pptx builds."""

from __future__ import annotations

from pathlib import Path

import pytest
from pptx import Presentation

from app.config import PROJECT_ROOT, ConfigManager
from app.models import (
    SlideConfig,
    SlideGenerateRequest,
    SlideItem,
    SlidePreviewRequest,
)
from app.services.slide_generator import (
    SlideGeneratorError,
    SlideGeneratorService,
    count_lines,
    fit_size,
    normalize_reference,
    size_range,
)

SAMPLE_BULLETIN_TEXT = """
LIFE IMPACT SERVICE - 15th November 2026

SERMON OF THE WEEK
Title: WALKING IN DIVINE VICTORY
Scripture Reference: 1 Jn. 5:4, Ps. 91:11-12
Speaker: Rev. Samuel Mensah

PRAYER POINTS FOR THE WEEK
1. Thank God for His unfailing mercy and protection over IPHC and Ghana. (Ps. 91:11-12)
2. Pray for renewed hunger and boldness to preach the Gospel everywhere. (I Cor. 15:58)
3. Declare open doors over every family in our church. (Hezekiah 9:99)

CONFESSIONS FOR THE WEEK
I walk in divine victory every single day. The Lord goes before me and makes every crooked path straight. No weapon formed against my family shall prosper in Jesus' mighty name. Amen!
"""


def test_tahoma_sizing_and_reference_normalization_parity() -> None:
    assert count_lines("Short Title", 11.13, 54.0) == 1
    sz = fit_size(["A very short confession."], 12.13, 5.6, size_range(36, 26), 1.15)
    assert sz == 36.0

    assert normalize_reference("Ps.91:11-12") == "Psalms 91:11-12"
    assert normalize_reference("I Cor. 15:58") == "1 Corinthians 15:58"
    assert normalize_reference("1 Jn. 5:4") == "1 John 5:4"
    assert normalize_reference("Rev 21:4") == "Revelation 21:4"


def test_slide_config_persistence_and_corrupt_recovery(tmp_path: Path) -> None:
    mgr = ConfigManager(base_dir=tmp_path)
    svc = SlideGeneratorService(mgr)
    svc.ensure_data_files()

    custom = SlideConfig(
        max_chars_text=180,
        light_color="#FFFFFF",
        muted_color="#CCCCCC",
        accent_color_override="#EF4444",
        title_font_min=32,
        title_font_max=50,
        split_decks=False,
    )
    svc.save_slide_config(custom)
    reloaded = SlideGeneratorService(mgr).load_slide_config()
    assert reloaded == custom

    # Corrupt JSON recovers safely to defaults with backup
    svc.slide_config_path.write_text("{broken json", encoding="utf-8")
    recovered = svc.load_slide_config()
    assert recovered == SlideConfig()
    assert (mgr.data_dir / "slide_config.json.corrupt.bak").is_file()


def test_kjv_lookup_corrections_and_actionable_warnings(tmp_path: Path) -> None:
    mgr = ConfigManager(base_dir=tmp_path)
    svc = SlideGeneratorService(mgr)
    svc.save_corrections(
        "# Test rules\n"
        "renewed hunger => fresh spiritual hunger\n"
        "never matches anywhere => replaced\n"
    )

    preview = svc.preview_slides(SlidePreviewRequest(raw_text=SAMPLE_BULLETIN_TEXT))
    assert preview.template_ok is True
    assert preview.prayer_slide_count == 5  # title + heading_points + 3 points
    assert preview.confession_slide_count == 2  # heading_confessions + 1 confession

    points = [s for s in preview.slides if s.type == "point"]
    assert len(points) == 3
    # Real offline KJV lookup resolved Ps. 91:11-12 and 1 Cor 15:58
    assert points[0].ref == "Psalms 91:11-12"
    assert "angels" in points[0].verse.lower()
    assert points[1].ref == "1 Corinthians 15:58"
    assert "stedfast" in points[1].verse.lower()
    # Correction applied to point 2
    assert "fresh spiritual hunger" in points[1].body
    assert "renewed hunger => fresh spiritual hunger" in preview.matched_corrections
    assert "never matches anywhere => replaced" in preview.unmatched_corrections

    # Missing verse and unmatched correction flagged clearly in warnings
    joined_warnings = "\n".join(preview.warnings)
    assert "Hezekiah 9:99" in joined_warnings
    assert "never matches anywhere => replaced" in joined_warnings

    generated = svc.generate_decks(SlideGenerateRequest(raw_text=SAMPLE_BULLETIN_TEXT))
    assert any("never matches anywhere => replaced" in w for w in generated.warnings)
    assert any("Slide 4 (prayer point 3)" in w and "Hezekiah" in w for w in generated.warnings)


def test_blank_and_overflow_slide_warnings(tmp_path: Path) -> None:
    mgr = ConfigManager(base_dir=tmp_path)
    svc = SlideGeneratorService(mgr)

    slides = [
        SlideItem(type="title", title=""),
        SlideItem(type="confession", body=("God is faithful and His mercy endures forever. " * 40).strip()),
    ]
    preview = svc.preview_slides(SlidePreviewRequest(slides=slides))
    joined = "\n".join(preview.warnings).lower()
    assert "blank" in joined
    assert "overflow" in joined


def test_atomic_pptx_generation_collision_safety_and_readonly_reference(tmp_path: Path) -> None:
    ref_template = PROJECT_ROOT / "reference_v1_1" / "IPHC_Prayer_Points_6_Slides_New Template.pptx"
    assert ref_template.is_file()
    orig_mtime = ref_template.stat().st_mtime_ns
    orig_size = ref_template.stat().st_size

    mgr = ConfigManager(base_dir=tmp_path)
    svc = SlideGeneratorService(mgr)

    req = SlideGenerateRequest(
        deck_name="Sunday: 15th Nov | 2026",
        raw_text=SAMPLE_BULLETIN_TEXT,
        split_decks=True,
    )
    first = svc.generate_decks(req)
    assert len(first.files) == 2
    prayer_file = Path(first.files[0].path)
    conf_file = Path(first.files[1].path)
    assert prayer_file.name == "Sunday 15th Nov 2026_Prayer_Points.pptx"
    assert conf_file.name == "Sunday 15th Nov 2026_Confessions.pptx"
    assert prayer_file.is_file() and conf_file.is_file()

    # Open generated decks with python-pptx and verify slide count and swapped text
    prs_prayer = Presentation(str(prayer_file))
    assert len(prs_prayer.slides) == 4  # Heading and three prayers. Sermon title is opt-in.
    all_text = "\n".join(
        sh.text_frame.text
        for slide in prs_prayer.slides
        for sh in slide.shapes
        if sh.has_text_frame
    )
    assert "Walking in Divine Victory" not in all_text
    assert "Psalms 91:11-12" in all_text

    prs_conf = Presentation(str(conf_file))
    assert len(prs_conf.slides) == 2

    # Second run creates collision-safe (2).pptx without overwriting
    second = svc.generate_decks(req)
    assert Path(second.files[0].path).name == "Sunday 15th Nov 2026_Prayer_Points (2).pptx"
    assert Path(second.files[1].path).name == "Sunday 15th Nov 2026_Confessions (2).pptx"

    # ./temp must be completely clean and reference_v1_1 untouched
    assert list(mgr.temp_dir.iterdir()) == []
    assert ref_template.stat().st_mtime_ns == orig_mtime
    assert ref_template.stat().st_size == orig_size


def test_template_upload_rejects_traversal_and_invalid_pptx(tmp_path: Path) -> None:
    mgr = ConfigManager(base_dir=tmp_path)
    svc = SlideGeneratorService(mgr)

    with pytest.raises(SlideGeneratorError) as exc1:
        svc.save_uploaded_template("../evil.pptx", b"not a pptx")
    assert exc1.value.status_code == 400

    with pytest.raises(SlideGeneratorError) as exc2:
        svc.save_uploaded_template("notes.txt", b"hello")
    assert exc2.value.status_code == 400

    with pytest.raises(SlideGeneratorError) as exc3:
        svc.save_uploaded_template("corrupt.pptx", b"not-valid-zip-bytes")
    assert exc3.value.status_code == 400

    # Valid template bytes accepted and saved in /data/templates/
    ref_template = PROJECT_ROOT / "reference_v1_1" / "IPHC_Prayer_Points_6_Slides_New Template.pptx"
    saved = svc.save_uploaded_template("IPHC Custom Theme.pptx", ref_template.read_bytes())
    assert saved.valid is True
    assert saved.source == "custom"
    assert Path(saved.path).parent == mgr.data_dir / "templates"
    assert list(mgr.temp_dir.iterdir()) == []
