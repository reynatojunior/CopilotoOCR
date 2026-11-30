"""Validação local de imagens antes de qualquer processamento caro."""

from __future__ import annotations

import io
import warnings
from dataclasses import dataclass

from PIL import Image, ImageOps
from PIL.Image import DecompressionBombError, DecompressionBombWarning, UnidentifiedImageError

ALLOWED_MIME_TYPES = {"image/jpeg": "JPEG", "image/png": "PNG"}


class ImageValidationError(ValueError):
    """Erro público e controlado de validação de imagem."""

    def __init__(self, status_code: int, code: str, message: str) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.code = code
        self.public_message = message


@dataclass(frozen=True)
class ImageValidationResult:
    format: str
    mime_type: str
    width: int
    height: int
    pixels: int
    exif_orientation: int | None
    exif_transposed: bool


def _open_verified(data: bytes) -> Image.Image:
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", DecompressionBombWarning)
            with Image.open(io.BytesIO(data)) as candidate:
                candidate.verify()
        with Image.open(io.BytesIO(data)) as candidate:
            candidate.load()
            copy = candidate.copy()
            copy.format = candidate.format
            return copy
    except DecompressionBombError as exc:
        raise ImageValidationError(
            413, "pixel_limit_exceeded", "imagem excede o limite de pixels"
        ) from exc
    except DecompressionBombWarning as exc:
        raise ImageValidationError(
            413, "pixel_limit_exceeded", "imagem excede o limite de pixels"
        ) from exc
    except UnidentifiedImageError as exc:
        raise ImageValidationError(
            415, "unsupported_image_format", "formato de imagem não suportado"
        ) from exc
    except (OSError, SyntaxError) as exc:
        raise ImageValidationError(400, "corrupt_image", "arquivo de imagem corrompido") from exc


def validate_image_bytes(
    data: bytes,
    declared_content_type: str | None,
    *,
    max_image_bytes: int,
    max_image_pixels: int,
) -> ImageValidationResult:
    """Valida tamanho, MIME real, assinatura, pixels e orientação EXIF."""

    if not data:
        raise ImageValidationError(400, "empty_file", "arquivo vazio")
    if len(data) > max_image_bytes:
        raise ImageValidationError(
            413, "file_size_limit_exceeded", "arquivo excede o limite de tamanho"
        )
    if declared_content_type not in ALLOWED_MIME_TYPES:
        raise ImageValidationError(415, "unsupported_mime_type", "MIME declarado não permitido")

    image = _open_verified(data)
    actual_format = (image.format or "").upper()
    expected_format = ALLOWED_MIME_TYPES[declared_content_type]
    if actual_format != expected_format:
        raise ImageValidationError(
            415, "mime_signature_mismatch", "MIME não corresponde à assinatura real"
        )

    exif_orientation = image.getexif().get(274)
    normalized = ImageOps.exif_transpose(image)
    width, height = normalized.size
    pixels = width * height
    if pixels > max_image_pixels:
        raise ImageValidationError(413, "pixel_limit_exceeded", "imagem excede o limite de pixels")

    return ImageValidationResult(
        format=actual_format,
        mime_type=declared_content_type,
        width=width,
        height=height,
        pixels=pixels,
        exif_orientation=exif_orientation,
        exif_transposed=exif_orientation not in (None, 1),
    )
