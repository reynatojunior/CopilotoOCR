"""Adaptador local e lazy para PaddleOCR com modelo latino/português."""

from __future__ import annotations

import os
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np

MODEL_VERSION = "PP-OCRv5"
LANGUAGE = "pt"
DEVICE = "cpu"
DETECTION_MODEL = "PP-OCRv5_server_det"
RECOGNITION_MODEL = "latin_PP-OCRv5_mobile_rec"


class OCREngineUnavailable(RuntimeError):
    """Indica que o motor ou os pesos locais não estão prontos."""


@dataclass(frozen=True)
class OCRDetection:
    text: str
    score: float
    bbox: list[list[int]]


@dataclass(frozen=True)
class OCRInferenceResult:
    model: str
    language: str
    device: str
    load_ms: float
    inference_ms: float
    detections: list[OCRDetection]

    def to_dict(self) -> dict[str, Any]:
        return {
            "model": self.model,
            "language": self.language,
            "device": self.device,
            "load_ms": self.load_ms,
            "inference_ms": self.inference_ms,
            "detections": [
                {"text": item.text, "score": item.score, "bbox": item.bbox}
                for item in self.detections
            ],
        }


def default_model_root() -> Path:
    return Path(__file__).resolve().parents[1] / ".paddlex" / "official_models"


def _prepare_paddle_environment() -> None:
    project_root = Path(__file__).resolve().parents[1]
    project_root.mkdir(parents=True, exist_ok=True)
    # PaddlePaddle 3.2.x resolves its legacy dataset cache from USERPROFILE on Windows.
    # Keep that process-local cache inside the project; it is ignored by Git.
    os.environ["USERPROFILE"] = str(project_root)
    os.environ["PADDLE_PDX_MODEL_SOURCE"] = "BOS"
    os.environ["PADDLE_PDX_DISABLE_MODEL_SOURCE_CHECK"] = "True"


def _import_paddle_ocr() -> tuple[Any, Any]:
    try:
        import paddle
        from paddleocr import PaddleOCR
    except Exception as exc:  # pragma: no cover - depends on optional runtime
        raise OCREngineUnavailable(f"falha ao importar PaddleOCR: {exc}") from exc
    return paddle, PaddleOCR


def normalize_paddle_result(raw: dict[str, Any]) -> list[OCRDetection]:
    """Converte o resultado real aninhado do PaddleOCR para um contrato estável."""

    payload = raw.get("res", raw)
    if not isinstance(payload, dict):
        raise ValueError("resultado PaddleOCR sem payload res")
    texts = payload.get("rec_texts") or []
    scores = payload.get("rec_scores") or []
    polygons = payload.get("dt_polys") or payload.get("rec_polys") or []
    if not (len(texts) == len(scores) == len(polygons)):
        raise ValueError("resultado PaddleOCR com listas de texto, score e caixa inconsistentes")

    detections: list[OCRDetection] = []
    for text, score, polygon in zip(texts, scores, polygons, strict=True):
        bbox = [[int(point[0]), int(point[1])] for point in polygon]
        detections.append(OCRDetection(text=str(text), score=float(score), bbox=bbox))
    return detections


class PaddleOCREngine:
    """Pipeline PaddleOCR carregado uma vez e executado em CPU."""

    def __init__(self, model_root: Path | None = None) -> None:
        self.model_root = model_root or default_model_root()
        self._pipeline: Any | None = None
        self._load_ms = 0.0

    def _ensure_model_cache(self) -> tuple[Path, Path]:
        detection_dir = self.model_root / DETECTION_MODEL
        recognition_dir = self.model_root / RECOGNITION_MODEL
        if not detection_dir.is_dir() or not recognition_dir.is_dir():
            raise OCREngineUnavailable(
                "pesos locais ausentes; execute o smoke de instalação para baixá-los previamente"
            )
        return detection_dir, recognition_dir

    def _get_pipeline(self) -> Any:
        if self._pipeline is not None:
            return self._pipeline
        detection_dir, recognition_dir = self._ensure_model_cache()
        _prepare_paddle_environment()
        paddle, paddle_ocr = _import_paddle_ocr()
        if not paddle.__version__.startswith("3.2."):
            raise OCREngineUnavailable(
                f"runtime PaddlePaddle não validado: {paddle.__version__}; esperado 3.2.x"
            )
        start = time.perf_counter()
        self._pipeline = paddle_ocr(
            device=DEVICE,
            text_detection_model_name=DETECTION_MODEL,
            text_detection_model_dir=str(detection_dir),
            text_recognition_model_name=RECOGNITION_MODEL,
            text_recognition_model_dir=str(recognition_dir),
            use_doc_orientation_classify=False,
            use_doc_unwarping=False,
            use_textline_orientation=False,
        )
        self._load_ms = round((time.perf_counter() - start) * 1000, 2)
        return self._pipeline

    def _predict(self, image: str | np.ndarray) -> OCRInferenceResult:
        pipeline = self._get_pipeline()
        start = time.perf_counter()
        results = list(pipeline.predict(image))
        inference_ms = round((time.perf_counter() - start) * 1000, 2)
        if not results:
            detections: list[OCRDetection] = []
        else:
            result_json = getattr(results[0], "json", None)
            if not isinstance(result_json, dict):
                raise OCREngineUnavailable("resultado PaddleOCR sem JSON estruturado")
            detections = normalize_paddle_result(result_json)
        return OCRInferenceResult(
            model=MODEL_VERSION,
            language=LANGUAGE,
            device=DEVICE,
            load_ms=self._load_ms,
            inference_ms=inference_ms,
            detections=detections,
        )

    def predict(self, image_path: Path) -> OCRInferenceResult:
        return self._predict(str(image_path))

    def predict_image(self, image_bgr: np.ndarray) -> OCRInferenceResult:
        """Executa OCR diretamente na matriz em memória, sem arquivo temporário."""

        return self._predict(image_bgr)
