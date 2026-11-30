"""Avalia OCR original/CLAHE em fixtures sintéticas com checkpoint retomável."""

from __future__ import annotations

import argparse
import hashlib
import json
import time
from pathlib import Path

from app.extraction_contract import build_extraction_response
from app.field_parser import ParsedDocument, parse_fields
from app.image_preprocessing import decode_image_bytes, preprocess_image
from app.metrics import error_counts, normalize_for_error, summarize_runs
from app.ocr_engine import DEVICE, MODEL_VERSION, PaddleOCREngine
from app.schemas import ExtractionResponse

PROTOCOL = "etapa-10-v1"
FIELDS = ("nome", "cpf", "rg", "data_nascimento", "filiacao_1", "filiacao_2")


def load_cases(root: Path) -> list[dict]:
    manifest = json.loads((root / "manifest.json").read_text(encoding="utf-8"))
    cases = []
    for entry in manifest["documents"]:
        image = root / entry["image"]
        truth = root / entry["ground_truth"]
        if hashlib.sha256(image.read_bytes()).hexdigest() != entry["image_sha256"]:
            raise ValueError(f"hash da imagem divergente: {image}")
        if hashlib.sha256(truth.read_bytes()).hexdigest() != entry["ground_truth_sha256"]:
            raise ValueError(f"hash do ground truth divergente: {truth}")
        cases.append(
            {
                "document_id": entry["document_id"],
                "split": entry["split"],
                "condition": "clean",
                "image": image,
                "truth": truth,
            }
        )
    variants = json.loads((root / "variantes" / "manifest.json").read_text(encoding="utf-8"))
    source_id = Path(variants["source"]).stem
    source_case = next(case for case in cases if case["document_id"] == source_id)
    if source_case["split"] != "ajuste":
        raise ValueError("variantes não podem derivar do conjunto de avaliação")
    for entry in variants["variants"]:
        cases.append(
            {
                "document_id": source_id,
                "split": "ajuste",
                "condition": entry["condition"],
                "image": root / "variantes" / entry["path"],
                "truth": source_case["truth"],
            }
        )
    negative_image = root / "negativo" / "doc-negativo.png"
    negative_truth = root / "negativo" / "doc-negativo.json"
    if negative_image.is_file() and negative_truth.is_file():
        cases.append(
            {
                "document_id": "doc-negativo",
                "split": "controle",
                "condition": "negative",
                "image": negative_image,
                "truth": negative_truth,
            }
        )
    return cases


def _raw_fields(parsed: ParsedDocument) -> dict[str, str]:
    fields = {
        name: field.candidates[0] if len(field.candidates) == 1 else ""
        for name, field in parsed.fields.items()
    }
    for index in (1, 2):
        field = parsed.filiacao[index - 1] if len(parsed.filiacao) >= index else None
        fields[f"filiacao_{index}"] = (
            field.candidates[0] if field and len(field.candidates) == 1 else ""
        )
    return fields


def _score_fields(
    truth: dict, parsed: ParsedDocument, response: ExtractionResponse
) -> tuple[dict, dict, int]:
    expected = {name: truth["fields"][name] for name in FIELDS[:4]}
    for index in (1, 2):
        expected[f"filiacao_{index}"] = (
            truth["fields"]["filiacao"][index - 1]
            if len(truth["fields"]["filiacao"]) >= index
            else None
        )
    actual = response.fields.model_dump()
    actual["filiacao_1"] = response.fields.filiacao[0] if response.fields.filiacao else None
    actual["filiacao_2"] = (
        response.fields.filiacao[1] if len(response.fields.filiacao) > 1 else None
    )
    raw = _raw_fields(parsed)
    fields: dict[str, dict] = {}
    totals = {key: 0 for key in ("char_edits", "char_total", "word_edits", "word_total")}
    for name in FIELDS:
        reference = expected[name]
        if reference is None:
            continue
        counts = error_counts(reference, raw[name])
        for key in totals:
            totals[key] += counts[key]
        fields[name] = {
            "exact": normalize_for_error(actual[name] or "") == normalize_for_error(reference),
            "missing": actual[name] is None,
            "raw_cer": round(counts["char_edits"] / counts["char_total"], 4),
            "raw_wer": round(counts["word_edits"] / counts["word_total"], 4),
        }
    invented = sum(expected[name] is None and actual[name] is not None for name in FIELDS)
    invented += int(
        truth["fields"]["numero_registro_cnh"] is None
        and response.fields.numero_registro_cnh is not None
    )
    return fields, totals, invented


