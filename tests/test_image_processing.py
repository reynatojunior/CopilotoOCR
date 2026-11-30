"""Testes de validação de imagem e do upload multipart."""

from io import BytesIO

import pytest
from fastapi.testclient import TestClient
from PIL import Image

from app.image_processing import ImageValidationError, validate_image_bytes
from app.main import app
from app.ocr_engine import OCREngineUnavailable

client = TestClient(app)


def _image_bytes(
    image_format: str = "PNG",
    size: tuple[int, int] = (32, 20),
    orientation: int | None = None,
) -> bytes:
    image = Image.new("RGB", size, (245, 245, 245))
    output = BytesIO()
    save_kwargs = {}
    if orientation is not None:
        exif = image.getexif()
        exif[274] = orientation
        save_kwargs["exif"] = exif.tobytes()
    image.save(output, format=image_format, **save_kwargs)
    return output.getvalue()


def _validate(
    data: bytes,
    mime: str | None,
    *,
    max_bytes: int = 10_000,
    max_pixels: int = 20_000_000,
):
    return validate_image_bytes(
        data,
        mime,
        max_image_bytes=max_bytes,
        max_image_pixels=max_pixels,
    )


def test_valid_png_is_accepted_and_dimensions_are_reported() -> None:
    result = _validate(_image_bytes(), "image/png")

    assert result.format == "PNG"
    assert result.mime_type == "image/png"
    assert (result.width, result.height, result.pixels) == (32, 20, 640)
    assert result.exif_transposed is False


def test_valid_jpeg_is_accepted() -> None:
    result = _validate(_image_bytes("JPEG"), "image/jpeg")

    assert result.format == "JPEG"
    assert result.mime_type == "image/jpeg"


def test_exif_orientation_is_normalized_in_memory() -> None:
    result = _validate(_image_bytes("JPEG", size=(20, 32), orientation=6), "image/jpeg")

    assert result.exif_orientation == 6
    assert result.exif_transposed is True
    assert (result.width, result.height) == (32, 20)


def test_declared_mime_must_match_real_signature() -> None:
    with pytest.raises(ImageValidationError) as raised:
        _validate(_image_bytes("JPEG"), "image/png")

    assert raised.value.status_code == 415
    assert raised.value.code == "mime_signature_mismatch"


def test_corrupt_image_is_rejected() -> None:
    with pytest.raises(ImageValidationError) as raised:
        _validate(b"\xff\xd8\xff\xe0\x00\x10JFIF", "image/jpeg")

    assert raised.value.status_code == 400
    assert raised.value.code == "corrupt_image"


def test_unsupported_mime_is_rejected_before_decode() -> None:
    with pytest.raises(ImageValidationError) as raised:
        _validate(_image_bytes("PNG"), "image/gif")

    assert raised.value.status_code == 415
    assert raised.value.code == "unsupported_mime_type"


def test_file_size_limit_is_checked_before_decode() -> None:
    with pytest.raises(ImageValidationError) as raised:
        _validate(b"x" * 11, "image/png", max_bytes=10)

    assert raised.value.status_code == 413
    assert raised.value.code == "file_size_limit_exceeded"


def test_pixel_limit_is_checked_after_decode() -> None:
    with pytest.raises(ImageValidationError) as raised:
        _validate(_image_bytes(size=(32, 20)), "image/png", max_pixels=639)

    assert raised.value.status_code == 413
    assert raised.value.code == "pixel_limit_exceeded"


def test_endpoint_validates_upload_then_reports_engine_unavailable(monkeypatch) -> None:
    def unavailable(_image):
        raise OCREngineUnavailable("detalhe interno não deve aparecer na resposta")

    monkeypatch.setattr("app.main.ocr_engine.predict_image", unavailable)
    response = client.post(
        "/v1/documents/extract?side=front",
        files={"image": ("synthetic.png", _image_bytes(), "image/png")},
    )

    assert response.status_code == 503
    detail = response.json()["detail"]
    assert detail["code"] == "ocr_engine_unavailable"
    assert "detalhe interno" not in str(detail)


def test_endpoint_rejects_mime_mismatch() -> None:
    response = client.post(
        "/v1/documents/extract",
        files={"image": ("synthetic.png", _image_bytes("JPEG"), "image/png")},
    )

    assert response.status_code == 415
    assert response.json()["detail"]["code"] == "mime_signature_mismatch"


def test_endpoint_requires_image_and_known_side() -> None:
    missing_image = client.post("/v1/documents/extract")
    invalid_side = client.post(
        "/v1/documents/extract?side=left",
        files={"image": ("synthetic.png", _image_bytes(), "image/png")},
    )

    assert missing_image.status_code == 422
    assert invalid_side.status_code == 422
