"""Gera controle sintético sem rótulos ou valores de documento."""

from __future__ import annotations

import json
from pathlib import Path

from PIL import Image, ImageDraw


def main() -> None:
    output = Path("tests/fixtures/synthetic/negativo")
    output.mkdir(parents=True, exist_ok=True)
    image = Image.new("RGB", (800, 500), "white")
    drawing = ImageDraw.Draw(image)
    drawing.text((80, 160), "SEM VALIDADE", fill="black")
    drawing.text((80, 220), "CONTROLE SINTETICO SEM CAMPOS", fill="black")
    image.save(output / "doc-negativo.png")
    truth = {
        "document_id": "doc-negativo",
        "split": "controle",
        "variant": "negative",
        "fields": {
            "nome": None,
            "cpf": None,
            "rg": None,
            "data_nascimento": None,
            "filiacao": [],
            "numero_registro_cnh": None,
        },
    }
    (output / "doc-negativo.json").write_text(
        json.dumps(truth, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )


if __name__ == "__main__":
    main()
