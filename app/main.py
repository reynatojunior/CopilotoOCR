"""Aplicação FastAPI mínima do CoPilotoOCR."""

import importlib.util
from typing import Literal

from fastapi import FastAPI, File, HTTPException, Query, UploadFile

from app.config import settings
from app.image_processing import ImageValidationError, validate_image_bytes
from app.schemas import HealthResponse, ImageValidationSummary, OCREngineStatus


def detect_ocr_engine() -> OCREngineStatus:
    """Indica apenas disponibilidade dos pacotes; não carrega modelos nem dados."""

    paddle_available = importlib.util.find_spec("paddle") is not None
    paddleocr_available = importlib.util.find_spec("paddleocr") is not None
    available = paddle_available and paddleocr_available

    if available:
        reason = "pacotes_instalados_modelo_nao_carregado"
    elif not paddle_available and not paddleocr_available:
        reason = "paddle_e_paddleocr_nao_instalados"
    elif not paddle_available:
        reason = "paddle_nao_instalado"
    else:
        reason = "paddleocr_nao_instalado"

    return OCREngineStatus(
        name=settings.ocr_engine_name,
        available=available,
        reason=reason,
    )


app = FastAPI(
    title="CoPilotoOCR",
    description="Prova de conceito local para OCR de documentos sintéticos.",
    version="0.1.0",
    debug=False,
)


@app.get("/health", response_model=HealthResponse, tags=["infra"])
def health() -> HealthResponse:
    """Verifica o serviço sem expor texto, imagens ou dados pessoais."""

    return HealthResponse(
        status="ok",
        service=settings.service_name,
        schema_version="1.0",
        ocr_engine=detect_ocr_engine(),
    )


@app.post("/v1/documents/extract", tags=["documents"])
async def extract_document(
    image: UploadFile = File(...),
    side: Literal["front", "back", "unknown"] = Query("unknown"),
) -> None:
    """Valida o upload; a inferência OCR será conectada em etapas posteriores."""

    try:
        data = await image.read(settings.max_image_bytes + 1)
        validated = validate_image_bytes(
            data,
            image.content_type,
            max_image_bytes=settings.max_image_bytes,
            max_image_pixels=settings.max_image_pixels,
        )
    except ImageValidationError as exc:
        raise HTTPException(
            status_code=exc.status_code,
            detail={"code": exc.code, "message": exc.public_message},
        ) from exc
    finally:
        await image.close()

    summary = ImageValidationSummary(
        format=validated.format,
        mime_type=validated.mime_type,
        width=validated.width,
        height=validated.height,
        pixels=validated.pixels,
        exif_orientation=validated.exif_orientation,
        exif_transposed=validated.exif_transposed,
    )
    engine = detect_ocr_engine()
    raise HTTPException(
        status_code=503,
        detail={
            "code": "ocr_engine_unavailable" if not engine.available else "ocr_not_implemented",
            "message": (
                "upload validado, mas a inferência OCR ainda não está disponível nesta etapa"
            ),
            "side": side,
            "image": summary.model_dump(),
        },
    )
