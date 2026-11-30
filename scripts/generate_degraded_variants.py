"""Gera variantes sintéticas controladas para o laboratório de pré-processamento."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import cv2
import numpy as np


def _write(path: Path, image: np.ndarray, *, quality: int | None = None) -> None:
    params = [] if quality is None else [cv2.IMWRITE_JPEG_QUALITY, quality]
    ok = cv2.imwrite(str(path), image, params)
    if not ok:
        raise RuntimeError(f"falha ao gravar variante {path}")


def generate_variants(source: Path, output_dir: Path) -> dict[str, object]:
    image = cv2.imread(str(source), cv2.IMREAD_COLOR)
    if image is None:
        raise ValueError(f"imagem fonte inválida: {source}")
    output_dir.mkdir(parents=True, exist_ok=True)
    height, width = image.shape[:2]
    variants: list[dict[str, str]] = []

    rotated = cv2.rotate(image, cv2.ROTATE_90_CLOCKWISE)
    rotate_path = output_dir / "doc-001-rotacao-90.png"
    _write(rotate_path, rotated)
    variants.append({"name": "rotacao_90", "path": rotate_path.name, "condition": "rotation"})

    shadow = image.copy().astype(np.float32)
    gradient = np.ones((height, width, 1), dtype=np.float32)
    gradient[:, width // 3 : (2 * width) // 3] = 0.48
    shadow = np.clip(shadow * gradient, 0, 255).astype(np.uint8)
    shadow_path = output_dir / "doc-001-sombra.png"
    _write(shadow_path, shadow)
    variants.append({"name": "sombra", "path": shadow_path.name, "condition": "shadow"})

    blur = cv2.GaussianBlur(image, (11, 11), sigmaX=3.0)
    blur_path = output_dir / "doc-001-desfoque.png"
    _write(blur_path, blur)
    variants.append({"name": "desfoque", "path": blur_path.name, "condition": "blur"})

    source_points = np.float32([[0, 0], [width - 1, 0], [width - 1, height - 1], [0, height - 1]])
    target_points = np.float32(
        [[100, 50], [width - 120, 0], [width - 30, height - 45], [35, height - 5]]
    )
    matrix = cv2.getPerspectiveTransform(source_points, target_points)
    perspective = cv2.warpPerspective(image, matrix, (width, height))
    perspective_path = output_dir / "doc-001-perspectiva.png"
    _write(perspective_path, perspective)
    variants.append(
        {"name": "perspectiva", "path": perspective_path.name, "condition": "perspective"}
    )

    compression_path = output_dir / "doc-001-compressao.jpg"
    _write(compression_path, image, quality=35)
    variants.append(
        {"name": "compressao", "path": compression_path.name, "condition": "jpeg_quality_35"}
    )

    manifest = {"source": str(source).replace("\\", "/"), "variants": variants}
    (output_dir / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(generate_variants(args.source, args.output), ensure_ascii=False))


if __name__ == "__main__":
    main()
