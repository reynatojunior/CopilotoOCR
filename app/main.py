"""Aplicação FastAPI mínima do CoPilotoOCR."""

import importlib.util

from fastapi import FastAPI

from app.config import settings
from app.schemas import HealthResponse, OCREngineStatus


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
