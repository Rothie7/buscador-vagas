"""R2. Cargo canônico (SP-03 R2)."""
from __future__ import annotations

import re

from rapidfuzz import fuzz

from collector.normalize.dicts import Dicts
from collector.normalize.seniority import DEGREES
from collector.normalize.text import limpar_titulo, norm

RESERVE = "Outro"
THRESHOLD = 90


def role_key(title: str | None) -> str:
    """norm(limpar_titulo(título)) sem os graus de senioridade."""
    t = norm(limpar_titulo(title))
    for p in DEGREES:
        t = p.sub(" ", t)
    return re.sub(r"\s+", " ", t).strip()


def canonical_role(title: str | None, d: Dicts) -> str:
    t = role_key(title)
    if not t:
        return RESERVE
    for r in d.roles:
        if t in r.synonyms:
            return r.canonical
    best_score, best = 0.0, None
    for r in d.roles:                      # na ordem do arquivo: empate fica com o primeiro
        score = max(fuzz.ratio(t, s) for s in r.synonyms)
        if score > best_score:
            best_score, best = score, r.canonical
    return best if best is not None and best_score >= THRESHOLD else RESERVE
