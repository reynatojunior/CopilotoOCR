"""Gera documentos de identificação inteiramente sintéticos e rastreáveis."""

from __future__ import annotations

import argparse
import hashlib
import json
import random
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageFont

DEFAULT_SEED = 20261130
IMAGE_SIZE = (1600, 1000)
LAYOUT_VERSION = "id-ficticio-v1"
GENERATOR_VERSION = "0.1.0"


@dataclass(frozen=True)
class PersonFixture:
    name: str
    birth_date: str
    parent_one: str
    parent_two: str


PEOPLE = (
    PersonFixture(
        "PESSOA FICTÍCIA ÁUREA 01", "1990-05-15", "MARIA FICTÍCIA 01-A", "JOÃO FICTÍCIO 01-B"
    ),
    PersonFixture(
        "PESSOA FICTÍCIA BRISA 02", "1987-03-22", "RENATA FICTÍCIA 02-A", "PAULO FICTÍCIO 02-B"
    ),
    PersonFixture(
        "PESSOA FICTÍCIA CÉU 03", "1995-08-10", "FÁTIMA FICTÍCIA 03-A", "JOSÉ FICTÍCIO 03-B"
    ),
    PersonFixture(
        "PESSOA FICTÍCIA DUNA 04", "1983-12-01", "MÔNICA FICTÍCIA 04-A", "RICARDO FICTÍCIO 04-B"
    ),
    PersonFixture(
        "PESSOA FICTÍCIA ESTELA 05", "1992-01-30", "LÚCIA FICTÍCIA 05-A", "ANTÔNIO FICTÍCIO 05-B"
    ),
    PersonFixture(
        "PESSOA FICTÍCIA FLORA 06", "1989-06-17", "SÔNIA FICTÍCIA 06-A", "MÁRCIO FICTÍCIO 06-B"
    ),
    PersonFixture(
        "PESSOA FICTÍCIA GAIA 07", "1998-11-04", "CLÁUDIA FICTÍCIA 07-A", "ANDRÉ FICTÍCIO 07-B"
    ),
    PersonFixture(
        "PESSOA FICTÍCIA HERA 08", "1985-09-29", "CECÍLIA FICTÍCIA 08-A", "EDUARDO FICTÍCIO 08-B"
    ),
    PersonFixture(
        "PESSOA FICTÍCIA ÍRIS 09", "1991-04-12", "ÂNGELA FICTÍCIA 09-A", "JOÃO FICTÍCIO 09-B"
    ),
    PersonFixture(
        "PESSOA FICTÍCIA JASPE 10", "1988-07-23", "MÁRCIA FICTÍCIA 10-A", "LUÍS FICTÍCIO 10-B"
    ),
    PersonFixture(
        "PESSOA FICTÍCIA KIARA 11", "1996-02-19", "HELENA FICTÍCIA 11-A", "ÉRICO FICTÍCIO 11-B"
    ),
    PersonFixture(
        "PESSOA FICTÍCIA LUMA 12", "1981-10-08", "PATRÍCIA FICTÍCIA 12-A", "CÉSAR FICTÍCIO 12-B"
    ),
)

PALETTES = (
    ((31, 78, 121), (226, 239, 250)),
    ((36, 96, 86), (227, 242, 236)),
    ((91, 65, 125), (239, 231, 248)),
    ((126, 83, 38), (250, 239, 222)),
)


def _cpf_from_index(index: int) -> str:
    """Cria um CPF sintético com dígitos verificadores matematicamente válidos."""

    base = f"9{index:08d}"
    digits = [int(char) for char in base]
    first = sum(digit * (10 - position) for position, digit in enumerate(digits))
    first_digit = 0 if first % 11 < 2 else 11 - first % 11
    second_digits = digits + [first_digit]
    second = sum(digit * (11 - position) for position, digit in enumerate(second_digits))
    second_digit = 0 if second % 11 < 2 else 11 - second % 11
    raw = "".join(str(digit) for digit in digits + [first_digit, second_digit])
    return f"{raw[:3]}.{raw[3:6]}.{raw[6:9]}-{raw[9:]}"


def _font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    names = ("arialbd.ttf", "segoeuib.ttf") if bold else ("arial.ttf", "segoeui.ttf")
    candidates = tuple(Path("C:/Windows/Fonts") / name for name in names)
    for path in candidates:
        if path.exists():
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def _fields(person: PersonFixture, index: int) -> dict[str, Any]:
    return {
        "nome": person.name,
        "cpf": _cpf_from_index(index),
        "rg": f"FIC-{index:06d}",
        "data_nascimento": person.birth_date,
        "filiacao": [person.parent_one, person.parent_two],
        "numero_registro_cnh": None,
    }


def _reference_text(fields: dict[str, Any]) -> str:
    parents = fields["filiacao"]
    return "\n".join(
        (
            "DOCUMENTO DE IDENTIFICAÇÃO FICTÍCIO",
            "SEM VALIDADE",
            f"NOME: {fields['nome']}",
            f"CPF: {fields['cpf']}",
            f"RG: {fields['rg']}",
            f"DATA DE NASCIMENTO: {fields['data_nascimento']}",
            f"FILIAÇÃO 1: {parents[0]}",
            f"FILIAÇÃO 2: {parents[1]}",
        )
    )


