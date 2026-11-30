"""Configuração segura e local do serviço."""

import os
from dataclasses import dataclass


def _int_env(name: str, default: int) -> int:
    value = os.getenv(name)
    if value is None:
        return default
    try:
        parsed = int(value)
    except ValueError as exc:
        raise ValueError(f"{name} deve ser um inteiro") from exc
    if parsed <= 0:
        raise ValueError(f"{name} deve ser positivo")
    return parsed


@dataclass(frozen=True)
class Settings:
    """Limites e bind padrão para execução local."""

    service_name: str = "copiloto-ocr"
    host: str = os.getenv("COPILOTO_OCR_HOST", "127.0.0.1")
    port: int = _int_env("COPILOTO_OCR_PORT", 8000)
    max_image_bytes: int = _int_env("COPILOTO_OCR_MAX_IMAGE_BYTES", 10 * 1024 * 1024)
    max_image_pixels: int = _int_env("COPILOTO_OCR_MAX_IMAGE_PIXELS", 20_000_000)
    ocr_timeout_seconds: int = _int_env("COPILOTO_OCR_TIMEOUT_SECONDS", 180)
    ocr_engine_name: str = "paddleocr"


settings = Settings()