def evaluate_case(case: dict, mode: str, engine: PaddleOCREngine) -> dict:
    start = time.perf_counter()
    raw = case["image"].read_bytes()
    image, orientation_applied = decode_image_bytes(raw)
    if mode == "clahe":
        processed = preprocess_image(image)
        image = processed.image_bgr
        transformations = processed.metadata.transformations.copy()
    else:
        transformations = []
    if orientation_applied:
        transformations.insert(0, "exif_transpose")
    cold = engine._pipeline is None
    inference = engine.predict_image(image)
    parsed = parse_fields(inference.detections)
    response = build_extraction_response(
        parsed,
        side="front",
        width=image.shape[1],
        height=image.shape[0],
        processing_ms=round((time.perf_counter() - start) * 1000, 2),
        transformations=transformations,
    )
    truth = json.loads(case["truth"].read_text(encoding="utf-8"))
    fields, counts, invented = _score_fields(truth, parsed, response)
    valid_json = ExtractionResponse.model_validate(response.model_dump()) is not None
    return {
        "fields": fields,
        "errors": counts,
        "all_fields_correct": all(item["exact"] for item in fields.values()) and invented == 0,
        "valid_json": valid_json,
        "requires_review": response.requires_human_review,
        "invented_null_fields": invented,
        "warnings": response.warnings,
        "load_ms": inference.load_ms if cold else 0,
        "inference_ms": inference.inference_ms,
        "total_ms": response.processing_ms,
        "detection_count": len(inference.detections),
        "transformations": transformations,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fixtures", type=Path, default=Path("tests/fixtures/synthetic"))
    parser.add_argument("--checkpoint", type=Path, default=Path("results/etapa-10/runs.jsonl"))
    parser.add_argument("--summary", type=Path, default=Path("docs/resultados/ETAPA-10.json"))
    args = parser.parse_args()
    cases = load_cases(args.fixtures)
    args.checkpoint.parent.mkdir(parents=True, exist_ok=True)
    existing = (
        [
            json.loads(line)
            for line in args.checkpoint.read_text(encoding="utf-8").splitlines()
            if line.strip()
        ]
        if args.checkpoint.exists()
        else []
    )
    completed = {(row["document_id"], row["condition"], row["mode"]): row for row in existing}
    engine = PaddleOCREngine()
    rows = list(existing)
    for case in cases:
        image_sha = hashlib.sha256(case["image"].read_bytes()).hexdigest()
        for mode in ("original", "clahe"):
            key = (case["document_id"], case["condition"], mode)
            if key in completed:
                previous = completed[key]
                if (
                    previous["protocol"] != PROTOCOL
                    or previous["image_sha256"] != image_sha
                    or previous["model"] != MODEL_VERSION
                ):
                    raise ValueError(f"checkpoint incompatível: {key}")
                continue
            row = {
                "protocol": PROTOCOL,
                "model": MODEL_VERSION,
                "device": DEVICE,
                "document_id": case["document_id"],
                "split": case["split"],
                "condition": case["condition"],
                "mode": mode,
                "image_sha256": image_sha,
            }
            try:
                row.update(evaluate_case(case, mode, engine))
            except Exception as exc:
                row["error"] = type(exc).__name__
            with args.checkpoint.open("a", encoding="utf-8") as checkpoint:
                checkpoint.write(json.dumps(row, ensure_ascii=True) + "\n")
            rows.append(row)
            print(
                f"{len(rows)}/{len(cases) * 2} {case['document_id']} {case['condition']} "
                f"{mode} {'ERRO ' + row['error'] if 'error' in row else row['total_ms']}",
                flush=True,
            )
    summary = summarize_runs(rows)
    summary.update(
        {
            "protocol": PROTOCOL,
            "model": MODEL_VERSION,
            "device": DEVICE,
            "documents": len({case["document_id"] for case in cases}),
            "image_cases": len(cases),
            "normalization": (
                "NFC, uppercase, whitespace collapse; accents, punctuation, digits preserved"
            ),
            "comparison": "same engine, original then CLAHE for each image; order not randomized",
        }
    )
    args.summary.parent.mkdir(parents=True, exist_ok=True)
    args.summary.write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(f"Resumo: {args.summary} ({summary['successful_runs']}/{summary['total_runs']})")
    if summary["successful_runs"] != summary["total_runs"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
