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


def _cnh_label(regions: list[_Region], marker: str) -> _Region | None:
    return next((item for item in regions if marker in _fold(item.detection.text)), None)


def _looks_like_cnh(regions: list[_Region]) -> bool:
    if _cnh_label(regions, "NOME E SOBRENOME") is None:
        return False
    return sum(
        _cnh_label(regions, marker) is not None
        for marker in ("IDENTIDADE", "REGISTRO", "FILIACAO")
    ) >= 2


def _cnh_field(value: str | None, evidence: list[_Region]) -> ParsedField:
    return ParsedField(
        value,
        (value,) if value else (),
        tuple(item.detection for item in evidence),
    )


def _parse_cnh(regions: list[_Region]) -> ParsedDocument:
    """Lê apenas zonas rotuladas de CNH antiga; campos inseguros ficam sem valor."""

    fields = {name: _cnh_field(None, []) for name in FIELD_NAMES}
    name_label = _cnh_label(regions, "NOME E SOBRENOME")
    if name_label:
        line = [
            item
            for item in regions
            if name_label.y1 <= item.y0 <= name_label.y1 + 65
            and name_label.x0 - 65 <= item.x0 <= name_label.x0 + 800
            and item.detection.text.strip()
        ]
        if line:
            first_y = min(item.center_y for item in line)
            words = sorted(
                (item for item in line if abs(item.center_y - first_y) <= 22),
                key=lambda item: item.x0,
            )
            fields["nome"] = _cnh_field(
                " ".join(item.detection.text.strip() for item in words),
                [name_label, *words],
            )

    birth_label = _cnh_label(regions, "NASCIMENTO")
    if birth_label:
        dates = [
            (item, match.group())
            for item in regions
            if birth_label.y1 <= item.y0 <= birth_label.y1 + 60
            and birth_label.x0 - 350 <= item.x0 <= birth_label.x1 + 150
            if (match := re.search(r"\b\d{2}/\d{2}/\d{4}\b", item.detection.text))
        ]
        if dates:
            item, value = min(dates, key=lambda pair: (pair[0].y0, pair[0].x0))
            fields["data_nascimento"] = _cnh_field(value, [birth_label, item])

    cpf_label = next(
        (item for item in regions if _fold(item.detection.text).strip() == "CPF"), None
    )
    if cpf_label:
        cpfs = [
            (item, match.group())
            for item in regions
            if cpf_label.y1 <= item.y0 <= cpf_label.y1 + 70
            and cpf_label.x0 - 60 <= item.x0 <= cpf_label.x0 + 300
            if (match := re.search(r"\b\d{3}\.\d{3}\.\d{3}-\d{2}\b", item.detection.text))
        ]
        if cpfs:
            item, value = min(cpfs, key=lambda pair: (pair[0].y0, pair[0].x0))
            fields["cpf"] = _cnh_field(value, [cpf_label, item])

    identity_label = _cnh_label(regions, "IDENTIDADE")
    if identity_label:
        candidates = [
            item for item in regions
            if identity_label.y1 <= item.y0 <= identity_label.y1 + 75
            and identity_label.x0 - 120 <= item.x0 <= identity_label.x0 + 250
            and any(char.isdigit() for char in item.detection.text)
        ]
        if candidates:
            item = min(candidates, key=lambda region: (region.y0, region.x0))
            # A célula junta documento, órgão e UF; não inferir RG do texto concatenado.
            fields["rg"] = ParsedField(
                None,
                (item.detection.text.strip(),),
                (identity_label.detection, item.detection),
            )

    filiation: list[ParsedField] = []
    filiation_label = _cnh_label(regions, "FILIACAO")
    if filiation_label:
        parents = sorted(
            (
                item for item in regions
                if filiation_label.y1 <= item.y0 <= filiation_label.y1 + 200
                and filiation_label.x0 - 50 <= item.x0 <= filiation_label.x0 + 650
                and len(item.detection.text.split()) >= 2
                and item.detection.text.replace(" ", "").isalpha()
            ),
            key=lambda item: (item.y0, item.x0),
        )
        filiation = [
            _cnh_field(item.detection.text.strip(), [filiation_label, item])
            for item in parents[:2]
        ]

    return ParsedDocument(fields=fields, filiacao=filiation, unresolved_labels=())


