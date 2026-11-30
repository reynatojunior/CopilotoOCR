"""Executa OCR local e parser determinístico em uma fixture sintética."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from app.field_parser import ParsedField, parse_fields
from app.ocr_engine import PaddleOCREngine


def _field(field: ParsedField) -> dict[str, object]:
    return {
        "value": field.value,
        "candidates": field.candidates,
        "ambiguous": field.ambiguous,
        "evidence_count": len(field.evidence),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--image", type=Path, required=True)
    args = parser.parse_args()
    result = PaddleOCREngine().predict(args.image)
    parsed = parse_fields(result.detections)
    print(
        json.dumps(
            {
                "detections": len(result.detections),
                "inference_ms": result.inference_ms,
                "fields": {name: _field(field) for name, field in parsed.fields.items()},
                "filiacao": [_field(field) for field in parsed.filiacao],
                "unresolved_labels": parsed.unresolved_labels,
            },
            ensure_ascii=False,
        )
    )


if __name__ == "__main__":
    main()
