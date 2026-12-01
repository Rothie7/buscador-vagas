"""R3. Modalidade (SP-03 R3), com o passo 4 da AD-25."""
from __future__ import annotations

import re

from collector.normalize.dicts import Dicts
from collector.normalize.text import norm

TITLE = {
    "hibrido": (r"\bhibrid[oa]\b", r"\bsemi ?presencial\b"),
    "remoto": (r"\bremot[oa]\b", r"\bhome ?office\b", r"\bteletrabalho\b"),
    "presencial": (r"\bpresencial\b",),
}
TEXT = {
    "hibrido": TITLE["hibrido"],
    # no texto, «remoto» solto não basta (o «acesso remoto» do suporte)
    "remoto": (r"\b(trabalho|vaga|modelo|regime|modalidade) remot[oa]\b", r"\b100 remot[oa]\b",
               r"\bhome ?office\b", r"\bteletrabalho\b"),
    "presencial": TITLE["presencial"],
}
TITLE_RE = {k: tuple(re.compile(p) for p in v) for k, v in TITLE.items()}
TEXT_RE = {k: tuple(re.compile(p) for p in v) for k, v in TEXT.items()}
RESERVE = "nao_informada"


def _decide(text: str, patterns) -> str | None:
    """None se nada casou; senão o valor, com o desempate de R3."""
    hits = {v for v, ps in patterns.items() if any(p.search(text) for p in ps)}
    if not hits:
        return None
    if "hibrido" in hits:
        return "hibrido"
    if hits == {"remoto", "presencial"}:
        return RESERVE  # decidido: o empate não passa ao passo seguinte
    return hits.pop()


def work_mode(hint: str | None, title: str | None, text: str | None, source: str,
              search_scope: str, remoto_por_filtro: bool, d: Dicts) -> str:
    if hint is not None:
        mapped = d.work_mode_map.get(source, {}).get(hint)
        if mapped:
            return mapped
    for t, patterns in ((norm(title), TITLE_RE), (norm(text), TEXT_RE)):
        decided = _decide(t, patterns)
        if decided is not None:
            return decided
    if search_scope == "remoto_br" and remoto_por_filtro:
        return "remoto"
    return RESERVE
