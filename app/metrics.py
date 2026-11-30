"""Métricas determinísticas para avaliação sintética de campos OCR."""

from __future__ import annotations

import math
import statistics
import unicodedata


def normalize_for_error(text: str) -> str:
    """NFC, maiúsculas e espaços colapsados; conserva acentos, pontuação e dígitos."""

    return " ".join(unicodedata.normalize("NFC", text).upper().split())


def edit_distance(reference: list[str] | str, hypothesis: list[str] | str) -> int:
    """Distância de Levenshtein em caracteres ou tokens."""

    previous = list(range(len(hypothesis) + 1))
    for index, left in enumerate(reference, start=1):
        current = [index]
        for column, right in enumerate(hypothesis, start=1):
            current.append(
                min(
                    previous[column] + 1,
                    current[column - 1] + 1,
                    previous[column - 1] + (left != right),
                )
            )
        previous = current
    return previous[-1]


def error_counts(reference: str, hypothesis: str) -> dict[str, int]:
    reference = normalize_for_error(reference)
    hypothesis = normalize_for_error(hypothesis)
    ref_words = reference.split()
    hyp_words = hypothesis.split()
    return {
        "char_edits": edit_distance(reference, hypothesis),
        "char_total": len(reference),
        "word_edits": edit_distance(ref_words, hyp_words),
        "word_total": len(ref_words),
    }


def percentile(values: list[float], fraction: float) -> float | None:
    if not values:
        return None
    ordered = sorted(values)
    position = (len(ordered) - 1) * fraction
    low, high = math.floor(position), math.ceil(position)
    return round(ordered[low] + (ordered[high] - ordered[low]) * (position - low), 2)


def summarize_runs(rows: list[dict]) -> dict:
    """Agrega por split/condição/modo sem esconder erros individuais."""

    groups: dict[tuple[str, str, str], list[dict]] = {}
    for row in rows:
        groups.setdefault((row["split"], row["condition"], row["mode"]), []).append(row)
    summary = []
    for (split, condition, mode), items in sorted(groups.items()):
        successful = [row for row in items if "error" not in row]
        fields = sorted({name for row in successful for name in row["fields"]})
        field_metrics = {}
        for name in fields:
            field_rows = [row["fields"][name] for row in successful]
            denominator = len(field_rows)
            field_metrics[name] = {
                "correct": sum(item["exact"] for item in field_rows),
                "total": denominator,
                "exact_match": round(sum(item["exact"] for item in field_rows) / denominator, 4)
                if denominator
                else None,
                "missing": sum(item["missing"] for item in field_rows),
            }
        counts = {
            key: sum(row["errors"][key] for row in successful)
            for key in ("char_edits", "char_total", "word_edits", "word_total")
        }
        latency = [row["total_ms"] for row in successful]
        inference = [row["inference_ms"] for row in successful]
        summary.append(
            {
                "split": split,
                "condition": condition,
                "mode": mode,
                "runs": len(items),
                "successful": len(successful),
                "failures": [row["error"] for row in items if "error" in row],
                "cer": round(counts["char_edits"] / counts["char_total"], 4)
                if counts["char_total"]
                else None,
                "wer": round(counts["word_edits"] / counts["word_total"], 4)
                if counts["word_total"]
                else None,
                "field_exact": field_metrics,
                "all_fields_correct": sum(row["all_fields_correct"] for row in successful),
                "valid_json": sum(row["valid_json"] for row in successful),
                "requires_review": sum(row["requires_review"] for row in successful),
                "invented_null_fields": sum(row["invented_null_fields"] for row in successful),
                "load_ms": round(sum(row["load_ms"] for row in successful), 2),
                "total_ms_median": round(statistics.median(latency), 2) if latency else None,
                "total_ms_p95": percentile(latency, 0.95),
                "inference_ms_median": round(statistics.median(inference), 2)
                if inference
                else None,
                "inference_ms_p95": percentile(inference, 0.95),
            }
        )
    return {
        "groups": summary,
        "total_runs": len(rows),
        "successful_runs": sum("error" not in row for row in rows),
    }
