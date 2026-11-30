"""Pré-processamento OpenCV explícito, rastreável e sem binarização automática."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from io import BytesIO

import cv2
import numpy as np
from PIL import Image, ImageOps


@dataclass(frozen=True)
class PreprocessMetadata:
    original_width: int
    original_height: int
    output_width: int
    output_height: int
    orientation_applied: bool
    resized: bool
    clahe_applied: bool
    perspective_applied: bool
    transformations: list[str]


@dataclass(frozen=True)
class PreprocessOutput:
    image_bgr: np.ndarray
    metadata: PreprocessMetadata


def decode_image_bytes(data: bytes) -> tuple[np.ndarray, bool]:
    """Decodifica bytes e aplica EXIF antes de converter para BGR."""

    try:
        with Image.open(BytesIO(data)) as source:
            orientation = source.getexif().get(274)
            normalized = ImageOps.exif_transpose(source).convert("RGB")
            rgb = np.asarray(normalized)
    except Exception as exc:
        raise ValueError("não foi possível decodificar a imagem para OpenCV") from exc
    return cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR), orientation not in (None, 1)


def _apply_perspective(
    image_bgr: np.ndarray,
    points: Sequence[Sequence[float]],
    output_size: tuple[int, int] | None,
) -> np.ndarray:
    if len(points) != 4:
        raise ValueError("perspectiva exige quatro pontos no sentido horário")
    height, width = image_bgr.shape[:2]
    target_width, target_height = output_size or (width, height)
    source = np.float32(points)
    target = np.float32(
        [
            [0, 0],
            [target_width - 1, 0],
            [target_width - 1, target_height - 1],
            [0, target_height - 1],
        ]
    )
    matrix = cv2.getPerspectiveTransform(source, target)
    return cv2.warpPerspective(image_bgr, matrix, (target_width, target_height))


def preprocess_image(
    image_bgr: np.ndarray,
    *,
    target_long_side: int | None = 1600,
    apply_clahe: bool = True,
    perspective_points: Sequence[Sequence[float]] | None = None,
    perspective_output_size: tuple[int, int] | None = None,
) -> PreprocessOutput:
    """Aplica transformações clássicas e registra cada transformação."""

    if image_bgr.ndim != 3 or image_bgr.shape[2] != 3:
        raise ValueError("imagem OpenCV deve ser BGR colorida")
    original_height, original_width = image_bgr.shape[:2]
    output = image_bgr.copy()
    transformations: list[str] = []
    perspective_applied = perspective_points is not None
    if perspective_points is not None:
        output = _apply_perspective(output, perspective_points, perspective_output_size)
        transformations.append("perspective_warp")

    resized = False
    if target_long_side is not None and target_long_side <= 0:
        raise ValueError("target_long_side deve ser positivo ou None")
    if target_long_side is not None:
        current_long_side = max(output.shape[:2])
        if current_long_side > target_long_side:
            scale = target_long_side / current_long_side
            new_size = (
                max(1, round(output.shape[1] * scale)),
                max(1, round(output.shape[0] * scale)),
            )
            output = cv2.resize(output, new_size, interpolation=cv2.INTER_AREA)
            resized = True
            transformations.append("resize_area")

    if apply_clahe:
        lab = cv2.cvtColor(output, cv2.COLOR_BGR2LAB)
        lightness, channel_a, channel_b = cv2.split(lab)
        clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
        enhanced = clahe.apply(lightness)
        output = cv2.cvtColor(cv2.merge((enhanced, channel_a, channel_b)), cv2.COLOR_LAB2BGR)
        transformations.append("clahe_l_channel")

    return PreprocessOutput(
        image_bgr=output,
        metadata=PreprocessMetadata(
            original_width=original_width,
            original_height=original_height,
            output_width=output.shape[1],
            output_height=output.shape[0],
            orientation_applied=False,
            resized=resized,
            clahe_applied=apply_clahe,
            perspective_applied=perspective_applied,
            transformations=transformations,
        ),
    )


def preprocess_image_bytes(
    data: bytes,
    *,
    target_long_side: int | None = 1600,
    apply_clahe: bool = True,
    perspective_points: Sequence[Sequence[float]] | None = None,
    perspective_output_size: tuple[int, int] | None = None,
) -> tuple[bytes, PreprocessMetadata]:
    image_bgr, orientation_applied = decode_image_bytes(data)
    processed = preprocess_image(
        image_bgr,
        target_long_side=target_long_side,
        apply_clahe=apply_clahe,
        perspective_points=perspective_points,
        perspective_output_size=perspective_output_size,
    )
    ok, encoded = cv2.imencode(".png", processed.image_bgr)
    if not ok:
        raise ValueError("OpenCV não conseguiu codificar a imagem pré-processada")
    metadata = PreprocessMetadata(
        **{**processed.metadata.__dict__, "orientation_applied": orientation_applied}
    )
    return encoded.tobytes(), metadata
