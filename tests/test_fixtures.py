"""Testes da geração sintética e da separação ajuste/avaliação."""

import hashlib
import json
from pathlib import Path

from PIL import Image

from scripts.generate_fixtures import IMAGE_SIZE, generate_dataset


def _tree_hashes(root: Path) -> dict[str, str]:
    result: dict[str, str] = {}
    for path in sorted(root.rglob("*")):
        if path.is_file():
            result[str(path.relative_to(root))] = hashlib.sha256(path.read_bytes()).hexdigest()
    return result


def test_dataset_has_synthetic_documents_and_disjoint_splits(tmp_path: Path) -> None:
    manifest = generate_dataset(tmp_path / "fixtures")

    assert manifest["seed"] == 20261130
    assert manifest["splits"] == {"ajuste": 8, "avaliacao": 4}
    assert len(manifest["documents"]) == 12

    by_split = {"ajuste": set(), "avaliacao": set()}
    for document in manifest["documents"]:
        by_split[document["split"]].add(document["document_id"])
        image = tmp_path / "fixtures" / document["image"]
        truth = tmp_path / "fixtures" / document["ground_truth"]
        reference = tmp_path / "fixtures" / document["reference"]
        assert image.exists()
        assert truth.exists()
        assert reference.exists()
        with Image.open(image) as opened:
            assert opened.size == IMAGE_SIZE
            assert opened.mode == "RGB"
        payload = json.loads(truth.read_text(encoding="utf-8"))
        assert payload["variant"] == "clean"
        assert "SEM VALIDADE" in payload["reference_text"]
        assert "SEM VALIDADE" in reference.read_text(encoding="utf-8")
        assert payload["fields"]["nome"].startswith("PESSOA FICTÍCIA")
        assert set(payload["fields"]) == {
            "nome",
            "cpf",
            "rg",
            "data_nascimento",
            "filiacao",
            "numero_registro_cnh",
        }
        assert len(payload["fields"]["filiacao"]) == 2
        assert "CPF:" in payload["reference_text"]
        assert "DATA DE NASCIMENTO:" in payload["reference_text"]

    assert by_split["ajuste"].isdisjoint(by_split["avaliacao"])


def test_generation_is_reproducible_for_same_seed(tmp_path: Path) -> None:
    first = tmp_path / "first"
    second = tmp_path / "second"

    generate_dataset(first, seed=1234)
    generate_dataset(second, seed=1234)

    assert _tree_hashes(first) == _tree_hashes(second)


def test_different_seed_changes_rendered_fixture(tmp_path: Path) -> None:
    first = tmp_path / "first"
    second = tmp_path / "second"

    generate_dataset(first, seed=1234)
    generate_dataset(second, seed=5678)

    assert _tree_hashes(first) != _tree_hashes(second)


def test_invalid_split_sizes_are_rejected(tmp_path: Path) -> None:
    try:
        generate_dataset(tmp_path / "fixtures", adjustment_count=0)
    except ValueError as exc:
        assert "pelo menos um" in str(exc)
    else:
        raise AssertionError("tamanho de split inválido deveria ser rejeitado")
