"""Uma vaga bruta vira uma vaga normalizada ou um descarte (SP-03 §1 e §5). Não grava nada."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

from collector.models import Extracted
from collector.normalize.area import area
from collector.normalize.contract import contract
from collector.normalize.dates import published
from collector.normalize.dicts import Dicts
from collector.normalize.region import region
from collector.normalize.role import canonical_role
from collector.normalize.salary import salary
from collector.normalize.seniority import seniority
from collector.normalize.text import norm
from collector.normalize.work_mode import work_mode


@dataclass(frozen=True)
class Normalized:
    title: str
    company: str | None
    snippet: str | None
    area: str
    area_rule: str
    role_canonical: str
    work_mode: str
    contract: str
    seniority: str
    salary_min: Decimal | None
    salary_max: Decimal | None
    salary_period: str | None
    salary_text: str | None
    city: str | None
    state: str | None
    region: str
    location_text: str | None
    url: str
    published_at: datetime
    date_precision: str


@dataclass(frozen=True)
class Discard:
    reason: str   # discard_reason de DOC-03 §3


def is_talent_pool(source: str, e: Extracted, d: Dicts) -> bool:
    """Banco de talentos fica fora da lista (SP-03 §5; EF-11)."""
    marks = d.talent_pool.get(source, frozenset())
    return (e.contract_hint in marks) or ("banco de talentos" in norm(e.title))


def normalize_raw(source: str, e: Extracted, search_area: str, search_scope: str,
                  first_seen: datetime, last_seen: datetime, d: Dicts,
                  remoto_por_filtro: bool) -> Normalized | Discard:
    if not (e.url or "").strip():
        return Discard("sem_link")
    if not (e.title or "").strip():
        return Discard("sem_titulo")
    if is_talent_pool(source, e, d):
        return Discard("banco_de_talentos")
    mode = work_mode(e.work_mode_hint, e.title, e.text_for_rules, source, search_scope, remoto_por_filtro, d)
    loc = region(e.city, e.state_uf, e.state_name, e.location_text, mode, search_scope, d)
    if isinstance(loc, str):
        return Discard(loc)
    role = canonical_role(e.title, d)
    area_name, rule = area(role, e.title, e.source_category, search_area, d)
    sal = salary(e.salary_min_num, e.salary_max_num, e.salary_period_hint, e.salary_is_predicted,
                 e.title, e.text_for_rules)
    when, precision = published(e.published_at, e.relative_date_text, e.date_precision, first_seen, last_seen)
    return Normalized(
        title=e.title.strip(),
        company=e.company,
        snippet=e.snippet,
        area=area_name,
        area_rule=rule,
        role_canonical=role,
        work_mode=mode,
        contract=contract(e.contract_hint, e.title, e.text_for_rules, source, d),
        seniority=seniority(e.title),
        salary_min=sal.min,
        salary_max=sal.max,
        salary_period=sal.period,
        salary_text=sal.text,
        city=loc.city,
        state=loc.state,
        region=loc.region,
        location_text=loc.location_text,
        url=e.url.strip(),
        published_at=when,
        date_precision=precision,
    )
