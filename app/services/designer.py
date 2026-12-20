"""Local, editable PowerPoint designs and template-derived preview geometry."""
from __future__ import annotations

from base64 import b64encode
from hashlib import sha256
from io import BytesIO
import os
from pathlib import Path
import re
from threading import Lock
from typing import Literal
import uuid

from PIL import Image, ImageOps
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.oxml.xmlchemy import OxmlElement
from pptx.util import Pt
from pydantic import BaseModel, Field, TypeAdapter, ValidationError

from app.config import require_local_storage
from app.models import ExportOptions, SlideDesign, SlideItem
from app.services.bulletin import calendar_date
from app.services.media_engine import sanitize_filename
from app.services.scripture import Prepare, lookup, prepare
from app.services.slide_generator import (
    LINE_K, SlideGeneratorError, SlideGeneratorService, compose_slide, count_lines, find_prototypes, validate_template_file,
)

ALIGN = {"left": PP_ALIGN.LEFT, "center": PP_ALIGN.CENTER, "right": PP_ALIGN.RIGHT, "justify": PP_ALIGN.JUSTIFY}
STORE_LOCK = Lock()
FOLDER = "slide_designs"


class Preset(BaseModel, extra="forbid"):
    name: str = Field(min_length=1, max_length=48)
    design: SlideDesign


class Layout(BaseModel):
    slides: list[SlideItem] = Field(min_length=1, max_length=250)
    template_path: str | None = None


class ScriptureDeck(ExportOptions, extra="forbid"):
    raw_text: str = Field(min_length=1, max_length=100000)
    revision: str = Field(pattern=r"^[a-f0-9]{64}$")
    indices: list[int] = Field(min_length=1, max_length=40)
    template_path: str | None = None
    mode: Literal["preview", "combined", "individual"] = "preview"
    designs: list[SlideDesign] = Field(default_factory=list, max_length=250)
    service_date: str = Field(default="", max_length=32)
    service_name: str = Field(default="", max_length=38)


def _raster(content: bytes, kind: str) -> bytes:
    """Decode a single bounded raster, honour orientation and discard source metadata."""
    try:
        with Image.open(BytesIO(content), formats=["PNG", "JPEG"]) as source:
            if kind == "preview" and source.format == "JPEG":
                # IPHC embeds an 8000 x 5331 photograph. Decode at reduced resolution.
                source.draft("RGB", (1100, 640))
            if source.width * source.height > 16_000_000 or getattr(source, "n_frames", 1) != 1:
                raise SlideGeneratorError("Choose a still image up to 16 megapixels.", 422)
            im = ImageOps.exif_transpose(source).convert("RGBA")
        output = BytesIO()
        if kind == "logo":
            image = ImageOps.pad(im, (512, 512), method=Image.Resampling.LANCZOS, color=(0, 0, 0, 0))
            image.info.clear()
            image.save(output, "PNG")
        else:
            if kind == "background":
                im = ImageOps.fit(im, (1600, 900), method=Image.Resampling.LANCZOS)
            else:
                im.thumbnail((1200, 900))
            image = Image.new("RGB", im.size, "#101623")
            image.paste(im, mask=im.getchannel("A"))
            image.save(output, "JPEG", quality=91)
        return output.getvalue()
    except (OSError, ValueError, SyntaxError, Image.DecompressionBombError) as exc:
        raise SlideGeneratorError("Choose a readable PNG or JPEG image.", 422) from exc


def _path(root: Path, name: str) -> Path:
    folder = root / FOLDER
    target = folder / name
    require_local_storage(root, folder, target)
    return target


def asset(root: Path, key: str, kind: str) -> bytes:
    if not re.fullmatch("[a-f0-9]{64}", key) or kind not in {"background", "logo"}:
        raise SlideGeneratorError("Choose an uploaded image.", 422)
    path = _path(root, key + (".png" if kind == "logo" else ".jpg"))
    if path.is_file() and path.stat().st_size <= 8 * 1024**2:
        content = path.read_bytes()
        if sha256(content).hexdigest() == key:
            return content
    raise SlideGeneratorError("A design image is missing or changed. Upload it again.", 422)


