"""Testes do pipeline OpenCV e das transformações registradas."""

from io import BytesIO

import cv2
import pytest
from PIL import Image

from app.image_preprocessing import decode_image_bytes, preprocess_image, preprocess_image_bytes


def _png_bytes(size: tuple[int, int] = (80, 40), orientation: int | None = None) -> bytes:
    image = Image.new("RGB", size, (120, 130, 140))
    output = BytesIO()
    if orientation is None:
        image.save(output, format="PNG")
    else:
        exif = image.getexif()
        exif[274] = orientation
        image.save(output, format="JPEG", exif=exif.tobytes())
    return output.getvalue()


def test_decode_applies_exif_orientation_before_opencv() -> None:
    image, orientation_applied = decode_image_bytes(_png_bytes((20, 40), orientation=6))

    assert orientation_applied is True
    assert image.shape[:2] == (20, 40)


def test_clahe_preserves_dimensions_without_binarization() -> None:
    image, _ = decode_image_bytes(_png_bytes())
    output = preprocess_image(image, target_long_side=None, apply_clahe=True)

    assert output.image_bgr.shape == image.shape
    assert output.image_bgr.dtype == image.dtype
    assert output.metadata.clahe_applied is True
    assert "clahe_l_channel" in output.metadata.transformations


def test_resize_and_perspective_are_recorded() -> None:
    image, _ = decode_image_bytes(_png_bytes((200, 100)))
    output = preprocess_image(
        image,
        target_long_side=100,
        apply_clahe=False,
        perspective_points=[[0, 0], [199, 0], [199, 99], [0, 99]],
        perspective_output_size=(100, 50),
    )

    assert output.image_bgr.shape[:2] == (50, 100)
    assert output.metadata.resized is False
    assert output.metadata.perspective_applied is True
    assert output.metadata.transformations == ["perspective_warp"]


def test_encoded_preprocessing_output_is_valid_png() -> None:
    encoded, metadata = preprocess_image_bytes(_png_bytes(), target_long_side=40, apply_clahe=False)
    decoded = cv2.imdecode(__import__("numpy").frombuffer(encoded, dtype="uint8"), cv2.IMREAD_COLOR)

    assert decoded is not None
    assert metadata.output_width == 40
    assert metadata.output_height == 20


def test_rejects_nonpositive_resize_limit() -> None:
    image, _ = decode_image_bytes(_png_bytes())

    with pytest.raises(ValueError, match="target_long_side"):
        preprocess_image(image, target_long_side=0)


def test_rejects_perspective_without_four_points() -> None:
    image, _ = decode_image_bytes(_png_bytes())

    with pytest.raises(ValueError, match="quatro pontos"):
        preprocess_image(image, perspective_points=[[0, 0], [79, 0], [79, 39]])
