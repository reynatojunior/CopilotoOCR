"""Transforma candidatos do parser em JSON validado para revisão humana."""

from __future__ import annotations

from datetime import date
from typing import Literal

from app.field_parser import ParsedDocument, ParsedField
from app.schemas import ExtractedFields, ExtractionResponse, FieldEvidence, ProcessedImageInfo
from app.validators import normalize_birth_date, normalize_cpf, preserve_name, preserve_rg

Side = Literal["front", "back", "unknown"]


def _evidence(field: ParsedField, side: Side) -> list[FieldEvidence]:
    return [
        FieldEvidence(
            raw_text=item.text,
            ocr_score=item.score,
            bbox=[tuple(point) for point in item.bbox],
            side=side,
        )
        for item in field.evidence
    ]


def build_extraction_response(
    parsed: ParsedDocument,
    *,
    side: Side,
    width: int,
    height: int,
    processing_ms: float,
    transformations: list[str] | None = None,
    document_type: Literal["id_ficticio_v1", "unknown"] = "unknown",
    today: date | None = None,
) -> ExtractionResponse:
    """Nunca promove candidato ambíguo/inválido a valor confirmado."""

    evidence: dict[str, list[FieldEvidence]] = {}
    raw_candidates: dict[str, list[str]] = {}
    warnings: list[str] = []
    normalized: dict[str, str | None] = {}
    validators = {
        "nome": preserve_name,
        "cpf": normalize_cpf,
        "rg": preserve_rg,
        "data_nascimento": lambda raw: normalize_birth_date(raw, today=today),
    }
    for name, validator in validators.items():
        field = parsed.fields[name]
        evidence[name] = _evidence(field, side)
        raw_candidates[name] = list(field.candidates)
        if field.ambiguous:
            warnings.append(f"{name}_ambiguo")
            normalized[name] = None
        elif field.value is None:
            warnings.append(f"{name}_ausente")
            normalized[name] = None
        else:
            normalized[name] = validator(field.value)
            if normalized[name] is None:
                warnings.append(f"{name}_invalido")
        if field.value and any(item.ocr_score < 0.75 for item in evidence[name]):
            warnings.append(f"{name}_score_baixo")

    filiacao: list[str] = []
    evidence["filiacao"] = []
    raw_candidates["filiacao"] = []
    for field in parsed.filiacao:
        evidence["filiacao"].extend(_evidence(field, side))
        raw_candidates["filiacao"].extend(field.candidates)
        if field.ambiguous:
            warnings.append("filiacao_ambigua")
        elif field.value:
            name = preserve_name(field.value)
            if name is None:
                warnings.append("filiacao_invalida")
            else:
                filiacao.append(name)
        if field.value and any(item.ocr_score < 0.75 for item in _evidence(field, side)):
            warnings.append("filiacao_score_baixo")
    if not parsed.filiacao:
        warnings.append("filiacao_ausente")
    if parsed.unresolved_labels:
        warnings.append("rotulo_sem_valor")
    if document_type == "unknown":
        warnings.append("tipo_nao_confirmado")

    return ExtractionResponse(
        document_type=document_type,
        fields=ExtractedFields(**normalized, filiacao=filiacao, numero_registro_cnh=None),
        evidence=evidence,
        raw_candidates=raw_candidates,
        warnings=list(dict.fromkeys(warnings)),
        image=ProcessedImageInfo(
            width=width,
            height=height,
            transformations=transformations or [],
        ),
        processing_ms=processing_ms,
    )
