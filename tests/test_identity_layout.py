"""Layouts de identidade/CIN fictícios para validar associação de campos."""

from datetime import date

from app.extraction_contract import build_extraction_response
from app.field_parser import parse_fields
from app.ocr_engine import OCRDetection


def det(text: str, x: int, y: int, width: int = 100) -> OCRDetection:
    return OCRDetection(text, 0.96, [[x, y], [x + width, y], [x + width, y + 14], [x, y + 14]])


def test_rg_carteira_layout_reads_name_cpf_rg_and_birth_date() -> None:
    detections = [
        det("REPUBLICA FEDERATIVA", 190, 15, 220),
        det("NOME / NAME", 160, 74, 80),
        det("PESSOA", 160, 85, 75),
        det("FICTÍCIA DE EXEMPLO", 160, 95, 180),
        det("SEXO / SEX", 160, 111, 60),
        det("DATA DE NASCIMENTO / DATE OF BIRTH", 160, 176, 130),
        det("12 07 1975", 160, 188, 70),
        det("NUMERO RG / Nº", 39, 212, 90),
        det("0000000002-7", 35, 224, 110),
        det("RG / UF", 123, 388, 70),
        det("30.123.456-7 / UT", 123, 399, 120),
        det("CPF", 234, 388, 50),
        det("123.456.789-39", 234, 399, 100),
        det("FILIAÇÃO", 123, 441, 60),
        det("PESSOA RESPONSÁVEL A", 123, 451, 170),
        det("PESSOA RESPONSÁVEL B", 123, 462, 170),
    ]

    parsed = parse_fields(detections)

    assert parsed.fields["nome"].value == "PESSOA FICTÍCIA DE EXEMPLO"
    assert parsed.fields["data_nascimento"].value == "12/07/1975"
    assert parsed.fields["rg"].value == "30.123.456-7 / UT"
    assert parsed.fields["cpf"].value == "12345678939"
    assert [item.value for item in parsed.filiacao] == [
        "PESSOA RESPONSÁVEL A",
        "PESSOA RESPONSÁVEL B",
    ]

    response = build_extraction_response(
        parsed, side="front", width=550, height=667, processing_ms=1, today=date(2026, 11, 30)
    )
    assert response.fields.nome == "PESSOA FICTÍCIA DE EXEMPLO"
    assert response.fields.data_nascimento == "1975-07-12"
    assert response.fields.rg == "30.123.456-7 / UT"
    assert "tipo_nao_confirmado" in response.warnings


def test_old_rg_layout_uses_registro_geral_and_registro_civil() -> None:
    detections = [
        det("REGISTRO GERAL", 110, 104, 75),
        det("2.674.645", 197, 102, 80),
        det("REGISTRO CIVIL", 112, 118, 70),
        det("PESSOA FICTÍCIA DA SILVA", 112, 132, 190),
        det("CPF", 116, 185, 30),
        det("093.044.690-03", 136, 183, 85),
    ]

    parsed = parse_fields(detections)

    assert parsed.fields["nome"].value == "PESSOA FICTÍCIA DA SILVA"
    assert parsed.fields["rg"].value == "2.674.645"
    assert parsed.fields["cpf"].value == "09304469003"
