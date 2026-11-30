"""Associação determinística de rótulos a regiões OCR próximas."""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass

from app.ocr_engine import OCRDetection

FIELD_NAMES = ("nome", "cpf", "rg", "data_nascimento")
LABEL = re.compile(
    r"^(DATA\s+DE\s+NASCIMENTO|FILIA..O(?:\s+[12])?|NOME|CPF|RG)(?=\s|:|\-|$)\s*[:\-]?\s*(.*)$",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class ParsedField:
    value: str | None
    candidates: tuple[str, ...]
    evidence: tuple[OCRDetection, ...]
    ambiguous: bool = False


@dataclass(frozen=True)
class ParsedDocument:
    fields: dict[str, ParsedField]
    filiacao: list[ParsedField]
    unresolved_labels: tuple[str, ...]


@dataclass(frozen=True)
class _Region:
    detection: OCRDetection
    x0: int
    y0: int
    x1: int
    y1: int

    @property
    def height(self) -> int:
        return max(1, self.y1 - self.y0)

    @property
    def center_y(self) -> float:
        return (self.y0 + self.y1) / 2


def _region(detection: OCRDetection) -> _Region | None:
    if len(detection.bbox) < 3 or any(len(point) != 2 for point in detection.bbox):
        return None
    xs = [point[0] for point in detection.bbox]
    ys = [point[1] for point in detection.bbox]
    if max(xs) <= min(xs) or max(ys) <= min(ys):
        return None
    return _Region(detection, min(xs), min(ys), max(xs), max(ys))


def _fold(text: str) -> str:
    decomposed = unicodedata.normalize("NFKD", text)
    return "".join(c for c in decomposed if not unicodedata.combining(c)).upper()


def _label(text: str) -> tuple[str, str, int | None] | None:
    match = LABEL.match(_fold(text.strip()))
    if not match:
        return None
    raw_label = match.group(1)
    # Extract the value from the original string, preserving accents and leading zeros.
    value = text.strip()[match.start(2) :].strip()
    if raw_label.startswith("FILIA"):
        number = re.search(r"[12]$", raw_label)
        return "filiacao", value, int(number.group()) if number else None
    names = {"DATA DE NASCIMENTO": "data_nascimento", "NOME": "nome", "CPF": "cpf", "RG": "rg"}
    return names[raw_label], value, None


def _nearest_value(label: _Region, values: list[_Region], labels: list[_Region]) -> _Region | None:
    same_row = [
        item
        for item in values
        if item.x0 >= label.x1 - 5
        and abs(item.center_y - label.center_y) <= max(item.height, label.height) * 0.75
        and not any(
            other is not label
            and label.x1 <= other.x0 < item.x0
            and abs(other.center_y - label.center_y) <= max(other.height, label.height) * 0.75
            for other in labels
        )
    ]
    if same_row:
        return min(
            same_row, key=lambda item: (item.x0 - label.x1, abs(item.center_y - label.center_y))
        )

    below = [
        item
        for item in values
        if 0 <= item.y0 - label.y1 <= label.height * 2.5
        and abs(item.x0 - label.x0) <= max(label.x1 - label.x0, 40)
        and not any(other is not label and label.y1 <= other.y0 < item.y0 for other in labels)
    ]
    return (
        min(below, key=lambda item: (item.y0 - label.y1, abs(item.x0 - label.x0)))
        if below
        else None
    )


def _merge(matches: list[tuple[str, tuple[OCRDetection, ...]]]) -> ParsedField:
    unique = tuple(dict.fromkeys(value for value, _ in matches if value))
    evidence_list: list[OCRDetection] = []
    seen: set[int] = set()
    for _, pair in matches:
        for detection in pair:
            if id(detection) not in seen:
                evidence_list.append(detection)
                seen.add(id(detection))
    evidence = tuple(evidence_list)
    return ParsedField(unique[0] if len(unique) == 1 else None, unique, evidence, len(unique) > 1)


def parse_fields(detections: list[OCRDetection]) -> ParsedDocument:
    """Retorna candidatos brutos; não normaliza ou valida documentos/datas."""

    regions = sorted(
        (region for item in detections if (region := _region(item)) is not None),
        key=lambda item: (item.center_y, item.x0),
    )
    labeled = [(item, found) for item in regions if (found := _label(item.detection.text))]
    label_regions = [item for item, _ in labeled]
    values = [item for item in regions if item not in label_regions]
    matches: dict[str, list[tuple[str, tuple[OCRDetection, ...]]]] = {
        name: [] for name in FIELD_NAMES
    }
    filiacao_matches: list[tuple[int | None, int, str, tuple[OCRDetection, ...]]] = []
    unresolved: list[str] = []
    for label, (name, inline, number) in labeled:
        nearest = None if inline else _nearest_value(label, values, label_regions)
        value = inline or (nearest.detection.text.strip() if nearest else "")
        if not value:
            unresolved.append(label.detection.text)
            continue
        evidence = (label.detection,) if inline else (label.detection, nearest.detection)
        if name == "filiacao":
            filiacao_matches.append((number, label.y0, value, evidence))
        else:
            matches[name].append((value, evidence))

    grouped: dict[int | None, list[tuple[str, tuple[OCRDetection, ...]]]] = {}
    for number, _, value, evidence in sorted(filiacao_matches, key=lambda item: item[1]):
        if number is None:
            # Unnumbered labels remain separate entries; no kinship is inferred.
            grouped.setdefault(len(grouped) + 3, []).append((value, evidence))
        else:
            grouped.setdefault(number, []).append((value, evidence))
    return ParsedDocument(
        fields={name: _merge(matches[name]) for name in FIELD_NAMES},
        filiacao=[_merge(grouped[number]) for number in sorted(grouped)],
        unresolved_labels=tuple(unresolved),
    )