def store_image(root: Path, content: bytes, kind: str) -> str:
    if len(content) > 8 * 1024**2:
        raise SlideGeneratorError("Choose an image up to 8 MB.", 413)
    normalized = _raster(content, kind)
    key = sha256(normalized).hexdigest()
    with STORE_LOCK:
        path = _path(root, key + (".png" if kind == "logo" else ".jpg"))
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_name("." + uuid.uuid4().hex + ".tmp")
        try:
            tmp.write_bytes(normalized)
            os.replace(tmp, path)
        finally:
            tmp.unlink(missing_ok=True)
    return key


def presets(svc: SlideGeneratorService, new: Preset | None = None) -> list[Preset]:
    root = svc.config_manager.data_dir
    with STORE_LOCK:
        path = _path(root, "presets.json")
        try:
            saved = TypeAdapter(list[Preset]).validate_json(path.read_bytes()) if path.exists() else []
        except ValidationError as exc:
            raise SlideGeneratorError("Saved designs cannot be read. Restore the backup.", 503) from exc
        if new:
            new.name = " ".join(new.name.split())
            if not new.name:
                raise SlideGeneratorError("Enter a preset name.", 422)
            if any(p.name.casefold() == new.name.casefold() for p in saved):
                raise SlideGeneratorError("That name is already saved. Choose a different name.", 409)
            if len(saved) >= 100:
                raise SlideGeneratorError("The preset library is full.", 422)
            if new.design.logo:
                asset(root, new.design.logo, "logo")
            if new.design.background and not new.design.background.startswith("#"):
                asset(root, new.design.background, "background")
            saved.append(new)
            svc._atomic_write_text(path, TypeAdapter(list[Preset]).dump_json(saved, exclude_none=True).decode())
        return saved


def apply_design(prs, slide, design: SlideDesign, root: Path) -> None:
    """Mutate only the new clone. Text stays in editable runs and the logo is a picture."""
    for shape in slide.shapes:
        if not shape.has_text_frame or not shape.text.strip():
            continue
        for p in shape.text_frame.paragraphs:
            if design.align:
                p.alignment = ALIGN[design.align]
            if design.spacing:
                p.line_spacing = design.spacing
            for r in p.runs:
                if design.font:
                    r.font.name = design.font
                    for tag in ("a:ea", "a:cs"):
                        node = r._r.get_or_add_rPr().find(qn(tag))
                        if node is not None:
                            node.set("typeface", design.font)
                if design.size:
                    r.font.size = Pt(design.size)
                if design.color:
                    r.font.color.rgb = RGBColor.from_string(design.color[1:].upper())
                for attr in ("bold", "italic", "underline"):
                    if getattr(design, attr) is not None:
                        setattr(r.font, attr, getattr(design, attr))
    if design.background:
        background = slide.background.fill
        background.solid()
        if design.background.startswith("#"):
            background.fore_color.rgb = RGBColor.from_string(design.background[1:].upper())
        else:
            data = asset(root, design.background, "background")
            _, rid = slide.part.get_or_add_image_part(BytesIO(data))
            props = slide._element.find(".//" + qn("p:bgPr"))
            fill = OxmlElement("a:blipFill")
            blip = OxmlElement("a:blip")
            blip.set(qn("r:embed"), rid)
            fill.append(blip)
            stretch = OxmlElement("a:stretch")
            stretch.append(OxmlElement("a:fillRect"))
            fill.append(stretch)
            props.replace(props.find(qn("a:solidFill")), fill)
    if design.logo:
        picture = asset(root, design.logo, "logo")
        corner = design.corner or "top-right"
        edge = round(prs.slide_height * (design.scale or 10) / 100)
        pad = round(prs.slide_height * .025)
        left = pad if corner.endswith("left") else prs.slide_width - pad - edge
        top = pad if corner.startswith("top") else prs.slide_height - pad - edge
        slide.shapes.add_picture(BytesIO(picture), left, top, edge, edge).name = "Church logo"


