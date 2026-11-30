"""Fonte Gupy (SP-02 §3 e §4): a busca do portal portal.gupy.io (EF-09)."""
from __future__ import annotations

from datetime import datetime
from typing import Any, Iterator

from collector.config import CollectConfig, SourceConfig
from collector.http import SourceHttp
from collector.models import Extracted, RawJob, SearchQuery
from collector.texto import clean_html, make_snippet

SOURCE = "gupy"
URL = "https://portal.gupy.io/api/job-search/jobs"
PAGE_SIZE = 100          # o máximo que a API aceita (200 dá 400)
REMOTO_POR_FILTRO = True  # remoto_br usa workplaceType=remote (SP-02 CQ-SP02-07)
SCOPE_PARAMS = {
    "rj": {"state": "Rio de Janeiro"},
    "remoto_br": {"workplaceType": "remote"},
}


def _blank_to_none(value: Any) -> str | None:
    if value is None:
        return None
    value = str(value).strip()
    return value or None


def _parse_date(value: Any) -> datetime | None:
    if not value:
        return None
    try:
        return datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return None


class GupyCollector:
    source = SOURCE

    def __init__(self, http: SourceHttp) -> None:
        self.http = http

    def collect(self, query: SearchQuery) -> Iterator[RawJob]:
        base = {"jobName": query.term, "limit": PAGE_SIZE, "sortBy": "publishedDate", "sortOrder": "desc"}
        base.update(SCOPE_PARAMS[query.scope])
        for page in range(query.max_pages):
            data = self.http.get(URL, params={**base, "offset": page * PAGE_SIZE}).json()
            jobs = data.get("data") or []
            for job in jobs:
                if job.get("id") is not None:
                    yield RawJob(SOURCE, str(job["id"]), job)
            total = (data.get("pagination") or {}).get("total", 0)
            if len(jobs) < PAGE_SIZE or (page + 1) * PAGE_SIZE >= total:
                return

    def extract(self, payload: dict[str, Any]) -> Extracted:
        city = _blank_to_none(payload.get("city"))
        state = _blank_to_none(payload.get("state"))
        title = _blank_to_none(payload.get("name"))
        description = payload.get("description")
        location = " / ".join(p for p in (city, state) if p) or None
        rules = " ".join(p for p in (title, clean_html(description)) if p)
        return Extracted(
            title=title,
            company=_blank_to_none(payload.get("careerPageName")),
            city=city,
            state_name=state,
            state_uf=None,
            location_text=location,
            work_mode_hint=_blank_to_none(payload.get("workplaceType")),
            contract_hint=_blank_to_none(payload.get("type")),
            salary_min_num=None,
            salary_max_num=None,
            salary_period_hint=None,
            salary_is_predicted=False,
            source_category=None,
            snippet=make_snippet(description),
            text_for_rules=rules,
            url=_blank_to_none(payload.get("jobUrl")),
            published_at=_parse_date(payload.get("publishedDate")),
            relative_date_text=None,
            date_precision="exata",
        )


def factory(src: SourceConfig, collect: CollectConfig) -> GupyCollector:
    return GupyCollector(SourceHttp(SOURCE, src.interval_s, collect.timeout_s, collect.retry_after_max_s))


def extract(payload: dict[str, Any]) -> Extracted:
    """O extract sem cliente HTTP, para a normalização (SP-03 §1)."""
    return GupyCollector(None).extract(payload)
