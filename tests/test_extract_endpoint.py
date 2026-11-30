"""Fluxo HTTP do upload até o JSON, com motor simulado e erros controlados."""

import threading
import time
from dataclasses import replace
from io import BytesIO

from fastapi.testclient import TestClient
from PIL import Image

from app.main import app
from app.ocr_engine import OCRDetection, OCRInferenceResult

client = TestClient(app)


def image_bytes(*, orientation: int | None = None) -> bytes:
    image = Image.new("RGB", (40, 20), (245, 245, 245))
    output = BytesIO()
    if orientation is None:
        image.save(output, format="PNG")
    else:
        exif = image.getexif()
        exif[274] = orientation
        image.save(output, format="JPEG", exif=exif.tobytes())
    return output.getvalue()


def post_image(data: bytes, mime: str = "image/png", side: str = "front", http_client=None):
    return (http_client or client).post(
        f"/v1/documents/extract?side={side}",
        files={"image": ("fixture.png", data, mime)},
    )


def fake_result() -> OCRInferenceResult:
    texts = ["NOME: PESSOA ÁUREA", "CPF: 900.000.001-75", "DATA DE NASCIMENTO: 1990-05-15"]
    detections = [
        OCRDetection(text, 0.99, [[1, y], [20, y], [20, y + 2], [1, y + 2]])
        for y, text in enumerate(texts, start=1)
    ]
    return OCRInferenceResult("PP-OCRv5", "pt", "cpu", 0, 1, detections)


def test_success_returns_partial_json_without_persisting_upload(monkeypatch) -> None:
    shapes = []

    def predict(image):
        shapes.append(image.shape)
        return fake_result()

    monkeypatch.setattr("app.main.ocr_engine.predict_image", predict)
    response = post_image(image_bytes())

    assert response.status_code == 200
    body = response.json()
    assert shapes == [(20, 40, 3)]
    assert body["fields"]["nome"] == "PESSOA ÁUREA"
    assert body["fields"]["cpf"] == "900.000.001-75"
    assert body["fields"]["rg"] is None
    assert body["fields"]["numero_registro_cnh"] is None
    assert body["requires_human_review"] is True
    assert "rg_ausente" in body["warnings"]
    assert "tipo_nao_confirmado" in body["warnings"]
    assert body["evidence"]["nome"][0]["side"] == "front"
    assert body["image"]["transformations"] == ["clahe_l_channel"]


def test_exif_orientation_and_back_side_flow_to_response(monkeypatch) -> None:
    monkeypatch.setattr("app.main.ocr_engine.predict_image", lambda image: fake_result())
    response = post_image(image_bytes(orientation=6), "image/jpeg", "back")

    assert response.status_code == 200
    body = response.json()
    assert (body["image"]["width"], body["image"]["height"]) == (20, 40)
    assert body["image"]["transformations"] == ["exif_transpose", "clahe_l_channel"]
    assert body["evidence"]["cpf"][0]["side"] == "back"


def test_busy_engine_returns_429(monkeypatch) -> None:
    from app.main import inference_guard

    assert inference_guard.acquire(blocking=False)
    try:
        response = post_image(image_bytes())
    finally:
        inference_guard.release()

    assert response.status_code == 429
    assert response.json()["detail"]["code"] == "ocr_busy"


def test_timeout_returns_504_and_does_not_expose_exception(monkeypatch) -> None:
    from app.config import settings

    finished = threading.Event()

    def slow(_data, _side):
        time.sleep(0.05)
        finished.set()

    monkeypatch.setattr("app.main._run_extraction", slow)
    monkeypatch.setattr("app.main.settings", replace(settings, ocr_timeout_seconds=0.001))
    response = post_image(image_bytes())

    assert response.status_code == 504
    assert response.json()["detail"]["code"] == "ocr_timeout"
    assert finished.wait(1)


def test_timeout_keeps_engine_busy_until_worker_finishes(monkeypatch) -> None:
    from app.config import settings
    from app.main import inference_guard

    started = threading.Event()
    release = threading.Event()

    def predict(_image):
        started.set()
        release.wait(2)
        return fake_result()

    monkeypatch.setattr("app.main.ocr_engine.predict_image", predict)
    monkeypatch.setattr("app.main.settings", replace(settings, ocr_timeout_seconds=0.01))
    with TestClient(app) as scoped_client:
        try:
            first = post_image(image_bytes(), http_client=scoped_client)
            assert started.is_set()
            assert first.status_code == 504

            second = post_image(image_bytes(), http_client=scoped_client)
            assert second.status_code == 429
            assert second.json()["detail"]["code"] == "ocr_busy"
        finally:
            release.set()
    assert inference_guard.acquire(timeout=2)
    inference_guard.release()


def test_unexpected_engine_error_is_sanitized(monkeypatch) -> None:
    def failed(_image):
        raise RuntimeError("segredo interno")

    monkeypatch.setattr("app.main.ocr_engine.predict_image", failed)
    response = post_image(image_bytes())

    assert response.status_code == 500
    assert response.json()["detail"]["code"] == "ocr_processing_error"
    assert "segredo interno" not in response.text
