"""Developer-only Chromium checks against an isolated temporary booth."""

import os
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import urlopen

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]


def check(base, data):
    errors = []
    external = []
    views = 0
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(executable_path=os.getenv("CHROMIUM_PATH"))
        context = browser.new_context(
            permissions=["clipboard-read", "clipboard-write"],
            reduced_motion="reduce",
            service_workers="block",
        )
        page = context.new_page()
        page.set_default_timeout(6000)
        page.on("pageerror", lambda err: errors.append(str(err)))
        page.on("console", lambda msg: errors.append(msg.text) if msg.type == "error" else None)
        page.on("response", lambda r: errors.append((r.status, r.url)) if r.status >= 400 else None)

        def local_only(route):
            if urlsplit(route.request.url).netloc != urlsplit(base).netloc:
                external.append(route.request.url)
                route.abort()
            else:
                route.continue_()

        # Routing disables the HTTP cache. A network-off browser would block loopback too.
        context.route("**/*", local_only)
        page.goto(base, wait_until="networkidle")
        for width, height in ((1366, 768), (768, 900), (375, 812), (320, 690)):
            page.set_viewport_size({"width": width, "height": height})
            for theme in ("dark", "light"):
                if page.locator("html").get_attribute("data-theme") != theme:
                    page.click("#btn-theme-toggle")
                page.reload(wait_until="networkidle")
                assert page.locator("html").get_attribute("data-theme") == theme
                page.evaluate("document.fonts.ready")
                assert page.evaluate("document.fonts.check('16px Inter', 'Mɛkra Ɔ ŋ')")
                expect(page.locator(".tab-nav")).to_have_attribute(
                    "aria-orientation", "vertical" if width >= 1050 else "horizontal"
                )
                for key in ("lyrics", "media", "setlist", "slides"):
                    page.click("#tab-btn-" + key)
                    assert page.is_visible("#panel-" + key)
                    if width == 1366 and key == "lyrics":
                        box = page.locator("#btn-lyrics-copy").bounding_box()
                        assert box["y"] + box["height"] <= height, box
                    if key == "slides":
                        page.click("#slides-settings-details summary")
                    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), (
                        theme,
                        width,
                        key,
                    )
                    views += 1
                for button, dialog in (
                    ("#btn-open-settings", "#settings-modal"),
                    ("#btn-help", "#booth-help"),
                ):
                    page.click(button)
                    page.wait_for_selector(dialog + "[open]")
                    assert page.locator(dialog).evaluate("e => e.scrollWidth <= e.clientWidth"), (
                        width,
                        dialog,
                    )
                    if dialog == "#settings-modal":
                        for index in (1, 2, 0):
                            page.locator(".settings-pages button").nth(index).click()
                            expect(page.locator(".form-section").nth(index)).to_be_visible()
                            assert page.locator("#settings-form").evaluate(
                                "e => e.scrollWidth <= e.clientWidth"
                            ), (width, index)
                            if index:
                                views += 1
                    else:
                        expect(page.locator("#booth-help .relevant")).to_have_attribute("data-help", "slides")
                        page.keyboard.press("Tab")
                        expect(page.locator("#booth-help .modal-body")).to_be_focused()
                    page.keyboard.press("Escape")
                    assert not page.is_visible(dialog)
                    views += 1
        page.set_viewport_size({"width": 1366, "height": 768})
        page.click("#tab-btn-lyrics")
        page.keyboard.press("ArrowDown")
        assert page.is_visible("#panel-media")
        page.keyboard.press("ArrowUp")
        page.keyboard.press("ArrowRight")
        assert page.is_visible("#panel-media")
        page.keyboard.press("/")
        assert page.is_visible("#panel-lyrics")
        page.click("#folder-status")
        expect(page.locator("#input-ew7-videos")).to_be_visible()
        page.keyboard.press("Escape")
        assert page.is_disabled("#expand-lyrics")
        page.fill("#lyrics-title", "Mɛkra")
        page.select_option("#lyrics-language", "tw")
        # If formatting fails, the operator must never be shown the previous song.
        page.fill("#lyrics-raw", "First song")
        page.wait_for_selector(".slide-card")
        page.route("**/api/lyrics/format", lambda route: route.fulfill(body="invalid"))
        page.fill("#lyrics-raw", "Different song")
        expect(page.locator(".slides-empty")).to_contain_text("Preview unavailable")
        assert page.is_disabled("#expand-lyrics")
        page.unroute("**/api/lyrics/format")
        page.fill("#lyrics-raw", "[Verse]\nMɛkra\nƆhene\nYɛda ")
        page.locator("#letters button").nth(2).click()
        page.wait_for_selector(".slide-card:nth-child(2)")
        page.click("#expand-lyrics")
        assert page.is_disabled("#previous-slide")
        expect(page.locator("#expanded-words")).to_have_text("Mɛkra\nƆhene")
        page.keyboard.press("ArrowRight")
        expect(page.locator("#expanded-words")).to_have_text("Yɛda ŋ")
        assert page.is_disabled("#next-slide")
        page.keyboard.press("Escape")
        expect(page.locator("#expand-lyrics")).to_be_focused()
        page.click(".slide-card:nth-child(2)")
        expect(page.locator("#expanded-number")).to_have_text("2 / 2")
        page.click("#previous-slide")
        expect(page.locator("#expanded-number")).to_have_text("1 / 2")
        page.keyboard.press("Escape")
        page.keyboard.press("Control+Enter")
        page.wait_for_selector("#lyrics-action-feedback.success")
        assert page.evaluate("navigator.clipboard.readText()") == "Mɛkra\nƆhene\n\nYɛda ŋ"
        page.click("#btn-lyrics-export")
        expect(page.locator("#lyrics-action-feedback")).to_contain_text("Exported")
        assert (data / "exports/Mɛkra.txt").read_bytes() == "Mɛkra\nƆhene\n\nYɛda ŋ\n".encode()
        page.click("#btn-lyrics-clear")
        page.fill("#lyrics-query-input", "Mekra")
        page.click("#btn-lyrics-search")
        expect(page.locator("#lyrics-title")).to_have_value("Mɛkra")
        page.click("#tab-btn-setlist")
        page.click("#use-example")
        assert len(page.input_value("#setlist-raw").splitlines()) == 3
        assert "Mɛkra" in page.input_value("#setlist-raw")
        page.fill("#setlist-raw", "1. Mekra\n2. Absent Song")
        page.click("#btn-setlist-parse")
        page.wait_for_selector("#btn-setlist-run")
        assert page.is_checked("#vault-only")
        page.click("#btn-setlist-run")
        page.wait_for_selector(".status-needs_review")
        page.wait_for_selector(".status-done")
        page.click("#tab-btn-slides")
        page.click("#btn-slides-sample")
        page.wait_for_selector("#preview-slide-ref-2")
        page.fill("#preview-slide-ref-2", "John 3:16")
        assert not page.input_value("#preview-slide-verse-2")
        assert page.is_disabled("#btn-slides-generate")
        page.click("#btn-slides-recheck")
        import re

        expect(page.locator("#preview-slide-verse-2")).to_have_value(re.compile("God so loved"))
        page.click("#btn-slides-generate")
        page.wait_for_selector("#slides-output-box:not(.hidden)")
        assert len(list((data / "exports").glob("*.pptx"))) == 2
        page.fill("#slides-raw-text", "1. Different bulletin")
        assert page.is_disabled("#btn-slides-generate")
        page.click("#btn-open-settings")
        page.locator(".settings-pages button").nth(1).click()
        page.select_option("#input-slide-lines", "4")
        page.click("#btn-save-settings")
        page.wait_for_selector("#settings-feedback.success")
        page.keyboard.press("Escape")
        page.reload(wait_until="networkidle")
        assert page.is_checked("#lyrics-slide-lines-4")
        browser.close()
    print(f"{views} views, 9 cache-disabled reloads. Errors: {errors}. External requests: {external}")
    assert not errors and not external
    assert not list((data.parent / "temp").iterdir())


def main():
    with tempfile.TemporaryDirectory(prefix="booth test ") as temp, socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
        sock.close()
        base = f"http://127.0.0.1:{port}"
        code = (
            "import sys,uvicorn; from pathlib import Path; from app.main import create_app, ConfigManager; "
            "uvicorn.run(create_app(ConfigManager(Path(sys.argv[1]))),host='127.0.0.1',"
            "port=int(sys.argv[2]),access_log=False,proxy_headers=False)"
        )
        server = subprocess.Popen(
            [os.getenv("BOOTH_PYTHON", sys.executable), "-c", code, temp, str(port)], cwd=ROOT
        )
        try:
            for _ in range(100):
                try:
                    with urlopen(base, timeout=1):
                        break
                except OSError:
                    time.sleep(0.1)
            check(base, Path(temp) / "data")
        finally:
            server.terminate()
            server.wait(timeout=10)


if __name__ == "__main__":
    main()
