"""Mede OCR local, parser e contrato em uma fixture sintética."""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

from PIL import Image

from app.extraction_contract import build_extraction_response
from app.field_parser import parse_fields
from app.ocr_engine import PaddleOCREngine


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--image", type=Path, required=True)
    args = parser.parse_args()
    start = time.perf_counter()
    with Image.open(args.image) as image:
        width, height = image.size
    inference = PaddleOCREngine().predict(args.image)
    parsed = parse_fields(inference.detections)
    response = build_extraction_response(
        parsed,
        side="front",
        width=width,
        height=height,
        processing_ms=round((time.perf_counter() - start) * 1000, 2),
        document_type="id_ficticio_v1",
    )
    print(json.dumps(response.model_dump(mode="json"), ensure_ascii=True))
    print(
        json.dumps(
            {
                "detections": len(inference.detections),
                "valid_fields": sum(
                    value is not None
                    for value in (
                        response.fields.nome,
                        response.fields.cpf,
                        response.fields.rg,
                        response.fields.data_nascimento,
                    )
                ),
                "valid_filiations": len(response.fields.filiacao),
                "warning_count": len(response.warnings),
                "schema_version": response.schema_version,
            },
            ensure_ascii=False,
        )
    )


if __name__ == "__main__":
    main()
