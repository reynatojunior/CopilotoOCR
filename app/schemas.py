"""Contratos HTTP da Etapa 02."""

from datetime import date
from typing import Literal

from pydantic import BaseModel, Field, field_validator

from app.validators import normalize_cpf, preserve_name, preserve_rg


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


class ExtractedFields(BaseModel):
    nome: str | None = None
    cpf: str | None = None
    rg: str | None = None
    data_nascimento: str | None = None
    filiacao: list[str] = Field(default_factory=list)
    numero_registro_cnh: str | None = None

    @field_validator("cpf")
    @classmethod
    def cpf_must_have_valid_check_digits(cls, value: str | None) -> str | None:
        if value is not None and normalize_cpf(value) != value:
            raise ValueError("CPF deve estar válido e no formato canônico")
        return value

    @field_validator("data_nascimento")
    @classmethod
    def birth_date_must_be_valid_iso(cls, value: str | None) -> str | None:
        if value is not None:
            try:
                parsed = date.fromisoformat(value)
            except ValueError as exc:
                raise ValueError("data de nascimento inválida") from exc
            if parsed.isoformat() != value or parsed > date.today():
                raise ValueError("data de nascimento deve ser ISO e não futura")
        return value

    @field_validator("nome", "rg", "numero_registro_cnh")
    @classmethod
    def scalar_text_must_not_have_replacement(cls, value: str | None) -> str | None:
        if value is not None and preserve_rg(value) is None:
            raise ValueError("texto vazio ou com caractere substituto")
        return value

    @field_validator("filiacao")
    @classmethod
    def filiations_must_have_intact_text(cls, values: list[str]) -> list[str]:
        if any(preserve_name(value) is None for value in values):
            raise ValueError("filiação vazia ou com caractere substituto")
        return values


class FieldEvidence(BaseModel):
    raw_text: str
    ocr_score: float = Field(ge=0, le=1)
    bbox: list[tuple[int, int]] = Field(min_length=4, max_length=4)
    side: Literal["front", "back", "unknown"]


class ProcessedImageInfo(BaseModel):
    width: int = Field(gt=0)
    height: int = Field(gt=0)
    transformations: list[str] = Field(default_factory=list)


class ExtractionResponse(BaseModel):
    schema_version: Literal["1.0"] = "1.0"
    document_type: Literal["id_ficticio_v1", "unknown"] = "unknown"
    fields: ExtractedFields
    evidence: dict[str, list[FieldEvidence]] = Field(default_factory=dict)
    raw_candidates: dict[str, list[str]] = Field(default_factory=dict)
    warnings: list[str] = Field(default_factory=list)
    requires_human_review: Literal[True] = True
    image: ProcessedImageInfo
    processing_ms: float = Field(ge=0)