def _color(node, fallback):
    if node is not None:
        rgb = node.find(qn("a:solidFill") + "/" + qn("a:srgbClr"))
        if rgb is not None and re.fullmatch(r"[\da-fA-F]{6}", rgb.get("val", "")):
            return "#" + rgb.get("val")
    return fallback


def _shape(shape):
    box = dict(x=shape.left.pt, y=shape.top.pt, w=shape.width.pt, h=shape.height.pt)
    if not shape.has_text_frame or not shape.text.strip():
        return {**box, "fill": _color(shape._element.find(qn("p:spPr")), "transparent")}
    tf = shape.text_frame
    line = shape._element.find(qn("p:spPr") + "/" + qn("a:ln"))
    if line is not None and line.find(qn("a:solidFill")) is not None:
        box["stroke"] = _color(line, "#FFFFFF")
    lines = []
    for p in tf.paragraphs:
        if not p.runs:
            continue
        font = p.runs[0].font
        lines.append(dict(
            text=p.text, font=font.name or "Tahoma", size=font.size.pt if font.size else 24,
            bold=bool(font.bold), italic=bool(font.italic), underline=bool(font.underline),
            align=next((k for k, v in ALIGN.items() if v == p.alignment), "left"),
            spacing=p.line_spacing if isinstance(p.line_spacing, float) else 1.0,
            color=_color(p.runs[0]._r.find(qn("a:rPr")), "#FFFFFF"),
            before=p.space_before.pt if p.space_before else 0, after=p.space_after.pt if p.space_after else 0,
        ))
    return {**box, "lines": lines, "center": tf.vertical_anchor == MSO_ANCHOR.MIDDLE,
            "insets": [v.pt if v else 0 for v in (tf.margin_top, tf.margin_right, tf.margin_bottom, tf.margin_left)]}


def design_warnings(slides, template_path, config):
    """Recheck changed text against the template after the operator leaves the designer."""
    changed = [(i, s) for i, s in enumerate(slides, 1) if s.design and
               any((s.design.font, s.design.size, s.design.spacing, s.design.bold, s.design.italic))]
    if not changed:
        return []
    prs = Presentation(str(template_path))
    prototypes = find_prototypes(prs)
    warnings = []
    for index, item in changed:
        slide = compose_slide(prs, prototypes, item, config)
        for shape in slide.shapes:
            if not shape.has_text_frame or not shape.text.strip():
                continue
            box = _shape(shape)
            top, right, bottom, left = box["insets"]
            width = max(1, box["w"] - left - right)
            needed = top + bottom
            for line in box["lines"]:
                size = item.design.size or line["size"]
                spacing = item.design.spacing or line["spacing"]
                needed += count_lines(line["text"], width / 72, size) * size * spacing * LINE_K
                needed += line["before"] + line["after"]
            if needed > box["h"] + 5:
                warnings.append(f"Slide {index} (design): text may overflow. Check the font size and line spacing.")
                break
    return warnings


def _template(svc, path):
    require_local_storage(svc.config_manager.data_dir, svc.templates_dir)
    selected = svc.resolve_template_path(path)
    if not selected or not validate_template_file(selected)[0]:
        raise SlideGeneratorError("Choose a valid IPHC template before designing.", 422)
    return selected


