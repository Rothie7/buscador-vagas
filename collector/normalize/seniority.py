"""R5. Senioridade, só pelo título (SP-03 R5)."""
from __future__ import annotations

import re

from collector.normalize.text import norm

PATTERNS: dict[str, tuple[str, ...]] = {
    "estagio": (r"\bestagi(o|ario|aria)\b",),
    "junior": (r"\bjunior\b", r"\bjr\b", r"\bi\b"),
    "pleno": (r"\bpleno\b", r"\bpl\b", r"\bii\b"),
    "senior": (r"\bsenior\b", r"\bsr\b", r"\biii\b"),
    "especialista": (r"\bespecialista\b",),
    "lideranca": (r"\b(coordenador|gerente|supervisor|lider|head)a?\b",),
}
COMPILED = {k: tuple(re.compile(p) for p in ps) for k, ps in PATTERNS.items()}
# graus que R2 tira do título antes de procurar o cargo (liderança e especialista ficam)
DEGREES = tuple(p for k in ("junior", "pleno", "senior", "estagio") for p in COMPILED[k])
RESERVE = "nao_informada"


def earliest(text: str, compiled: dict[str, tuple[re.Pattern, ...]]) -> str | None:
    """O valor cujo casamento começa mais cedo no texto (desempate de R4 e R5)."""
    best: tuple[int, str] | None = None
    for value, patterns in compiled.items():
        for p in patterns:
            m = p.search(text)
            if m and (best is None or m.start() < best[0]):
                best = (m.start(), value)
    return None if best is None else best[1]


def seniority(title: str | None) -> str:
    return earliest(norm(title), COMPILED) or RESERVE
