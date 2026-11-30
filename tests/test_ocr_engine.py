"""Testes do contrato do adaptador OCR sem carregar o modelo pesado."""

from pathlib import Path

import pytest

from app.ocr_engine import OCREngineUnavailable, PaddleOCREngine, normalize_paddle_result


def test_normalize_paddle_result_preserves_text_scores_and_polygons() -> None:
    detections = normalize_paddle_result(
        {
            "res": {
                "rec_texts": ["NOME:", "PESSOA FICTÍCIA"],
                "rec_scores": [0.98, 0.91],
                "dt_polys": [
                    [[10, 20], [100, 20], [100, 40], [10, 40]],
                    [[10, 50], [200, 50], [200, 75], [10, 75]],
                ],
            }
        }
    )

    assert detections[0].text == "NOME:"
    assert detections[1].score == 0.91
    assert detections[1].bbox == [[10, 50], [200, 50], [200, 75], [10, 75]]


def test_normalize_rejects_inconsistent_result_lists() -> None:
    with pytest.raises(ValueError, match="inconsistentes"):
        normalize_paddle_result({"res": {"rec_texts": ["A"], "rec_scores": [], "dt_polys": []}})


def test_engine_reports_missing_local_weights(tmp_path: Path) -> None:
    engine = PaddleOCREngine(model_root=tmp_path / "models")

    with pytest.raises(OCREngineUnavailable, match="pesos locais ausentes"):
        engine.predict(Path("missing.png"))
