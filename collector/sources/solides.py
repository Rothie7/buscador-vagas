"""Fonte Sólides (SP-02 §3 e §4.1; EF-12): o portal vagas.solides.com.br, que traz a lista na página."""
from __future__ import annotations

import json
import re
import unicodedata
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from typing import Any, Iterator

from collector.config import CollectConfig, SourceConfig
from collector.http import SourceHttp
from collector.models import Extracted, RawJob, SearchQuery

SOURCE = "solides"
BASE = "https://vagas.solides.com.br"
REMOTO_POR_FILTRO = False          # só o escopo rj
BRT = timezone(timedelta(hours=-3))
_PUSH = re.compile(r'self\.__next_f\.push\(\[1,"((?:[^"\\]|\\.)*)"\]\)', re.S)


def slug(term: str) -> str:
    s = "".join(ch for ch in unicodedata.normalize("NFKD", term.lower()) if not unicodedata.combining(ch))
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")


def initial_data(page_html: str) -> dict:
    """O objeto initialData do payload da página: {totalPages, currentPage, count, data: [...]}."""
    raw = "".join(json.loads('"' + ch + '"') for ch in _PUSH.findall(page_html))
    i = raw.find('"initialData":{"totalPages"')
    if i < 0:
        return {"data": [], "totalPages": 0}
    obj, _ = json.JSONDecoder().raw_decode(raw, raw.find("{", i))
    return obj


class SolidesCollector:
    source = SOURCE

    def __init__(self, http: SourceHttp) -> None:
        self.http = http

    def collect(self, query: SearchQuery) -> Iterator[RawJob]:
        if query.scope != "rj":
            return
        url = f"{BASE}/vagas/{slug(query.term)}/RJ"
        for page in range(1, query.max_pages + 1):
            data = initial_data(self.http.get(url, params={"page": page} if page > 1 else None).text)
            for job in data.get("data") or []:
                if job.get("id") is not None:
                    yield RawJob(SOURCE, str(job["id"]), job)
            if page >= (data.get("totalPages") or 0):
                return

    def extract(self, payload: dict[str, Any]) -> Extracted:
        return extract(payload)


def _money(v: Any) -> Decimal | None:
    try:
        d = Decimal(str(v))
    except Exception:
        return None
    return d if d > 0 else None


def job_url(p: dict[str, Any]) -> str | None:
    """O redirectLink vem sem o domínio («https://empresa./vacancies/1»); o link que abre a vaga é este."""
    if p.get("id") is None:
        return None
    sub = (p.get("slug") or "").strip()
    return f"https://{sub}.vagas.solides.com.br/vaga/{p['id']}" if sub else f"{BASE}/vaga/{p['id']}"


def extract(payload: dict[str, Any]) -> Extracted:
    p = payload
    title = (p.get("title") or "").strip() or None
    mode = "remoto" if p.get("homeOffice") else p.get("jobType")
    contracts = p.get("recruitmentContractType") or []
    sal = p.get("salary") or {}
    lo, hi = _money(sal.get("initialRange")), _money(sal.get("finalRange"))
    city = (p.get("city") or {}).get("name")
    uf = (p.get("state") or {}).get("code")
    created = p.get("createdAt")
    published = None
    if created:
        try:
            published = datetime.fromisoformat(created).replace(hour=12, tzinfo=BRT)
        except ValueError:
            published = None
    return Extracted(
        title=title, company=(p.get("companyName") or "").strip() or None, city=city, state_name=None,
        state_uf=uf, location_text=" - ".join(x for x in (city, uf) if x) or None, work_mode_hint=mode,
        contract_hint=contracts[0].get("name") if contracts else None, salary_min_num=lo, salary_max_num=hi,
        salary_period_hint=None, salary_is_predicted=False, source_category=None, snippet=None,
        text_for_rules=title or "", url=job_url(p), published_at=published,
        relative_date_text=None, date_precision="exata",
    )


def factory(src: SourceConfig, collect: CollectConfig) -> SolidesCollector:
    return SolidesCollector(SourceHttp(SOURCE, src.interval_s, collect.timeout_s, collect.retry_after_max_s))
