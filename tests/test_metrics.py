"""Métricas e separação dos casos sintéticos."""

from pathlib import Path

from app.metrics import edit_distance, error_counts, normalize_for_error, percentile, summarize_runs
from scripts.evaluate_dataset import load_cases


def test_normalization_keeps_accents_digits_and_punctuation() -> None:
    assert normalize_for_error("  João   001-02\n") == "JOÃO 001-02"
    assert error_counts("JOÃO 001-02", "JOAO 001-03") == {
        "char_edits": 2,
        "char_total": 11,
        "word_edits": 2,
        "word_total": 2,
    }


def test_edit_distance_counts_insertions_deletions_and_substitutions() -> None:
    assert edit_distance("CPF", "CP") == 1
    assert edit_distance("CPF", "CPFX") == 1
    assert edit_distance("CPF", "CPX") == 1
    assert edit_distance(["JOÃO", "01"], ["JOAO", "01"]) == 1


def test_percentile_and_small_group_are_explicit() -> None:
    assert percentile([], 0.95) is None
    assert percentile([10], 0.95) == 10
    assert percentile([10, 20], 0.95) == 19.5


def test_fixture_cases_keep_variants_out_of_evaluation_split() -> None:
    cases = load_cases(Path("tests/fixtures/synthetic"))

    assert len(cases) == 18
    assert len({case["document_id"] for case in cases}) == 13
    assert sum(case["split"] == "avaliacao" for case in cases) == 4
    assert all(
        case["split"] == "ajuste"
        for case in cases
        if case["condition"] not in ("clean", "negative")
    )
    assert all(case["split"] == "controle" for case in cases if case["condition"] == "negative")
    assert {case["condition"] for case in cases} == {
        "clean",
        "rotation",
        "shadow",
        "blur",
        "perspective",
        "jpeg_quality_35",
        "negative",
    }


def test_summary_preserves_failures_and_field_denominators() -> None:
    row = {
        "split": "ajuste",
        "condition": "clean",
        "mode": "original",
        "fields": {"cpf": {"exact": True, "missing": False}},
        "errors": {"char_edits": 1, "char_total": 10, "word_edits": 1, "word_total": 2},
        "all_fields_correct": True,
        "valid_json": True,
        "requires_review": True,
        "invented_null_fields": 0,
        "load_ms": 5,
        "inference_ms": 10,
        "total_ms": 15,
    }
    failed = {"split": "ajuste", "condition": "clean", "mode": "original", "error": "RuntimeError"}
    group = summarize_runs([row, failed])["groups"][0]

    assert (group["runs"], group["successful"]) == (2, 1)
    assert group["failures"] == ["RuntimeError"]
    assert group["cer"] == 0.1
    assert group["wer"] == 0.5
    assert group["field_exact"]["cpf"]["total"] == 1
