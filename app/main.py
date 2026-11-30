"""API local de upload, OCR e extração com revisão humana."""

import asyncio
import importlib.util
import threading
import time
from typing import Literal

from fastapi import FastAPI, File, HTTPException, Query, UploadFile

from app.config import settings
from app.extraction_contract import build_extraction_response
from app.field_parser import parse_fields
from app.image_preprocessing import decode_image_bytes, preprocess_image
from app.image_processing import ImageValidationError, validate_image_bytes
from app.ocr_engine import OCREngineUnavailable, PaddleOCREngine
from app.schemas import ExtractionResponse, HealthResponse, OCREngineStatus

ocr_engine = PaddleOCREngine()
inference_guard = threading.BoundedSemaphore(value=1)


class OCRBusy(RuntimeError):
    """Outra inferência ainda utiliza o motor local."""


def _run_extraction(data: bytes, side: Literal["front", "back", "unknown"]) -> ExtractionResponse:
    if not inference_guard.acquire(blocking=False):
        raise OCRBusy
    try:
        start = time.perf_counter()
        image_bgr, orientation_applied = decode_image_bytes(data)
        processed = preprocess_image(image_bgr)
        transformations = processed.metadata.transformations.copy()
        if orientation_applied:
            transformations.insert(0, "exif_transpose")
        inference = ocr_engine.predict_image(processed.image_bgr)
        parsed = parse_fields(inference.detections)
        return build_extraction_response(
            parsed,
            side=side,
            width=processed.metadata.output_width,
            height=processed.metadata.output_height,
            processing_ms=round((time.perf_counter() - start) * 1000, 2),
            transformations=transformations,
        )
    finally:
        inference_guard.release()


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


@app.post("/v1/documents/extract", response_model=ExtractionResponse, tags=["documents"])
async def extract_document(
    image: UploadFile = File(...),
    side: Literal["front", "back", "unknown"] = Query("unknown"),
) -> ExtractionResponse:
    """Valida e processa imagem sem reter upload ou resultados em disco."""

    try:
        data = await image.read(settings.max_image_bytes + 1)
        validate_image_bytes(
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

    try:
        return await asyncio.wait_for(
            asyncio.to_thread(_run_extraction, data, side),
            timeout=settings.ocr_timeout_seconds,
        )
    except OCRBusy as exc:
        raise HTTPException(
            status_code=429,
            detail={"code": "ocr_busy", "message": "motor OCR ocupado; tente novamente"},
        ) from exc
    except OCREngineUnavailable as exc:
        raise HTTPException(
            status_code=503,
            detail={"code": "ocr_engine_unavailable", "message": "motor OCR local indisponível"},
        ) from exc
    except TimeoutError as exc:
        raise HTTPException(
            status_code=504,
            detail={"code": "ocr_timeout", "message": "tempo limite do OCR excedido"},
        ) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail={"code": "ocr_processing_error", "message": "falha ao processar imagem"},
        ) from exc
