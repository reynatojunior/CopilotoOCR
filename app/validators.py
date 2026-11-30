"""Validações determinísticas de candidatos brutos do OCR."""

from __future__ import annotations

import re
from datetime import date, datetime

CPF_PATTERN = re.compile(r"^(?:\d{3}\.\d{3}\.\d{3}-\d{2}|\d{11})$")


def normalize_cpf(raw: str) -> str | None:
    """Valida dígitos verificadores; não confirma titularidade."""

    candidate = raw.strip()
    if not CPF_PATTERN.fullmatch(candidate):
        return None
    digits = re.sub(r"\D", "", candidate)
    if len(set(digits)) == 1:
        return None
    for size in (9, 10):
        total = sum(int(digit) * (size + 1 - index) for index, digit in enumerate(digits[:size]))
        check = (total * 10) % 11
        if check == 10:
            check = 0
        if check != int(digits[size]):
            return None
    return f"{digits[:3]}.{digits[3:6]}.{digits[6:9]}-{digits[9:]}"


def normalize_birth_date(raw: str, *, today: date | None = None) -> str | None:
    """Aceita ISO ou DD/MM/AAAA e rejeita datas futuras/impossíveis."""

    candidate = raw.strip()
    try:
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}", candidate):
            parsed = date.fromisoformat(candidate)
        elif re.fullmatch(r"\d{2}/\d{2}/\d{4}", candidate):
            parsed = datetime.strptime(candidate, "%d/%m/%Y").date()
        else:
            return None
    except ValueError:
        return None
    return parsed.isoformat() if parsed <= (today or date.today()) else None


def preserve_name(raw: str) -> str | None:
    """Preserva acentos; OCR com caractere substituto fica apenas como candidato."""

    candidate = raw.strip()
    return candidate if candidate and "\ufffd" not in candidate else None


def preserve_rg(raw: str) -> str | None:
    """RG não tem regra nacional universal; mantém a string observada."""

    candidate = raw.strip()
    return candidate if candidate and "\ufffd" not in candidate else None
