"""Executa uma inferência real PaddleOCR e imprime somente evidência sanitizada."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from app.ocr_engine import PaddleOCREngine


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--image", type=Path, required=True)
    args = parser.parse_args()
    result = PaddleOCREngine().predict(args.image)
    payload = result.to_dict()
    print(
        json.dumps({**payload, "detection_count": len(payload["detections"])}, ensure_ascii=False)
    )


if __name__ == "__main__":
    main()
