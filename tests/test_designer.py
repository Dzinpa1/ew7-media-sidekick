"""Stage 6. Reopen real presentations and exercise the offline design endpoints."""
from concurrent.futures import ThreadPoolExecutor
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

from fastapi.testclient import TestClient
from PIL import Image
from pptx import Presentation
from pptx.enum.text import PP_ALIGN
from pptx.oxml.ns import qn
import pytest

from app.config import ConfigManager
from app.main import create_app
from app.services.designer import Preset, presets
from app.services.slide_generator import SlideGeneratorError, SlideGeneratorService

BASE = "/api/slides/"
API = BASE + "designer/"
RAW = "SERMON OF THE WEEK\nRomans 6:6-14, Jn 3:16.\nCURRENT EVENTS\nRom 6:6-14"
TEXT = "Mɛkra, hyira Awurade. Ɔhene ŋ."
ORIGINAL = {"type": "confession", "body": TEXT}


@pytest.fixture
def client(tmp_path):
    with TestClient(create_app(ConfigManager(tmp_path))) as c:
        yield c
    assert not list((tmp_path / "temp").iterdir())
    assert not list((tmp_path / "data").rglob("*.tmp"))


def image(c, kind):
    file = BytesIO()
    Image.new("RGBA", (320, 100), (34, 44, 123, 189)).save(file, "PNG")
    request = c.post(API + "images/" + kind, files={"file": ("..\\con.png", file.getvalue())})
    assert request.is_success
    key = request.json()["key"]
    response = c.get(API + f"images/{kind}/{key}")
    assert response.status_code == 200
    bitmap = Image.open(BytesIO(response.content))
    if kind == "logo":
        assert bitmap.size == (512, 512) and bitmap.getpixel((2, 2))[3] == 0
    else:
        assert bitmap.size == (1600, 900) and bitmap.format == "JPEG"
    return key


def test_real_preview_and_export_preserve_shapes_and_overrides(client):
    bg = image(client, "background")
    logo = image(client, "logo")
    design = dict(font="Georgia", size=30, color="#aabbcc", bold=False, italic=True, underline=True,
                  align="right", spacing=1.5, background=bg, logo=logo, scale=15, corner="bottom-left")
    slides = [dict(ORIGINAL, design=design), ORIGINAL, dict(ORIGINAL, design={"background":"#9854af"})]
    geometry = client.post(API + "layout", json={"slides":slides}).json()
    assert (geometry["width"], geometry["height"]) == (960, 540)
    assert len(geometry["pictures"]) == 1 and len(geometry["pages"]) == 3
    box = geometry["pages"][0]["boxes"][0]
    assert box["lines"][0]["text"] == TEXT
    checked = client.post(BASE + "preview", json={"slides":slides}).json()["slides"]
    assert checked[0]["design"] == design and checked[1]["design"] is None
    result = client.post(BASE + "generate", json={"slides":checked})
    output = result.json()["files"][0]["path"]
    deck = Presentation(output)
    first, original, third = deck.slides
    shape, logo_shape = first.shapes
    assert (shape.left.pt, shape.top.pt, shape.width.pt, shape.height.pt) == (box["x"], box["y"], box["w"], box["h"])
    assert shape.text == TEXT and logo_shape.name == "Church logo"
    assert logo_shape.width.pt == 81 and logo_shape.left.pt == 13.5 and logo_shape.top.pt == 445.5
    para = shape.text_frame.paragraphs[0]
    assert para.alignment == PP_ALIGN.RIGHT and para.line_spacing == 1.5
    font = para.runs[0].font
    assert (font.name, font.size.pt, str(font.color.rgb)) == ("Georgia",30,"AABBCC")
    assert font.italic and font.underline and font.bold is False
    assert original.shapes[0].text_frame.paragraphs[0].runs[0].font.name == "Tahoma"
    assert str(third.background.fill.fore_color.rgb) == "9854AF"
    blip = first._element.find(".//" + qn("p:bgPr") + "//" + qn("a:blip"))
    data = first.part.related_part(blip.get(qn("r:embed"))).blob
    assert data == client.get(API + "images/background/" + bg).content
    with ZipFile(output) as file:
        assert file.testzip() is None


@pytest.mark.parametrize("style", [
    {"size":9}, {"size":97}, {"font":"url(bad)"}, {"color":"#ccc"}, {"align":"end"},
    {"spacing":2.1}, {"background":"../../x"}, {"logo":"https://invalid.example"},
    {"corner":"middle"}, {"scale":100}, {"unexpected":"value"},
])
def test_invalid_design_rejected(client, style):
    response = client.post(BASE + "generate", json={"slides":[dict(ORIGINAL, design=style)]})
    assert response.status_code == 422


def test_preset_images_and_safe_storage(client, tmp_path):
    name = "Nhyira • Mɛkra ŋ"
    ref = image(client,"logo")
    preset = dict(name=name, design=dict(logo=ref, bold=False, align="left"))
    assert client.post(API+"presets",json=preset).json() == [preset]
    assert client.post(API+"presets",json={**preset,"name":"  "+name.upper()}).status_code == 409
    assert client.post(API+"presets",json={**preset,"name":"   "}).status_code == 422
    with TestClient(create_app(ConfigManager(tmp_path))) as c:
        assert c.get(API+"presets").json() == [preset]
    folder = tmp_path / "data" / "slide_designs"
    assert {f.name for f in folder.iterdir()} == {"presets.json",ref+".png"}
    (folder / (ref+".png")).write_bytes(b"wrong")
    assert client.get(API+"images/logo/"+ref).status_code == 422
    failed = client.post(BASE+"generate",json={"slides":[dict(ORIGINAL,design={"logo":ref})]})
    assert failed.status_code == 422 and not list(tmp_path.rglob("*.pptx"))
    f = folder / "presets.json"
    f.write_bytes(b"invalid")
    assert client.post(API+"presets",json=preset).status_code == 503
    assert f.read_bytes() == b"invalid"


