"""Compara OCR original e pré-processado com o mesmo motor e a mesma imagem."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from app.image_preprocessing import preprocess_image_bytes
from app.ocr_engine import PaddleOCREngine


def _summary(result) -> dict[str, object]:
    return {
        "detection_count": len(result.detections),
        "mean_score": round(
            sum(item.score for item in result.detections) / len(result.detections), 6
        )
        if result.detections
        else 0.0,
        "texts": [item.text for item in result.detections],
        "inference_ms": result.inference_ms,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--image", type=Path, required=True)
    args = parser.parse_args()
    raw = args.image.read_bytes()
    processed_bytes, metadata = preprocess_image_bytes(raw)
    temp_dir = Path("results") / "preprocess-smoke"
    temp_dir.mkdir(parents=True, exist_ok=True)
    processed_path = temp_dir / f"{args.image.stem}-preprocessed.png"
    processed_path.write_bytes(processed_bytes)

    engine = PaddleOCREngine()
    original = engine.predict(args.image)
    processed = engine.predict(processed_path)
    output = {
        "image": str(args.image).replace("\\", "/"),
        "transformations": metadata.transformations,
        "metadata": metadata.__dict__,
        "original": _summary(original),
        "preprocessed": _summary(processed),
    }
    print(json.dumps(output, ensure_ascii=False))


if __name__ == "__main__":
    main()
