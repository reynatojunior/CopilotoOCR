"""Layout de CNH fictícia em regiões OCR, sem imagem ou dados reais."""

from datetime import date

from app.extraction_contract import build_extraction_response
from app.field_parser import parse_fields
from app.ocr_engine import OCRDetection


def det(text: str, x: int, y: int, width: int = 100) -> OCRDetection:
    return OCRDetection(text, 0.96, [[x, y], [x + width, y], [x + width, y + 20], [x, y + 20]])


def test_cnh_labels_use_below_values_and_keep_registration_separate() -> None:
    detections = [
        det("NOME E SOBRENOME", 321, 291, 280),
        det("PESSOA", 269, 322, 170),
        det("FICTÍCIA", 442, 322, 150),
        det("EXEMPLO", 595, 322, 160),
        det("NASCIMENTO", 959, 382, 150),
        det("02/03/1990", 680, 408, 160),
        det("EMISSÃO", 797, 463),
        det("11/01/2023", 713, 490, 160),
        det("DOC IDENTIDADE", 777, 548, 140),
        det("001234567ORGRJ", 682, 580, 250),
        det("CPF", 714, 634, 50),
        det("5 Nº REGISTRO", 1050, 635, 140),
        det("900.000.001-75", 697, 662, 224),
        det("00000000000", 1012, 664, 200),
        det("FILIAÇÃO", 681, 802),
        det("PESSOA RESPONSÁVEL A", 677, 839, 400),
        det("PESSOA RESPONSÁVEL B", 678, 943, 400),
    ]

    parsed = parse_fields(detections)

    assert parsed.fields["nome"].value == "PESSOA FICTÍCIA EXEMPLO"
    assert parsed.fields["cpf"].value == "900.000.001-75"
    assert parsed.fields["data_nascimento"].value == "02/03/1990"
    assert parsed.fields["rg"].value is None
    assert parsed.fields["rg"].candidates == ("001234567ORGRJ",)
    assert [parent.value for parent in parsed.filiacao] == [
        "PESSOA RESPONSÁVEL A",
        "PESSOA RESPONSÁVEL B",
    ]
    assert all("REGISTRO" not in value for value in parsed.fields["cpf"].candidates)

    response = build_extraction_response(
        parsed, side="front", width=1533, height=1098, processing_ms=1, today=date(2026, 11, 30)
    )
    assert response.fields.nome == "PESSOA FICTÍCIA EXEMPLO"
    assert response.fields.cpf == "900.000.001-75"
    assert response.fields.data_nascimento == "1990-03-02"
    assert response.fields.rg is None
    assert len(response.fields.filiacao) == 2
    assert "rg_ausente" in response.warnings
    assert response.requires_human_review is True
