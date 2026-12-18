"""IPHC Order-of-Service Slide Generator API routes (V1.1)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, File, Form, Request, UploadFile

from app.services.bulletin import FirstPage
from app.services import scripture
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