def _draw_document(
    fields: dict[str, Any], palette: tuple[tuple[int, int, int], tuple[int, int, int]]
) -> Image.Image:
    primary, soft = palette
    image = Image.new("RGB", IMAGE_SIZE, (241, 244, 247))
    draw = ImageDraw.Draw(image)
    card = (70, 70, 1530, 930)
    draw.rounded_rectangle(card, radius=34, fill=(255, 255, 255), outline=primary, width=5)
    draw.rounded_rectangle((70, 70, 1530, 205), radius=34, fill=primary)
    draw.rectangle((70, 170, 1530, 205), fill=primary)

    draw.text(
        (120, 105), "DOCUMENTO DE IDENTIFICAÇÃO FICTÍCIO", fill="white", font=_font(42, bold=True)
    )
    draw.text(
        (120, 225),
        "MODELO SINTÉTICO PARA TESTES DE VISÃO COMPUTACIONAL",
        fill=primary,
        font=_font(25),
    )

    photo_box = (120, 320, 430, 680)
    draw.rounded_rectangle(photo_box, radius=18, fill=soft, outline=primary, width=4)
    draw.text((178, 470), "FOTO FICTÍCIA", fill=primary, font=_font(30, bold=True))
    draw.line((180, 535, 370, 535), fill=primary, width=4)
    draw.line((180, 565, 370, 565), fill=primary, width=4)

    labels = (
        ("NOME", fields["nome"]),
        ("CPF", fields["cpf"]),
        ("RG", fields["rg"]),
        ("DATA DE NASCIMENTO", fields["data_nascimento"]),
        ("FILIAÇÃO 1", fields["filiacao"][0]),
        ("FILIAÇÃO 2", fields["filiacao"][1]),
    )
    y = 320
    for label, value in labels:
        draw.text((510, y), f"{label}:", fill=primary, font=_font(26, bold=True))
        draw.text((900, y), value, fill=(30, 30, 30), font=_font(28))
        y += 78

    stamp_box = (1110, 735, 1450, 835)
    draw.rounded_rectangle(stamp_box, radius=12, outline=(190, 30, 30), width=6)
    draw.text((1150, 767), "SEM VALIDADE", fill=(190, 30, 30), font=_font(34, bold=True))
    draw.text(
        (120, 855),
        "DADOS INVENTADOS • NÃO REPRODUZ DOCUMENTO OFICIAL",
        fill=(120, 30, 30),
        font=_font(24),
    )
    return image


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def generate_dataset(
    output_dir: Path,
    *,
    seed: int = DEFAULT_SEED,
    adjustment_count: int = 8,
    evaluation_count: int = 4,
) -> dict[str, Any]:
    """Gera um conjunto limpo e determinístico, sem variantes entre splits."""

    total = adjustment_count + evaluation_count
    if total > len(PEOPLE):
        raise ValueError(f"há somente {len(PEOPLE)} perfis sintéticos disponíveis")
    if adjustment_count <= 0 or evaluation_count <= 0:
        raise ValueError("cada split deve conter pelo menos um documento")

    output_dir.mkdir(parents=True, exist_ok=True)
    rng = random.Random(seed)
    palette_order = list(range(len(PALETTES)))
    rng.shuffle(palette_order)
    documents: list[dict[str, Any]] = []

    split_sizes = (("ajuste", adjustment_count), ("avaliacao", evaluation_count))
    person_index = 0
    for split, count in split_sizes:
        split_dir = output_dir / split
        split_dir.mkdir(parents=True, exist_ok=True)
        for _ in range(count):
            person_index += 1
            document_id = f"doc-{person_index:03d}"
            person = PEOPLE[person_index - 1]
            fields = _fields(person, person_index)
            reference_text = _reference_text(fields)
            image_path = split_dir / f"{document_id}.png"
            json_path = split_dir / f"{document_id}.json"
            text_path = split_dir / f"{document_id}.txt"
            image = _draw_document(
                fields, PALETTES[palette_order[(person_index - 1) % len(PALETTES)]]
            )
            image.save(image_path, format="PNG", optimize=False, compress_level=9)
            json_payload = {
                "schema_version": "1.0",
                "generator_version": GENERATOR_VERSION,
                "seed": seed,
                "document_id": document_id,
                "split": split,
                "variant": "clean",
                "layout": LAYOUT_VERSION,
                "image": image_path.name,
                "fields": fields,
                "reference_text": reference_text,
            }
            json_path.write_text(
                json.dumps(json_payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
                encoding="utf-8",
                newline="\n",
            )
            text_path.write_text(reference_text + "\n", encoding="utf-8", newline="\n")
            documents.append(
                {
                    "document_id": document_id,
                    "split": split,
                    "image": str(image_path.relative_to(output_dir)).replace("\\", "/"),
                    "ground_truth": str(json_path.relative_to(output_dir)).replace("\\", "/"),
                    "reference": str(text_path.relative_to(output_dir)).replace("\\", "/"),
                    "image_sha256": _sha256(image_path),
                    "ground_truth_sha256": _sha256(json_path),
                }
            )

    manifest = {
        "schema_version": "1.0",
        "generator_version": GENERATOR_VERSION,
        "seed": seed,
        "layout": LAYOUT_VERSION,
        "image_size": {"width": IMAGE_SIZE[0], "height": IMAGE_SIZE[1]},
        "splits": {"ajuste": adjustment_count, "avaliacao": evaluation_count},
        "documents": documents,
    }
    (output_dir / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    parser.add_argument("--adjustment-count", type=int, default=8)
    parser.add_argument("--evaluation-count", type=int, default=4)
    args = parser.parse_args()
    manifest = generate_dataset(
        args.output,
        seed=args.seed,
        adjustment_count=args.adjustment_count,
        evaluation_count=args.evaluation_count,
    )
    print(
        json.dumps(
            {"output": str(args.output), "documents": len(manifest["documents"]), "seed": args.seed}
        )
    )


if __name__ == "__main__":
    main()