def test_rejects_redirected_designs(client, tmp_path):
    outside = tmp_path / "outside"
    outside.mkdir()
    try:
        (tmp_path / "data" / "slide_designs").symlink_to(outside, target_is_directory=True)
    except OSError:
        pytest.skip("Folder symlinks unavailable")
    assert client.get(API+"presets").status_code == 503
    assert client.post(API+"presets",json={"name":"Example", "design":{}}).status_code == 503
    assert not list(outside.iterdir())


def test_presets_serialise_concurrent_adds(tmp_path):
    svc = SlideGeneratorService(ConfigManager(tmp_path))
    def save(i):
        try:
            presets(svc,Preset(name=f"Name {i}", design={"size":28}))
            return 200
        except SlideGeneratorError as exc:
            return exc.status_code
    with ThreadPoolExecutor(max_workers=3) as pool:
        assert sorted(pool.map(save,[1,2,1])) == [200,200,409]
    assert len(presets(svc)) == 2


def test_rejects_active_and_oversized_images(client):
    for payload, expected in ((b"<svg/>",422),(b"a" * (8*1024**2+1),413)):
        response = client.post(API+"images/background",files={"file":("bg.png", payload)})
        assert response.status_code == expected
    assert client.get(API+"images/logo/presets.json").status_code == 422
    assert client.get(API+"images/logo/"+("0"*64)).status_code == 422


def request_for(c, raw=RAW):
    plan = c.post(BASE+"scriptures",json={"raw_text":raw}).json()
    return dict(raw_text=raw, revision=plan["revision"],indices=[1,0],
                service_date="2026-12-06",service_name="Mɛkra / Morning")


def test_scripture_preview_and_exports_use_reviewed_order_and_preserve_progress(client):
    req = request_for(client)
    preview = client.post(API+"scriptures",json=req).json()
    assert len(preview["pages"]) == 10
    assert preview["labels"][0] == "John 3:16  ·  KJV"
    assert preview["labels"][-1] == "Romans 6:14  ·  KJV"
    req.update(mode="individual",designs=[{"font":"Verdana"}] + [{}]*9)
    files = client.post(API+"scriptures",json=req).json()["files"]
    assert [f["slide_count"] for f in files] == [1,9]
    for f in files:
        assert Path(f["path"]).parent.name == "2026-12-06"
        assert "Mɛkra" in f["filename"] and ":" not in f["filename"]
    req["mode"] = "combined"
    deck1 = client.post(API+"scriptures",json=req).json()["files"][0]
    deck2 = client.post(API+"scriptures",json=req).json()["files"][0]
    assert "(2)" in deck2["filename"] and Path(deck1["path"]).exists()
    slides = Presentation(deck1["path"]).slides
    assert [s.shapes[0].text.splitlines()[0] for s in slides] == preview["labels"]
    assert "God so loved" in slides[0].shapes[0].text
    assert slides[0].shapes[0].text_frame.paragraphs[0].runs[0].font.name == "Verdana"
    assert request_for(client)["revision"] == req["revision"]


def test_scripture_corrections_and_stale_saves(client):
    req = request_for(client)
    msg = dict(raw_text=RAW, revision=req["revision"], action="edit", index=0, reference="Ps 23:1")
    change = client.post(BASE+"scriptures",json=msg).json()
    assert client.post(API+"scriptures",json=req).status_code == 409
    req["revision"] = change["revision"]
    assert client.post(API+"scriptures",json=req).json()["labels"][-1] == "Psalms 23:1  ·  KJV"
    for invalid in ({"indices":[-1]}, {"indices":[8]}, {"indices":[1,1]}, {"indices":[]},
                    {"mode":"individual","service_date":"2026-02-29","designs":[{},{}]},
                    {"mode":"individual","designs":[{}]}, {"verses":["unverified"]}):
        assert client.post(API+"scriptures",json={**req,**invalid}).status_code == 422
    for text in ("Psalms 119 and Isaiah 1, Psalms 119", "Psalm 23:999, John 1:1"):
        data = request_for(client,text)
        data["indices"] = [0,1,2] if "119" in text else [0]
        assert client.post(API+"scriptures",json=data).status_code == 422


def test_batch_delivery_failure_rolls_back_just_the_new_files(client, tmp_path, monkeypatch):
    from app.services import slide_generator
    req = request_for(client)
    req.update(mode="individual",designs=[{}]*10)
    prior = client.post(API+"scriptures",json=req).json()["files"]
    deliver = slide_generator.atomic_deliver
    def fail_second(src, dest, name, ext):
        if "_02_" in name:
            raise PermissionError("locked")
        return deliver(src,dest,name,ext)
    monkeypatch.setattr(slide_generator,"atomic_deliver",fail_second)
    assert client.post(API+"scriptures",json=req).status_code == 423
    assert set(tmp_path.rglob("*.pptx")) == {Path(f["path"]) for f in prior}


def test_font_overflow_rechecked_after_text_edits(client):
    slides = [ORIGINAL, dict(ORIGINAL,body=TEXT*9,design={"font":"Georgia","size":85,"spacing":1.5})]
    for path in ("preview", "generate"):
        result = client.post(BASE+path,json={"slides":slides}).json()
        assert any("Slide 2 (design)" in w and "overflow" in w for w in result["warnings"])
        assert not any("Slide 1 (design)" in w for w in result["warnings"])
