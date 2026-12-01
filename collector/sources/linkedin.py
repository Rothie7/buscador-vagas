"""Fonte LinkedIn (SP-02 §3 e §4.1): o endpoint de convidado da busca de vagas."""
from __future__ import annotations

import html
import re
from datetime import datetime, timedelta, timezone
from typing import Any, Iterator

from collector.config import CollectConfig, SourceConfig
from collector.http import SourceHttp
from collector.models import Extracted, RawJob, SearchQuery
from collector.texto import clean_html, make_snippet

SOURCE = "linkedin"
URL = "https://www.linkedin.com/jobs-guest/jobs/api/seeMoreJobPostings/search"
PAGE_SIZE = 10
REMOTO_POR_FILTRO = False          # o f_WT=2 não é respeitado pelo endpoint de convidado (AD-31)
LAST_WEEK = "r604800"
DETALHE = True                     # a descrição vem da página da vaga (SP-02 §4.2, AD-32)
DETAIL_URL = "https://www.linkedin.com/jobs-guest/jobs/api/jobPosting/{id}"
_MARKUP = re.compile(r'class="show-more-less-html__markup[^"]*"[^>]*>(.*?)</div>', re.S)
BRT = timezone(timedelta(hours=-3))
SCOPE_PARAMS = {
    "rj": {"location": "Rio de Janeiro, Brazil"},
    "remoto_br": {"location": "Brazil", "f_WT": "2"},
}
_LI = re.compile(r"<li>(.*?)</li>", re.S)
_URN = re.compile(r'data-entity-urn="urn:li:jobPosting:(\d+)"')


def cards(fragment: str) -> list[tuple[str, str]]:
    out = []
    for li in _LI.findall(fragment):
        m = _URN.search(li)
        if m:
            out.append((m.group(1), li))
    return out


def _class(card: str, name: str) -> str | None:
    m = re.search(rf'class="[^"]*\b{name}\b[^"]*"[^>]*>(.*?)</(?:h3|h4|span|a)>', card, re.S)
    return clean_html(html.unescape(m.group(1))) if m else None


class LinkedInCollector:
    source = SOURCE

    def __init__(self, http: SourceHttp) -> None:
        self.http = http

    def collect(self, query: SearchQuery) -> Iterator[RawJob]:
        base = {"keywords": query.term, "f_TPR": LAST_WEEK, **SCOPE_PARAMS[query.scope]}
        for page in range(query.max_pages):
            found = cards(self.http.get(URL, params={**base, "start": page * PAGE_SIZE}).text)
            for job_id, card in found:
                yield RawJob(SOURCE, job_id, {"html": card})
            if len(found) < PAGE_SIZE:
                return

    def extract(self, payload: dict[str, Any]) -> Extracted:
        return extract(payload)


def detail_url(source_job_id: str, payload: dict[str, Any]) -> str:
    return DETAIL_URL.format(id=source_job_id)


def parse_detail(page: str) -> dict[str, Any]:
    m = _MARKUP.search(page)
    texto = clean_html(m.group(1)) if m else None
    if not texto:
        raise ValueError("página sem descrição")
    return {"texto": texto}


def extract(payload: dict[str, Any]) -> Extracted:
    card = payload.get("html") or ""
    texto = (payload.get("detalhe") or {}).get("texto")
    urn = _URN.search(card)
    title = _class(card, "base-search-card__title")
    company = _class(card, "base-search-card__subtitle")
    location = _class(card, "job-search-card__location")
    city = uf = None
    if location and re.fullmatch(r"[^,]+, [A-Z]{2}", location):
        city, uf = (x.strip() for x in location.split(","))
    when = re.search(r'<time[^>]+datetime="(\d{4}-\d{2}-\d{2})"', card)
    published = datetime.fromisoformat(when.group(1)).replace(hour=12, tzinfo=BRT) if when else None
    return Extracted(
        title=title, company=company, city=city, state_name=None, state_uf=uf, location_text=location,
        work_mode_hint=None, contract_hint=None, salary_min_num=None, salary_max_num=None,
        salary_period_hint=None, salary_is_predicted=False, source_category=None, snippet=make_snippet(texto),
        text_for_rules=" ".join(p for p in (title, texto) if p), url=f"https://www.linkedin.com/jobs/view/{urn.group(1)}" if urn else None,
        published_at=published, relative_date_text=None, date_precision="exata",
    )


def factory(src: SourceConfig, collect: CollectConfig) -> LinkedInCollector:
    return LinkedInCollector(SourceHttp(SOURCE, src.interval_s, collect.timeout_s, collect.retry_after_max_s))