def _identity_marker(regions: list[_Region], markers: tuple[str, ...]) -> _Region | None:
    return next(
        (
            item
            for item in regions
            if any(marker in _fold(item.detection.text) for marker in markers)
        ),
        None,
    )


def _is_identity_label(item: _Region) -> bool:
    text = _fold(item.detection.text).strip()
    return (
        text.startswith((
            "NOME", "SEXO", "NACIONALIDADE", "DATA DE NASCIMENTO", "NASCIMENTO",
            "CPF", "RG", "REGISTRO", "FILI", "DOC", "ORGAO", "NUMERO", "TITULO",
            "NIS", "PIS", "PASEP", "CTPS", "DATA DE", "VALIDADE",
        ))
        and len(text) < 80
    )


def _value_text(item: _Region) -> str:
    return item.detection.text.strip()


def _is_alpha_name(text: str) -> bool:
    letters = "".join(char for char in text if char.isalpha())
    return len(letters) >= 3 and len(text.split()) >= 2


def _is_name_fragment(text: str) -> bool:
    letters = "".join(char for char in text if char.isalpha())
    return len(letters) >= 2 and any(char.isalpha() for char in text)


def _date_candidate(text: str) -> str | None:
    match = re.search(r"\b(\d{2})\s*[/.-]?\s*(\d{2})\s*[/.-]?\s*(\d{4})\b", text)
    return f"{match.group(1)}/{match.group(2)}/{match.group(3)}" if match else None


def _cpf_candidate(text: str) -> str | None:
    match = re.search(r"\b(\d{3})[.\s](\d{3})[.\s](\d{3})[-\s](\d{2})\b", text)
    return "".join(match.groups()) if match else None


