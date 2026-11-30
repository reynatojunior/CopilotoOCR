"""Validação determinística e contrato Pydantic."""

from datetime import date

import pytest
from pydantic import ValidationError

from app.extraction_contract import build_extraction_response
from app.field_parser import parse_fields
from app.ocr_engine import OCRDetection
from app.schemas import ExtractedFields, ExtractionResponse, FieldEvidence
from app.validators import normalize_birth_date, normalize_cpf


def det(text: str, y: int, score: float = 0.98) -> OCRDetection:
    return OCRDetection(text, score, [[10, y], [250, y], [250, y + 20], [10, y + 20]])


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("900.000.001-75", "900.000.001-75"),
        ("90000000175", "900.000.001-75"),
        ("900.000.001-76", None),
        ("111.111.111-11", None),
        ("9000000017X", None),
        ("900.000.001-7", None),
    ],
)
def test_cpf_check_digits_and_format(raw: str, expected: str | None) -> None:
    assert normalize_cpf(raw) == expected


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("1990-05-15", "1990-05-15"),
        ("15/05/1990", "1990-05-15"),
        ("2026-11-30", "2026-11-30"),
        ("2026-12-01", None),
        ("2026-02-29", None),
        ("31/04/1990", None),
        ("15-05-1990", None),
    ],
)
def test_birth_date_normalization(raw: str, expected: str | None) -> None:
    assert normalize_birth_date(raw, today=date(2026, 11, 30)) == expected


def test_response_preserves_evidence_and_requires_review() -> None:
    parsed = parse_fields(
        [
            det("NOME: PESSOA ÁUREA", 10),
            det("CPF: 90000000175", 50),
            det("RG: FIC-000001", 90),
            det("DATA DE NASCIMENTO: 15/05/1990", 130),
            det("FILIAÇÃO 1: MARIA ÁUREA", 170),
        ]
    )
    response = build_extraction_response(
        parsed,
        side="front",
        width=1600,
        height=1000,
        processing_ms=123.4,
        transformations=["clahe_l_channel"],
        document_type="id_ficticio_v1",
        today=date(2026, 11, 30),
    )

    assert response.fields.cpf == "900.000.001-75"
    assert response.fields.data_nascimento == "1990-05-15"
    assert response.fields.filiacao == ["MARIA ÁUREA"]
    assert response.fields.numero_registro_cnh is None
    assert response.requires_human_review is True
    assert response.evidence["nome"][0].raw_text == "NOME: PESSOA ÁUREA"
    assert response.evidence["nome"][0].bbox[0] == (10, 10)
    assert response.evidence["nome"][0].side == "front"
    assert response.image.transformations == ["clahe_l_channel"]
    assert response.model_dump(mode="json")["schema_version"] == "1.0"


def test_invalid_and_ambiguous_candidates_remain_raw_only() -> None:
    parsed = parse_fields(
        [
            det("CPF: 900.000.001-76", 10),
            det("CPF: 900.000.002-56", 50),
            det("NOME: PESSOA FICT�CIA", 90, score=0.6),
            det("DATA DE NASCIMENTO: 2026-02-29", 130),
        ]
    )
    response = build_extraction_response(
        parsed, side="back", width=300, height=200, processing_ms=0, today=date(2026, 11, 30)
    )

    assert response.fields.cpf is None
    assert response.fields.nome is None
    assert response.fields.data_nascimento is None
    assert response.fields.rg is None
    assert response.raw_candidates["cpf"] == ["900.000.001-76", "900.000.002-56"]
    assert response.evidence["cpf"][0].side == "back"
    assert {"cpf_ambiguo", "nome_invalido", "nome_score_baixo", "tipo_nao_confirmado"} <= set(
        response.warnings
    )


def test_empty_parser_never_invents_fields() -> None:
    response = build_extraction_response(
        parse_fields([]), side="unknown", width=1, height=1, processing_ms=0
    )

    assert response.fields.nome is None
    assert response.fields.cpf is None
    assert response.fields.filiacao == []
    assert response.raw_candidates["cpf"] == []
    assert response.requires_human_review is True


def test_schema_rejects_unreviewed_or_invalid_evidence() -> None:
    response = build_extraction_response(
        parse_fields([]), side="unknown", width=1, height=1, processing_ms=0
    )
    payload = response.model_dump()
    payload["requires_human_review"] = False
    with pytest.raises(ValidationError):
        ExtractionResponse.model_validate(payload)
    with pytest.raises(ValidationError):
        FieldEvidence(raw_text="x", ocr_score=1.1, bbox=[[0, 0]] * 4, side="front")
    with pytest.raises(ValidationError):
        FieldEvidence(raw_text="x", ocr_score=0.9, bbox=[[0, 0]] * 3, side="front")


def test_schema_rejects_invalid_direct_field_instantiation() -> None:
    with pytest.raises(ValidationError):
        ExtractedFields(cpf="900.000.001-76")
    with pytest.raises(ValidationError):
        ExtractedFields(data_nascimento="2026-02-29")
    with pytest.raises(ValidationError):
        ExtractedFields(nome="PESSOA �UREA")
