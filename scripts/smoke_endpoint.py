"""Chama o endpoint HTTP local com uma fixture sintética e OCR real."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from fastapi.testclient import TestClient

from app.main import app


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--image", type=Path, required=True)
    args = parser.parse_args()
    with TestClient(app) as client:
        response = client.post(
            "/v1/documents/extract?side=front",
            files={"image": (args.image.name, args.image.read_bytes(), "image/png")},
        )
    body = response.json()
    print(
        json.dumps(
            {
                "status_code": response.status_code,
                "fields": body.get("fields"),
                "warnings": body.get("warnings"),
                "requires_human_review": body.get("requires_human_review"),
                "image": body.get("image"),
                "processing_ms": body.get("processing_ms"),
                "detail": body.get("detail"),
            },
            ensure_ascii=True,
        )
    )
    if response.status_code != 200:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
