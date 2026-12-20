"""IPHC Order-of-Service Slide Generator API routes (V1.1)."""

from __future__ import annotations

from typing import Literal

from fastapi import APIRouter, Depends, File, Form, Request, Response, UploadFile

from app.services.bulletin import FirstPage
from app.services import designer, scripture
from app.models import (
    CorrectionsResponse,
    CorrectionsUpdateRequest,
    SlideConfig,
    SlideGenerateRequest,
    SlideGenerateResponse,
    SlidePreviewRequest,
    SlidePreviewResponse,
    SlideTemplateInfo,
    SlideTemplatesResponse,
)
from app.services.slide_generator import SlideGeneratorError, SlideGeneratorService

router = APIRouter(prefix="/api/slides", tags=["slides"])


def read_upload(file: UploadFile) -> bytes:
    limit = 25 * 1024**2
    data = file.file.read(limit + 1)
    if len(data) > limit:
        raise SlideGeneratorError("Choose a file under 25 MB.", 413)
    return data


def get_slide_service(request: Request) -> SlideGeneratorService:
    """Retrieve the active SlideGeneratorService from FastAPI app state."""
    return request.app.state.slide_service


@router.post("/designer/layout")
def design_layout(payload: designer.Layout, svc: SlideGeneratorService = Depends(get_slide_service)):
    return designer.layout(svc, payload)


@router.get("/designer/presets", response_model_exclude_none=True)
def list_presets(svc: SlideGeneratorService = Depends(get_slide_service)) -> list[designer.Preset]:
    return designer.presets(svc)


@router.post("/designer/presets", response_model_exclude_none=True)
def save_preset(payload: designer.Preset, svc: SlideGeneratorService = Depends(get_slide_service)) -> list[designer.Preset]:
    return designer.presets(svc, payload)


@router.post("/designer/images/{kind}")
def save_image(kind: Literal["logo", "background"], file: UploadFile = File(...),
               svc: SlideGeneratorService = Depends(get_slide_service)):
    data = file.file.read(8 * 1024**2 + 1)
    return {"key": designer.store_image(svc.config_manager.data_dir, data, kind)}


@router.get("/designer/images/{kind}/{key}")
def read_image(kind: Literal["logo", "background"], key: str,
               svc: SlideGeneratorService = Depends(get_slide_service)):
    data = designer.asset(svc.config_manager.data_dir, key, kind)
    return Response(data, media_type="image/png" if kind == "logo" else "image/jpeg")


@router.post("/designer/scriptures")
def design_scriptures(payload: designer.ScriptureDeck, svc: SlideGeneratorService = Depends(get_slide_service)):
    return designer.scripture_deck(svc, payload)


@router.post("/scriptures", response_model=scripture.Sheet)
def prepare_scriptures(
    request: scripture.Prepare,
    svc: SlideGeneratorService = Depends(get_slide_service),
) -> scripture.Sheet:
    """Read the full bulletin or update its separate EasyWorship checklist."""
    return scripture.prepare(request, svc)


@router.post("/scriptures/lookup", response_model=scripture.Passage)
def preview_passage(
    request: scripture.Lookup,
    svc: SlideGeneratorService = Depends(get_slide_service),
) -> scripture.Passage:
    bible = {book["name"]: book["chapters"] for book in svc.load_kjv_bible()}
    return scripture.lookup(request.reference, bible, preview=True)


@router.get("/config", response_model=SlideConfig)
def get_slide_config(svc: SlideGeneratorService = Depends(get_slide_service)) -> SlideConfig:
    """Return persistent /data/slide_config.json settings."""
    return svc.load_slide_config()


@router.post("/config", response_model=SlideConfig)
def update_slide_config(
    payload: SlideConfig,
    svc: SlideGeneratorService = Depends(get_slide_service),
) -> SlideConfig:
    """Validate and atomically save /data/slide_config.json."""
    return svc.save_slide_config(payload)


@router.get("/corrections", response_model=CorrectionsResponse)
def get_corrections(svc: SlideGeneratorService = Depends(get_slide_service)) -> CorrectionsResponse:
    """Return /data/corrections.txt raw text and active rules."""
    return svc.load_corrections()


@router.post("/corrections", response_model=CorrectionsResponse)
def update_corrections(
    payload: CorrectionsUpdateRequest,
    svc: SlideGeneratorService = Depends(get_slide_service),
) -> CorrectionsResponse:
    """Atomically save /data/corrections.txt rules."""
    return svc.save_corrections(payload.raw_text)


@router.get("/templates", response_model=SlideTemplatesResponse)
def list_templates(svc: SlideGeneratorService = Depends(get_slide_service)) -> SlideTemplatesResponse:
    """List default read-only and custom /data/templates/ .pptx decks."""
    return svc.list_templates()


@router.post("/templates/upload", response_model=SlideTemplateInfo)
def upload_template(
    file: UploadFile = File(...),
    svc: SlideGeneratorService = Depends(get_slide_service),
) -> SlideTemplateInfo:
    """Validate and store a custom .pptx template inside /data/templates/."""
    content = read_upload(file)
    return svc.save_uploaded_template(file.filename or "", content)


@router.post("/parse-pdf", response_model=SlidePreviewResponse)
def parse_bulletin_pdf(
    file: UploadFile = File(...),
    template_path: str | None = Form(None),
    svc: SlideGeneratorService = Depends(get_slide_service),
) -> SlidePreviewResponse:
    """Parse an uploaded order-of-service PDF and return slide preview + warnings."""
    fname = (file.filename or "").lower()
    if not fname.endswith(".pdf"):
        raise SlideGeneratorError("Please upload a valid .pdf bulletin file.", 400)
    layout = FirstPage()
    raw_text = svc.extract_pdf_text(read_upload(file), layout=layout)
    return svc.preview_slides(SlidePreviewRequest(raw_text=raw_text, template_path=template_path), layout=layout)


@router.post("/preview", response_model=SlidePreviewResponse)
def preview_slides(
    payload: SlidePreviewRequest,
    svc: SlideGeneratorService = Depends(get_slide_service),
) -> SlidePreviewResponse:
    """Parse order-of-service text or validate edited slides before generating .pptx."""
    return svc.preview_slides(payload)


@router.post("/generate", response_model=SlideGenerateResponse)
def generate_slides(
    payload: SlideGenerateRequest,
    svc: SlideGeneratorService = Depends(get_slide_service),
) -> SlideGenerateResponse:
    """Atomically build .pptx deck(s) inside ./temp/ and deliver to /data/exports/."""
    return svc.generate_decks(payload)
