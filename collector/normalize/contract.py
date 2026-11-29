"""R4. Contrato (SP-03 R4) [EM ABERTO: EA-06]."""
from __future__ import annotations

import re

from collector.normalize.dicts import Dicts
from collector.normalize.seniority import earliest
from collector.normalize.text import norm

PATTERNS = {
    "estagio": (r"\bestagi(o|ario|aria)\b",),
    "aprendiz": (r"\b(jovem|menor) aprendiz\b", r"\baprendiz\b"),
    "temporario": (r"\btemporari[oa]\b",),
    "pj": (r"\bpj\b", r"\bpessoa juridica\b"),
    "clt": (r"\bclt\b", r"\bcarteira assinada\b", r"\befetiv[oa]\b"),
    "autonomo": (r"\bautonom[oa]\b", r"\bfreelancer?\b", r"\bfreela\b"),
    "cooperado": (r"\bcooperad[oa]\b",),
}
COMPILED = {k: tuple(re.compile(p) for p in v) for k, v in PATTERNS.items()}
RESERVE = "nao_informado"


def contract(hint: str | None, title: str | None, text: str | None, source: str, d: Dicts) -> str:
    if hint is not None:
        mapped = d.contract_map.get(source, {}).get(hint)
        if mapped:
            return mapped
    for t in (norm(title), norm(text)):
        found = earliest(t, COMPILED)
        if found:
            return found
    return RESERVE
