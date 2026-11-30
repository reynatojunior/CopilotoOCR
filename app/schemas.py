"""Contratos HTTP da Etapa 02."""

from typing import Literal

from pydantic import BaseModel, Field


class OCREngineStatus(BaseModel):
    name: str = Field(description="Nome do motor planejado")
    available: bool
    reason: str = Field(description="Motivo técnico sem dados pessoais")


class HealthResponse(BaseModel):
    status: Literal["ok"]
    service: str
    schema_version: Literal["1.0"]
    ocr_engine: OCREngineStatus


class ImageValidationSummary(BaseModel):
    format: Literal["JPEG", "PNG"]
    mime_type: Literal["image/jpeg", "image/png"]
    width: int
    height: int
    pixels: int
    exif_orientation: int | None
    exif_transposed: bool
