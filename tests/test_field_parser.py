"""Casos de associação geométrica sem inferência pesada."""

from app.field_parser import parse_fields
from app.ocr_engine import OCRDetection


def det(text: str, x: int, y: int, width: int = 100) -> OCRDetection:
    return OCRDetection(text, 0.95, [[x, y], [x + width, y], [x + width, y + 20], [x, y + 20]])


def test_shuffled_regions_match_labels_by_geometry_and_preserve_raw_text() -> None:
    detections = [
        det("900.000.001-75", 300, 70),
        det("FILIAÇÃO 2:", 100, 150),
        det("PESSOA FICTÍCIA ÁUREA 01", 300, 30, 280),
        det("RG:", 100, 110),
        det("JOÃO FICTÍCIO 01-B", 300, 150),
        det("NOME:", 100, 30),
        det("FIC-000001", 300, 110),
        det("CPF:", 100, 70),
        det("FILIAÇÃO 1: MARIA FICTÍCIA 01-A", 100, 190, 380),
    ]

    parsed = parse_fields(detections)

    assert parsed.fields["nome"].value == "PESSOA FICTÍCIA ÁUREA 01"
    assert parsed.fields["cpf"].value == "900.000.001-75"
    assert parsed.fields["rg"].value == "FIC-000001"
    assert [item.value for item in parsed.filiacao] == ["MARIA FICTÍCIA 01-A", "JOÃO FICTÍCIO 01-B"]
    assert parsed.fields["cpf"].evidence == (detections[7], detections[0])


def test_missing_and_ambiguous_fields_do_not_get_invented() -> None:
    parsed = parse_fields([det("CPF: 001.002.003-04", 10, 10), det("CPF: 005.006.007-08", 10, 50)])

    assert parsed.fields["cpf"].value is None
    assert parsed.fields["cpf"].ambiguous is True
    assert parsed.fields["cpf"].candidates == ("001.002.003-04", "005.006.007-08")
    assert parsed.fields["nome"].value is None
    assert parsed.filiacao == []


def test_missing_value_does_not_consume_next_labeled_row() -> None:
    parsed = parse_fields(
        [det("NOME:", 10, 10), det("CPF:", 10, 50), det("000.000.001-91", 200, 50)]
    )

    assert parsed.fields["nome"].value is None
    assert parsed.unresolved_labels == ("NOME:",)
    assert parsed.fields["cpf"].value == "000.000.001-91"


def test_below_label_and_corrupt_accent_in_filiation_label() -> None:
    parsed = parse_fields([det("FILIA��O 1:", 10, 10), det("MARIA ÁUREA", 10, 35)])

    assert parsed.filiacao[0].value == "MARIA ÁUREA"


def test_unlabeled_text_and_invalid_polygon_are_ignored() -> None:
    broken = OCRDetection("CPF: 123", 0.9, [[0, 0], [0, 1]])
    parsed = parse_fields([det("NOMEAR", 10, 10), det("SEM VALIDADE", 10, 50), broken])

    assert all(field.value is None for field in parsed.fields.values())


def test_two_unnumbered_filiation_labels_remain_separate() -> None:
    parsed = parse_fields([det("FILIAÇÃO: ANA 01", 10, 10), det("FILIAÇÃO: BIA 02", 10, 50)])

    assert [field.value for field in parsed.filiacao] == ["ANA 01", "BIA 02"]


def test_repeated_identical_label_is_not_ambiguous() -> None:
    parsed = parse_fields([det("RG: FIC-000001", 10, 10), det("RG: FIC-000001", 10, 50)])

    assert parsed.fields["rg"].value == "FIC-000001"
    assert parsed.fields["rg"].ambiguous is False
    assert len(parsed.fields["rg"].evidence) == 2