def layout(svc: SlideGeneratorService, request: Layout) -> dict:
    """Return original shape coordinates in points and one thumbnail per background."""
    prs = Presentation(str(_template(svc, request.template_path)))
    if not (72 <= prs.slide_width.pt <= 4032 and 72 <= prs.slide_height.pt <= 4032):
        raise SlideGeneratorError("Choose a template with standard slide dimensions.", 422)
    prototypes = find_prototypes(prs)
    config = svc.load_slide_config()
    pages, pictures = [], {}
    for item in request.slides:
        slide = compose_slide(prs, prototypes, item, config)
        bg = slide._element.find(".//" + qn("p:bgPr"))
        source = _color(bg, "#111827")
        crop = [0] * 4
        if bg is not None:
            blip = bg.find(".//" + qn("a:blip"))
            if blip is not None and blip.get(qn("r:embed")):
                part = slide.part.related_part(blip.get(qn("r:embed")))
                source = str(part.partname)
                if source not in pictures:
                    pictures[source] = b64encode(_raster(part.blob, "preview")).decode("ascii")
                rect = bg.find(".//" + qn("a:fillRect"))
                if rect is not None:
                    try:
                        crop = [int(rect.get(side, "0")) / 100000 for side in "ltrb"]
                    except ValueError as exc:
                        raise SlideGeneratorError("Check the template background crop.", 422) from exc
                    if any(abs(side) > 1 for side in crop):
                        raise SlideGeneratorError("Choose a less cropped template background.", 422)
        pages.append({"background": source, "crop": crop, "boxes": [_shape(s) for s in slide.shapes]})
    return {"width": prs.slide_width.pt, "height": prs.slide_height.pt, "pictures": pictures, "pages": pages}


def scripture_deck(svc: SlideGeneratorService, req: ScriptureDeck):
    """Re-read the reviewed occurrences and local Bible for both preview and export."""
    sheet = prepare(Prepare(raw_text=req.raw_text), svc)
    if sheet.revision != req.revision:
        raise SlideGeneratorError("Scriptures changed. Refresh the checklist and review your selection.", 409)
    if len(set(req.indices)) != len(req.indices) or any(i < 0 or i >= len(sheet.entries) for i in req.indices):
        raise SlideGeneratorError("Choose valid checklist entries.", 422)
    bible = {b["name"]: b["chapters"] for b in svc.load_kjv_bible()}
    slides, groups = [], []
    for index in req.indices:
        entry = sheet.entries[index]
        if not entry.valid:
            raise SlideGeneratorError("Correct invalid passages before designing.", 422)
        passage = lookup(entry.reference, bible, preview=True)
        if len(slides) + passage.count > 250:
            raise SlideGeneratorError("Choose up to 250 verses per export. Split the selection.", 422)
        book = entry.reference.rsplit(" ", 1)[0]
        group = [SlideItem(type="passage", ref=f"{book} {v}  ·  KJV", verse=text) for v, text in passage.verses]
        groups.append((entry.reference, group))
        slides.extend(group)
    if req.mode == "preview":
        result = layout(svc, Layout(slides=slides, template_path=req.template_path))
        result["labels"] = [s.ref for s in slides]
        return result
    if len(req.designs) != len(slides):
        raise SlideGeneratorError("Reopen the designer to review every scripture slide.", 422)
    for item, style in zip(slides, req.designs):
        item.design = style
    day = calendar_date(req.service_date)
    if not day:
        raise SlideGeneratorError("Check the service date before saving.", 422)
    target = svc.config_manager.export_folder() / day.isoformat()
    require_local_storage(target)
    stem = f"{day.isoformat()}_{sanitize_filename(req.service_name.strip() or 'Service', 38)}_KJV"
    if req.mode == "combined":
        decks = [("scripture", stem + "_Scriptures", slides)]
    else:
        decks = [("scripture", f"{stem}_{i:02}_{sanitize_filename(ref.replace(':', '-'), 40)}", group)
                 for i, (ref, group) in enumerate(groups, 1)]
    template = _template(svc, req.template_path)
    config = svc.load_slide_config()
    return svc.publish(decks, template, target, config, design_warnings(slides, template, config),
                       req, req.service_name, req.theme or "KJV Scriptures")
