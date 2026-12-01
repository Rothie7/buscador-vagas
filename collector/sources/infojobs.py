"""Fonte InfoJobs (SP-02 §3 e §4.1): as páginas de busca do estado do Rio, ordenadas por data."""
from __future__ import annotations

import html
import re
from datetime import datetime, timedelta, timezone
from typing import Any, Iterator
from urllib.parse import quote_plus

from collector.config import CollectConfig, SourceConfig
from collector.http import SourceHttp
from collector.models import Extracted, RawJob, SearchQuery
from collector.texto import clean_html, make_snippet

SOURCE = "infojobs"
BASE = "https://www.infojobs.com.br"
REMOTO_POR_FILTRO = False          # sem filtro de remoto: só o escopo rj
DETALHE = True                     # descrição e modalidade vêm da página da vaga (SP-02 §4.2, AD-32)
_MODE = re.compile(r'<div class="text-medium small font-weight-bold mb-4">(.*?)</div>', re.S)
_PANEL = re.compile(r'js_vacancyDataPanels(.*?)(?:<a class="promo-cw|Outras vagas similares)', re.S)
BRT = timezone(timedelta(hours=-3))
_CARD = re.compile(r'(?=<div[^>]+id="vacancy\d+")')
_ID = re.compile(r'id="vacancy(\d+)"')


def search_url(term: str) -> str:
    return f"{BASE}/vagas-de-emprego-{quote_plus(term)}-em-rio-janeiro.aspx"


def cards(page_html: str) -> list[tuple[str, str]]:
    """(id, html do card) de cada vaga da página."""
    out = []
    for part in _CARD.split(page_html)[1:]:
        m = _ID.search(part)
        end = part.find('<div data-typesimilar')
        out.append((m.group(1), part[: end if end > 0 else len(part)]))
    return out


def _txt(fragment: str | None) -> str | None:
    if fragment is None:
        return None
    return clean_html(html.unescape(re.sub(r'\s(title|data-bs-title)="[^"]*"', "", fragment)))


def _company(fragment: str) -> str | None:
    """O nome sem o texto do selo de empresa verificada que vem junto no card."""
    t = _txt(fragment)
    if t:
        t = re.sub(r"\s*Este selo indica.*$", "", t).strip()
    return t or None


def _icon(card: str, name: str) -> str | None:
    m = re.search(rf'#{name}"\s*/>\s*</svg>(.*?)</div>', card, re.S)
    return _txt(m.group(1)) if m else None


class InfoJobsCollector:
    source = SOURCE

    def __init__(self, http: SourceHttp) -> None:
        self.http = http

    def collect(self, query: SearchQuery) -> Iterator[RawJob]:
        if query.scope != "rj":
            return
        seen: set[str] = set()
        for page in range(1, query.max_pages + 1):
            params = {"campo": "griddate", "orden": "desc"}
            if page > 1:
                params["Page"] = page
            found = cards(self.http.get(search_url(query.term), params=params).text)
            new = [(i, h) for i, h in found if i not in seen]
            if not new:
                return
            for job_id, card in new:
                seen.add(job_id)
                yield RawJob(SOURCE, job_id, {"html": card})

    def extract(self, payload: dict[str, Any]) -> Extracted:
        return extract(payload)


def detail_url(source_job_id: str, payload: dict[str, Any]) -> str | None:
    href = re.search(r'data-href="([^"]+)"', payload.get("html") or "")
    return BASE + href.group(1) if href else None


def parse_detail(page: str) -> dict[str, Any]:
    panel = _PANEL.search(page)
    if not panel:
        raise ValueError("página sem o painel da vaga")
    body = panel.group(1)
    first_p = body.find("<p")                  # antes do 1º parágrafo só vêm os quadros de adequação e inscritos
    texto = _txt(body[first_p:] if first_p >= 0 else body)
    mode = _MODE.search(page)
    return {"texto": texto, "modalidade": _txt(mode.group(1)) if mode else None}


def extract(payload: dict[str, Any]) -> Extracted:
    card = payload.get("html") or ""
    det = payload.get("detalhe") or {}
    href = re.search(r'data-href="([^"]+)"', card)
    title = re.search(r'js_vacancyTitle">(.*?)</h2>', card, re.S)
    company = re.search(r'<div class="text-body">(.*?)</div>\s*</div>', card, re.S)
    local = re.search(r'<div class="mb-8">(.*?)<span hidden', card, re.S)
    snippet = re.findall(r'<div class="text-medium">(.*?)</div>', card, re.S)
    date = re.search(r'js_date" data-value="(\d{4})/(\d{2})/(\d{2}) (\d{2}):(\d{2}):(\d{2})"', card)
    title_t = _txt(title.group(1)) if title else None
    local_t = _txt(local.group(1)) if local else None
    city = uf = None
    if local_t and " - " in local_t:
        city, uf = (p.strip() for p in local_t.rsplit(" - ", 1))
    salary = _icon(card, "money")
    snippet_t = _txt(snippet[-1]) if snippet else None
    rules = " ".join(p for p in (title_t, f"Salário: {salary}" if salary else None, snippet_t, det.get("texto")) if p)
    published = datetime(*map(int, date.groups()), tzinfo=BRT) if date else None
    return Extracted(
        title=title_t, company=_company(company.group(1)) if company else None, city=city, state_name=None,
        state_uf=uf, location_text=local_t, work_mode_hint=_icon(card, "buildings") or det.get("modalidade"), contract_hint=None,
        salary_min_num=None, salary_max_num=None, salary_period_hint=None, salary_is_predicted=False,
        source_category=None, snippet=make_snippet(snippet_t), text_for_rules=rules,
        url=BASE + href.group(1) if href else None, published_at=published, relative_date_text=None,
        date_precision="exata",
    )


def factory(src: SourceConfig, collect: CollectConfig) -> InfoJobsCollector:
    return InfoJobsCollector(SourceHttp(SOURCE, src.interval_s, collect.timeout_s, collect.retry_after_max_s))
