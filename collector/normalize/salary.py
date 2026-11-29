"""R6. Salário (SP-03 R6). Campo ausente fica nulo; nunca se estima (AD-20)."""
from __future__ import annotations

import re
from dataclasses import dataclass
from decimal import Decimal

from collector.normalize.text import fold

NUM = r"(\d{1,3}(?:\.\d{3})+(?:,\d{2})?|\d+(?:,\d{2})?)"
RS = r"r\$\s*"
RANGE_1 = re.compile(rf"\bde\s+{RS}{NUM}\s+a\s+{RS}{NUM}")
RANGE_2 = re.compile(rf"{RS}{NUM}\s+a\s+{RS}{NUM}")
UP_TO = re.compile(rf"\bate\s+{RS}{NUM}")
FROM = re.compile(rf"\ba partir de\s+{RS}{NUM}")
SINGLE = re.compile(rf"{RS}{NUM}")
KEYWORDS = ("salario", "remuneracao", "faixa salarial", "bolsa")
WINDOW = 40
PERIODS = (
    ("hora", re.compile(r"^\s*(/\s*hora|por hora|hora)\b")),
    ("dia", re.compile(r"^\s*(/\s*dia|por dia|diaria)\b")),
    ("ano", re.compile(r"^\s*(/\s*ano|por ano|anual)\b")),
)
MIN_VALUE, MAX_VALUE = Decimal(1), Decimal(1_000_000)


@dataclass(frozen=True)
class Salary:
    min: Decimal | None = None
    max: Decimal | None = None
    period: str | None = None
    text: str | None = None


NONE = Salary()


def parse_number(s: str) -> Decimal:
    return Decimal(s.replace(".", "").replace(",", "."))


def _ok(v: Decimal) -> bool:
    return MIN_VALUE <= v <= MAX_VALUE


def _period(after: str) -> str:
    for name, p in PERIODS:
        if p.search(after):
            return name
    return "mes"


def contexts(title: str | None, text: str | None) -> list[str]:
    """O título inteiro e os 40 caracteres depois de cada palavra de salário."""
    out = [fold(title)]
    for source in (fold(title), fold(text)):
        for kw in KEYWORDS:
            start = 0
            while (i := source.find(kw, start)) != -1:
                out.append(source[i + len(kw): i + len(kw) + WINDOW])
                start = i + len(kw)
    return out


def from_text(title: str | None, text: str | None) -> Salary | None:
    ctx = contexts(title, text)
    values = {parse_number(m.group(1)) for c in ctx for m in SINGLE.finditer(c)}
    values = {v for v in values if _ok(v)}
    for kind, pattern in (("range", RANGE_1), ("range", RANGE_2), ("max", UP_TO), ("min", FROM), ("one", SINGLE)):
        for c in ctx:
            m = pattern.search(c)
            if not m:
                continue
            nums = [parse_number(g) for g in m.groups()]
            if not all(_ok(n) for n in nums):
                continue
            period = _period(c[m.end():])
            if kind == "range":
                lo, hi = nums
                if lo > hi or values != {lo, hi}:
                    return NONE  # passo 6, ou faixa invertida
                return Salary(lo, hi, period)
            if len(values) > 1:
                return NONE      # passo 6: dois ou mais valores que não formam faixa
            v = nums[0]
            if kind == "max":
                return Salary(None, v, period)
            if kind == "min":
                return Salary(v, None, period)
            return Salary(v, v, period)
    return None


def salary(min_num: Decimal | None, max_num: Decimal | None, period_hint: str | None,
           is_predicted: bool, title: str | None, text: str | None) -> Salary:
    if not is_predicted and (min_num is not None or max_num is not None):
        lo = min_num if min_num is not None and _ok(Decimal(min_num)) else None
        hi = max_num if max_num is not None and _ok(Decimal(max_num)) else None
        if lo is not None or hi is not None:
            if lo is not None and hi is not None and lo > hi:
                return NONE
            # sem mapa de período por fonte ainda (revisão 3, N9): o padrão é mês
            return Salary(lo, hi, "mes")
    found = from_text(title, text)
    if found is not None and found != NONE:
        return found
    if found is None and "a combinar" in f"{fold(title)} {fold(text)}":
        return Salary(text="A combinar")
    return NONE
