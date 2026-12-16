"""API tests for /api/slides/* (config, corrections, templates, preview, generate, parse-pdf)."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from app.config import PROJECT_ROOT, ConfigManager
from app.main import create_app


def _make_client(tmp_path: Path) -> tuple[TestClient, ConfigManager]:
    mgr = ConfigManager(base_dir=tmp_path)
    app = create_app(config_manager=mgr)
    return TestClient(app), mgr


def test_slides_config_and_corrections_endpoints(tmp_path: Path) -> None:
    client, mgr = _make_client(tmp_path)
    with client:
        cfg = client.get("/api/slides/config")
        assert cfg.status_code == 200
        assert cfg.json()["max_chars_text"] == 210

        updated = client.post(
            "/api/slides/config",
            json={
                "max_chars_text": 195,
                "light_color": "#FAF7F2",
                "muted_color": "#A8A29E",
                "accent_color_override": "#F59E0B",
                "title_font_min": 32,
                "title_font_max": 52,
                "point_font_min": 24,
                "point_font_max": 36,
                "verse_font_min": 16,
                "verse_font_max": 24,
                "confession_font_min": 26,
                "confession_font_max": 36,
                "selected_template": "",
                "split_decks": True,
            },
        )
        assert updated.status_code == 200
        assert updated.json()["max_chars_text"] == 195
        assert (mgr.data_dir / "slide_config.json").is_file()

        # Invalid min > max rejected cleanly with 422
        bad_cfg = client.post(
            "/api/slides/config",
            json={"title_font_min": 60, "title_font_max": 40},
        )
        assert bad_cfg.status_code == 422

        # Corrections CRUD
        corr = client.post(
            "/api/slides/corrections",
            json={"raw_text": "# Custom\npattern of job => pattern of Job\n"},
        )
        assert corr.status_code == 200
        assert len(corr.json()["rules"]) == 1
        assert corr.json()["rules"][0]["right"] == "pattern of Job"


def test_slides_templates_preview_and_generate_endpoints(tmp_path: Path) -> None:
    client, mgr = _make_client(tmp_path)
    sample = (
        "SERMON OF THE WEEK\n"
        "Title: LIVING IN GRACE\n"
        "Scripture Reference: Eph. 2:8\n\n"
        "1. Thank God for His abundant grace and mercy. (Eph. 2:8)\n"
        "2. Pray for fresh strength and peace. (FakeBook 99:1)\n\n"
        "CONFESSIONS FOR THE WEEK\n"
        "I live in God's abundant grace every day in Jesus' name. Amen!\n"
    )

    with client:
        tpls = client.get("/api/slides/templates")
        assert tpls.status_code == 200
        assert len(tpls.json()["templates"]) >= 1
        assert tpls.json()["templates"][0]["valid"] is True

        # Empty preview rejected cleanly
        empty_prev = client.post("/api/slides/preview", json={"raw_text": "   "})
        assert empty_prev.status_code == 400

        prev = client.post("/api/slides/preview", json={"raw_text": sample})
        assert prev.status_code == 200
        prev_body = prev.json()
        assert prev_body["template_ok"] is True
        assert prev_body["prayer_slide_count"] == 4  # title + heading + 2 points
        assert prev_body["confession_slide_count"] == 2
        assert any("fakebook 99:1" in w.lower() for w in prev_body["warnings"])

        gen = client.post(
            "/api/slides/generate",
            json={
                "deck_name": "IPHC_Grace_Service",
                "slides": prev_body["slides"],
                "split_decks": True,
            },
        )
        assert gen.status_code == 200
        gen_body = gen.json()
        assert len(gen_body["files"]) == 2
        for f in gen_body["files"]:
            assert Path(f["path"]).is_file()
        assert list(mgr.temp_dir.iterdir()) == []


def test_slides_upload_validation_endpoints(tmp_path: Path) -> None:
    client, _mgr = _make_client(tmp_path)
    ref_template = PROJECT_ROOT / "reference_v1_1" / "IPHC_Prayer_Points_6_Slides_New Template.pptx"

    with client:
        bad_pdf = client.post(
            "/api/slides/parse-pdf",
            files={"file": ("not_pdf.txt", b"hello", "text/plain")},
        )
        assert bad_pdf.status_code == 400

        bad_tpl = client.post(
            "/api/slides/templates/upload",
            files={"file": ("bad.pptx", b"not-a-pptx", "application/octet-stream")},
        )
        assert bad_tpl.status_code == 400

        ok_tpl = client.post(
            "/api/slides/templates/upload",
            files={"file": ("Sunday_Custom.pptx", ref_template.read_bytes(), "application/vnd.openxmlformats-officedocument.presentationml.presentation")},
        )
        assert ok_tpl.status_code == 200
        assert ok_tpl.json()["valid"] is True
        assert ok_tpl.json()["source"] == "custom"
