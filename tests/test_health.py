"""Testes positivos, negativos e de limite do contrato de health."""

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health_returns_service_and_engine_status() -> None:
    response = client.get("/health")

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["service"] == "copiloto-ocr"
    assert body["schema_version"] == "1.0"
    assert set(body["ocr_engine"]) == {"name", "available", "reason"}


def test_health_does_not_return_personal_or_image_data() -> None:
    body = client.get("/health").json()

    assert "raw_text" not in body
    assert "image" not in body
    assert "bbox" not in body
    assert "cpf" not in body


def test_health_reports_unavailable_engine_without_failing_service(monkeypatch) -> None:
    monkeypatch.setattr("app.main.importlib.util.find_spec", lambda _name: None)

    response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["ocr_engine"] == {
        "name": "paddleocr",
        "available": False,
        "reason": "paddle_e_paddleocr_nao_instalados",
    }


def test_unknown_route_returns_controlled_404() -> None:
    response = client.get("/not-found")

    assert response.status_code == 404
    assert "detail" in response.json()


def test_health_rejects_post_method() -> None:
    response = client.post("/health")

    assert response.status_code == 405
