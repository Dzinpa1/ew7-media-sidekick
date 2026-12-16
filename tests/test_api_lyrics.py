"""API tests for /api/lyrics/search, /vault, /format, and /export."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import httpx
import pytest
from fastapi.testclient import TestClient

from app.config import ConfigManager
from app.main import create_app


def _make_client(tmp_path: Path) -> tuple[TestClient, ConfigManager]:
    mgr = ConfigManager(base_dir=tmp_path)
    app = create_app(config_manager=mgr)
    return TestClient(app), mgr


def test_vault_list_and_upsert_endpoints(tmp_path: Path) -> None:
    client, _mgr = _make_client(tmp_path)
    with client:
        empty = client.get("/api/lyrics/vault")
        assert empty.status_code == 200
        assert empty.json() == []

        saved = client.post(
            "/api/lyrics/vault",
            json={
                "title": "Mɛkra Hyira Awurade",
                "artist": "IPHC Choir",
                "language": "tw",
                "raw_lyrics": "Mɛkra hyira Awurade\nNa biribiara a ɛwɔ me mu",
                "source": "manual",
            },
        )
        assert saved.status_code == 200
        song = saved.json()
        assert song["title"] == "Mɛkra Hyira Awurade"

        # Filtered offline vault lookup using ASCII spelling
        filtered = client.get("/api/lyrics/vault", params={"q": "Mekra"})
        assert filtered.status_code == 200
        assert len(filtered.json()) == 1
        assert filtered.json()[0]["id"] == song["id"]

        # Blank title rejected cleanly with 422
        bad = client.post("/api/lyrics/vault", json={"title": "  ", "raw_lyrics": "Hi"})
        assert bad.status_code == 422


def test_lyrics_format_endpoint(tmp_path: Path) -> None:
    client, _mgr = _make_client(tmp_path)
    with client:
        resp = client.post(
            "/api/lyrics/format",
            json={
                "raw_lyrics": "[Chorus]\nYƐDA W'ASE OO,\nAWURADE NYANKOPƆN.\nLine 3\nLine 4",
                "strip_headers": True,
                "slide_lines": 2,
                "clean_caps_punctuation": True,
                "ascii_fallback": True,
            },
        )
    assert resp.status_code == 200
    body = resp.json()
    assert body["slide_count"] == 2
    assert "\n\n" in body["formatted_text"]
    assert "Nyankopon" in body["slides"][0]
    assert "ɛ" not in body["formatted_text"]


def test_lyrics_search_endpoint_offline_fallback_and_empty_query(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    client, _mgr = _make_client(tmp_path)

    class OfflineClient:
        def __init__(self, **_kwargs: Any) -> None:
            pass

        def __enter__(self) -> "OfflineClient":
            return self

        def __exit__(self, *_args: Any) -> None:
            return None

        def get(self, _url: str, **_kwargs: Any) -> Any:
            raise httpx.ConnectError("Offline")

    monkeypatch.setattr(httpx, "Client", OfflineClient)

    with client:
        bad = client.get("/api/lyrics/search", params={"q": "   "})
        assert bad.status_code == 400
        assert "detail" in bad.json()

        client.post(
            "/api/lyrics/vault",
            json={
                "title": "Way Maker",
                "artist": "Sinach",
                "raw_lyrics": "You are here moving in our midst\nLight in the darkness my God",
            },
        )

        # Chorus-line offline search still returns the Local Vault song cleanly
        resp = client.get("/api/lyrics/search", params={"q": "Light in the darkness"})
        assert resp.status_code == 200
        data = resp.json()
        assert data["offline"] is True
        assert data["warning"] is not None
        assert data["vault_count"] == 1
        assert data["results"][0]["source"] == "vault"
        assert data["results"][0]["title"] == "Way Maker"


def test_lyrics_export_endpoint_writes_txt_and_autosaves_vault(tmp_path: Path) -> None:
    client, _mgr = _make_client(tmp_path)
    with client:
        resp = client.post(
            "/api/lyrics/export",
            json={
                "title": "Aseda: Thanksgiving / 2026",
                "artist": "IPHC",
                "language": "tw",
                "raw_lyrics": "[Verse 1]\nYɛda W'ase,\nOnyame Ɔhene.",
                "slide_lines": 2,
                "ascii_fallback": False,
            },
        )
        assert resp.status_code == 200
        body = resp.json()
        assert body["filename"] == "Aseda Thanksgiving 2026.txt"
        assert body["slide_count"] == 1
        assert Path(body["path"]).is_file()
        assert "Yɛda W'ase\nOnyame Ɔhene" in Path(body["path"]).read_text(encoding="utf-8")

        vault_list = client.get("/api/lyrics/vault").json()
        assert len(vault_list) == 1
        assert vault_list[0]["title"] == "Aseda: Thanksgiving / 2026"
