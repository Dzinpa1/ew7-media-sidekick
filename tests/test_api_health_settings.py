"""API tests for /api/health, /api/settings, and entrypoint bind-host resolution."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from app.config import ConfigManager
from app.main import create_app, get_bind_host
from app.models import AppSettings


def _make_client(tmp_path: Path, with_bins: bool = True) -> tuple[TestClient, ConfigManager]:
    mgr = ConfigManager(base_dir=tmp_path)
    if with_bins:
        mgr.bin_dir.mkdir(parents=True, exist_ok=True)
        (mgr.bin_dir / "yt-dlp.exe").write_bytes(b"stub")
        (mgr.bin_dir / "ffmpeg.exe").write_bytes(b"stub")
        (mgr.bin_dir / "deno.exe").write_bytes(b"stub")

    application = create_app(config_manager=mgr)
    return TestClient(application), mgr


def test_health_endpoint_in_dev_mode_with_binaries(tmp_path: Path) -> None:
    client, mgr = _make_client(tmp_path, with_bins=True)
    with client:
        resp = client.get("/api/health")

    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "ok"
    assert data["dev_mode"] is True
    assert data["ew7_videos_ok"] is True
    assert data["ew7_audio_ok"] is True
    assert data["yt_dlp_ok"] is True
    assert data["ffmpeg_ok"] is True
    assert data["deno_ok"] is True
    assert Path(data["active_videos_dir"]) == mgr.dev_videos_dir
    assert Path(data["active_audio_dir"]) == mgr.dev_audio_dir


def test_health_endpoint_reports_missing_binaries(tmp_path: Path) -> None:
    client, _mgr = _make_client(tmp_path, with_bins=False)
    with client:
        resp = client.get("/api/health")

    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "degraded"
    assert data["yt_dlp_ok"] is False
    assert data["ffmpeg_ok"] is False
    assert data["deno_ok"] is False
    assert data["ew7_videos_ok"] is True
    assert data["ew7_audio_ok"] is True


def test_settings_get_and_post_persists_and_toggles_dev_mode(tmp_path: Path) -> None:
    client, mgr = _make_client(tmp_path, with_bins=True)
    real_videos = tmp_path / "RealEW7" / "Resources" / "Videos"
    real_audio = tmp_path / "RealEW7" / "Resources" / "Audio"
    real_videos.mkdir(parents=True)
    real_audio.mkdir(parents=True)

    with client:
        initial = client.get("/api/settings")
        assert initial.status_code == 200
        assert initial.json()["dev_mode"] is True
        assert initial.json()["default_slide_lines"] == 2

        payload = {
            "ew7_videos_dir": str(real_videos),
            "ew7_audio_dir": str(real_audio),
            "slides_output_dir": "./data/exports",
            "default_slide_lines": 4,
            "default_video_preset": "1080p",
            "default_loudnorm": False,
            "default_ascii_fallback": True,
            "lan_bind": True,
        }
        updated = client.post("/api/settings", json=payload)
        assert updated.status_code == 200
        body = updated.json()
        assert body["dev_mode"] is False
        assert body["default_slide_lines"] == 4
        assert body["default_video_preset"] == "1080p"
        assert body["default_loudnorm"] is False
        assert body["default_ascii_fallback"] is True
        assert body["lan_bind"] is True
        assert Path(body["active_videos_dir"]) == real_videos
        assert Path(body["active_audio_dir"]) == real_audio

        health = client.get("/api/health").json()
        assert health["dev_mode"] is False
        assert health["ew7_videos_ok"] is True
        assert health["ew7_audio_ok"] is True

    # Reload from disk in fresh ConfigManager to verify persistence
    reloaded = ConfigManager(base_dir=tmp_path).load_settings()
    assert reloaded.default_slide_lines == 4
    assert reloaded.lan_bind is True
    assert mgr.config_path.is_file()


def test_settings_post_invalid_payload_returns_422_json(tmp_path: Path) -> None:
    client, _mgr = _make_client(tmp_path, with_bins=True)
    with client:
        resp = client.post(
            "/api/settings",
            json={
                "ew7_videos_dir": "",
                "ew7_audio_dir": "   ",
                "default_slide_lines": 9,
                "default_video_preset": "8k",
            },
        )
    assert resp.status_code == 422
    assert "detail" in resp.json()


def test_get_bind_host_respects_lan_bind_setting(tmp_path: Path) -> None:
    mgr = ConfigManager(base_dir=tmp_path)
    assert get_bind_host(mgr) == "127.0.0.1"

    mgr.save_settings(AppSettings(lan_bind=True))
    assert get_bind_host(mgr) == "0.0.0.0"


def test_ui_shell_serves_locally_with_zero_external_cdns(tmp_path: Path) -> None:
    client, _mgr = _make_client(tmp_path, with_bins=True)
    with client:
        index_resp = client.get("/")
        css_resp = client.get("/static/styles.css")
        js_resp = client.get("/static/app.js")
        favicon_resp = client.get("/favicon.ico")

    assert index_resp.status_code == 200
    assert css_resp.status_code == 200
    assert js_resp.status_code == 200
    assert favicon_resp.status_code == 200
    assert "<svg" in favicon_resp.text

    html = index_resp.text
    css = css_resp.text
    js = js_resp.text

    # Core 4-tab structure, badges, settings modal, theme toggle, and Tab 2 controls
    assert "Lyrics Rescue" in html
    assert "Video &amp; Audio" in html
    assert "Setlist Prep" in html
    assert "DEV MODE" not in html + js
    assert "Check folders" in js
    assert "settings-pages" in html
    assert "prefers-reduced-motion" in css
    for filename in ("slide_config.json", "corrections.txt", "config.json", "vault.db"):
        assert filename not in html + js
    assert "settings-modal" in html
    assert "badge-deno" in html
    assert 'id="btn-theme-toggle"' in html
    assert 'id="panel-media" role="tabpanel" aria-labelledby="tab-btn-media" hidden' in html
    assert 'id="panel-setlist" role="tabpanel" aria-labelledby="tab-btn-setlist" hidden' in html
    assert 'id="media-search-form"' in html
    assert 'id="media-preset"' in html
    assert 'id="media-start"' in html
    assert 'id="media-end"' in html
    assert 'id="media-loudnorm"' in html
    assert 'id="media-progress-card"' in html

    # Tab 1 Smart Lyrics Rescue controls, emergency bridge, and clipboard fallback
    assert 'id="lyrics-search-form"' in html
    assert 'id="lyrics-raw"' in html
    assert 'id="lyrics-preview-slides"' in html
    assert 'id="btn-lyrics-copy"' in html
    assert 'id="btn-lyrics-export"' in html
    assert 'id="btn-lyrics-save"' in html
    assert 'id="btn-lyric-video-bridge"' in html
    assert "Find a lyric video" in html
    assert 'execCommand("copy")' in js

    # Tab 3 Setlist Prep controls and Settings yt-dlp Engine Updater
    assert 'id="setlist-raw"' in html
    assert 'id="btn-setlist-parse"' in html
    assert 'id="setlist-checklist-card"' in html
    assert 'id="btn-setlist-run"' in html
    assert 'id="btn-update-ytdlp"' in html
    assert "/api/setlist/parse" in js
    assert "/api/setlist/run" in js
    assert "/api/settings/update-ytdlp" in js

    # Tab 4 IPHC Slide Generator controls
    assert 'id="tab-btn-slides"' in html
    assert 'id="panel-slides" role="tabpanel" aria-labelledby="tab-btn-slides" hidden' in html
    assert 'id="slides-raw-text"' in html
    assert 'id="slides-template-select"' in html
    assert 'id="btn-slides-preview"' in html
    assert 'id="btn-slides-generate"' in html
    assert 'id="slides-corrections-text"' in html
    assert "/api/slides/preview" in js
    assert "/api/slides/generate" in js

    # Tab visibility [hidden] safeguard and Light/Dark theme rules
    assert "[hidden]" in css
    assert "display: none !important;" in css
    assert ".tab-panel:not(.active)" in css
    assert "color-scheme: dark;" in css
    assert '[data-theme="light"]' in css
    assert "ew7-sidekick-theme" in js
    assert "EventSource" in js

    for asset_text in (html, css, js):
        lower = asset_text.lower()
        assert "http://" not in lower
        assert "https://" not in lower
        assert "cdn." not in lower
        assert "tailwindcss" not in lower


def test_no_hardcoded_personal_user_paths_in_app_or_static() -> None:
    project_root = Path(__file__).resolve().parent.parent
    for folder_name in ("app", "static"):
        for file_path in (project_root / folder_name).rglob("*"):
            if file_path.is_file() and file_path.suffix in {".py", ".html", ".css", ".js"}:
                content = file_path.read_text(encoding="utf-8")
                assert "C:\\Users\\HP" not in content
                assert "C:/Users/HP" not in content



def test_local_preview_and_ghanaian_font_assets(tmp_path: Path) -> None:
    client, _mgr = _make_client(tmp_path, with_bins=True)
    with client:
        css = client.get("/static/styles.css").text
        for subset in ("latin", "latin-ext"):
            font = f"fonts/inter-{subset}-wght-normal.woff2"
            assert font in css
            assert client.get(f"/static/{font}").content.startswith(b"wOF2")
        assert "horizon.svg" in css
        scene = client.get("/static/horizon.svg")
        assert scene.status_code == 200 and "<svg" in scene.text
        assert "href=" not in scene.text and "<script" not in scene.text