def _parse_identity(regions: list[_Region]) -> ParsedDocument:
    """Lê zonas comuns de RG/CIN e mantém campos incertos como candidatos."""

    fields = {name: _cnh_field(None, []) for name in FIELD_NAMES}
    name_label = _identity_marker(regions, ("NOME / NAME", "NOME"))
    if name_label:
        following = [
            item for item in regions
            if name_label.y1 - 5 <= item.y0 <= name_label.y1 + 75
            and abs(item.x0 - name_label.x0) <= 80
            and not _is_identity_label(item)
            and _is_name_fragment(_value_text(item))
        ]
        following = sorted(following, key=lambda item: (item.y0, item.x0))[:2]
        if following:
            fields["nome"] = _cnh_field(
                " ".join(_value_text(item) for item in following),
                [name_label, *following],
            )
    else:
        civil_label = _identity_marker(regions, ("REGISTRO CIVIL",))
        if civil_label:
            following = [
                item for item in regions
                if civil_label.y1 <= item.y0 <= civil_label.y1 + 45
                and abs(item.x0 - civil_label.x0) <= 30
                and _is_alpha_name(_value_text(item))
            ]
            if following:
                item = min(following, key=lambda region: (region.y0, region.x0))
                fields["nome"] = _cnh_field(_value_text(item), [civil_label, item])

    birth_label = _identity_marker(
        regions, ("DATA DE NASCIMENTO", "DATA DE NASCI", "NASCIMENTO", "DATE OF BIRTH", "BIRTH")
    )
    if birth_label:
        dates = [
            (item, value)
            for item in regions
            if birth_label.y1 - 5 <= item.y0 <= birth_label.y1 + 65
            and birth_label.x0 - 80 <= item.x0 <= birth_label.x1 + 250
            if (value := _date_candidate(_value_text(item)))
        ]
        if dates:
            item, value = min(dates, key=lambda pair: (pair[0].y0, pair[0].x0))
            fields["data_nascimento"] = _cnh_field(value, [birth_label, item])

    cpf_values = [
        (item, value)
        for item in regions
        if (value := _cpf_candidate(_value_text(item)))
    ]
    if cpf_values:
        item, value = min(cpf_values, key=lambda pair: (pair[0].y0, pair[0].x0))
        cpf_label = _identity_marker(regions, ("CPF",))
        fields["cpf"] = _cnh_field(value, [*( [cpf_label] if cpf_label else []), item])

    rg_label = _identity_marker(regions, ("REGISTRO GERAL", "REGISTRO"))
    if rg_label:
        candidates = [
            item for item in regions
            if rg_label.x1 <= item.x0
            and abs(item.center_y - rg_label.center_y) <= max(rg_label.height, item.height)
            and any(char.isdigit() for char in _value_text(item))
            and not _date_candidate(_value_text(item))
        ]
        if candidates:
            item = min(candidates, key=lambda region: (region.x0 - rg_label.x1, region.y0))
            fields["rg"] = _cnh_field(_value_text(item), [rg_label, item])
    if fields["rg"].value is None:
        rg_label = next(
            (item for item in regions if re.match(r"^RG(?:\s|/|$)", _fold(_value_text(item)))),
            None,
        )
        if rg_label:
            candidates = [
                item for item in regions
                if rg_label.y1 - 5 <= item.y0 <= rg_label.y1 + 45
                and rg_label.x0 - 20 <= item.x0 <= rg_label.x0 + 160
                and any(char.isdigit() for char in _value_text(item))
                and not _cpf_candidate(_value_text(item))
            ]
            if candidates:
                item = min(candidates, key=lambda region: (region.y0, region.x0))
                fields["rg"] = _cnh_field(_value_text(item), [rg_label, item])

    filiation: list[ParsedField] = []
    filiation_label = _identity_marker(regions, ("FILI",))
    if filiation_label is None:
        possible_labels = [
            item for item in regions
            if item.y0 >= 420
            and item.x0 < 260
            and len(_value_text(item)) <= 16
            and _is_name_fragment(_value_text(item))
            and not any(char.isdigit() for char in _value_text(item))
            and not _is_identity_label(item)
        ]
        if possible_labels:
            filiation_label = min(possible_labels, key=lambda item: (item.y0, item.x0))
    if filiation_label:
        parents = sorted(
            (
                item for item in regions
                if filiation_label.y1 - 5 <= item.y0 <= filiation_label.y1 + 115
                and abs(item.x0 - filiation_label.x0) <= 35
                and not _is_identity_label(item)
                and _is_alpha_name(_value_text(item))
            ),
            key=lambda item: (item.y0, item.x0),
        )
        filiation = [
            _cnh_field(_value_text(item), [filiation_label, item])
            for item in parents[:2]
        ]

    return ParsedDocument(fields=fields, filiacao=filiation, unresolved_labels=())


def _looks_like_identity(regions: list[_Region]) -> bool:
    folded = [_fold(item.detection.text) for item in regions]
    return (
        any("REGISTRO GERAL" in text or text.startswith("REGISTRO") for text in folded)
        or any("REGISTRO CIVIL" in text for text in folded)
        or any(text.strip() in ("NOME", "NOME / NAME") for text in folded)
    )


def parse_fields(detections: list[OCRDetection]) -> ParsedDocument:
    """Retorna candidatos brutos; não normaliza ou valida documentos/datas."""

    regions = sorted(
        (region for item in detections if (region := _region(item)) is not None),
        key=lambda item: (item.center_y, item.x0),
    )
    if _looks_like_cnh(regions):
        return _parse_cnh(regions)
    if _looks_like_identity(regions):
        return _parse_identity(regions)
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
