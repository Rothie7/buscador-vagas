"""SP-04: em que vaga cada bruta entra, e como a vaga é montada das suas brutas. Sem banco aqui."""
from __future__ import annotations

import hashlib
from dataclasses import dataclass
from datetime import datetime

from rapidfuzz import fuzz

from collector.normalize.pipeline import Normalized
from collector.normalize.region import UNKNOWN
from collector.normalize.role import RESERVE as ROLE_RESERVE
from collector.normalize.text import norm

# §4: prioridade das fontes para o link e para a ordem dos grupos
PRIORITY = {"gupy": 1, "solides": 1, "catho": 2, "infojobs": 2, "linkedin": 2, "indeed": 2, "adzuna": 3, "jooble": 3}
THRESHOLD = 90      # D5
WINDOW_DAYS = 30    # D4


def priority(source: str) -> int:
    return PRIORITY.get(source, 9)


def dedup_key(n: Normalized) -> str:
    """D2: sha1(norm(cargo) | norm(empresa) | norm(cidade)); cargo «Outro» usa o título."""
    base = n.title if n.role_canonical == ROLE_RESERVE else n.role_canonical
    return hashlib.sha1(f"{norm(base)}|{norm(n.company)}|{norm(n.city)}".encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class Linked:
    """Uma bruta ligada à vaga, já normalizada."""
    raw_id: int
    source: str
    first_seen_at: datetime
    n: Normalized


def ordered(items: list[Linked]) -> list[Linked]:
    """Prioridade da fonte; empate, o menor first_seen_at; empate, o menor id (§3)."""
    return sorted(items, key=lambda x: (priority(x.source), x.first_seen_at, x.raw_id))


def merge(items: list[Linked]) -> dict:
    """§3: cada grupo de campos vem inteiro de uma bruta só (CQ-SP04-07)."""
    o = ordered(items)
    top = o[0]

    def first(pred) -> Normalized:
        return next((x.n for x in o if pred(x.n)), top.n)

    earliest = min(o, key=lambda x: x.n.published_at)          # o desempate segue a ordem de §3
    local = first(lambda n: n.region != UNKNOWN)
    area_src = first(lambda n: n.area_rule != "reserva")
    salary_src = first(lambda n: n.salary_min is not None or n.salary_max is not None or n.salary_text is not None)
    return {
        "url": top.n.url,                                                        # link
        "published_at": earliest.n.published_at,                                 # data
        "date_precision": earliest.n.date_precision,
        "sources": sorted({x.source for x in o}),                                # fontes
        "title": top.n.title, "role_canonical": top.n.role_canonical,            # identidade
        "seniority": top.n.seniority, "dedup_key": dedup_key(top.n),
        "company": first(lambda n: n.company is not None).company,               # empresa
        "work_mode": local.work_mode, "city": local.city, "state": local.state,  # local
        "region": local.region, "location_text": local.location_text,
        "area": area_src.area, "area_rule": area_src.area_rule,                  # área
        "contract": first(lambda n: n.contract != "nao_informado").contract,     # contrato
        "salary_min": salary_src.salary_min, "salary_max": salary_src.salary_max,  # salário
        "salary_period": salary_src.salary_period, "salary_text": salary_src.salary_text,
        "snippet": first(lambda n: n.snippet is not None).snippet,               # trecho
    }


def pick_candidate(title: str, candidates: list[tuple[int, str]]) -> int | None:
    """D5 e D6: token_set_ratio >= 90; vence a maior pontuação; empate, o menor id."""
    best: tuple[float, int] | None = None
    for job_id, cand_title in candidates:
        score = fuzz.token_set_ratio(norm(title), norm(cand_title))
        if score >= THRESHOLD and (best is None or score > best[0] or (score == best[0] and job_id < best[1])):
            best = (score, job_id)
    return None if best is None else best[1]


# as colunas de jobs que a gravação escreve: todo campo da vaga normalizada, mais fontes e chave
JOB_FIELDS = tuple(Normalized.__dataclass_fields__) + ("sources", "dedup_key")
