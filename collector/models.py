"""Contrato comum das fontes (SP-01 §3)."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import Any, Iterator, Protocol

SCOPES = ("rj", "remoto_br")


@dataclass(frozen=True)
class SearchQuery:
    term: str          # termo de busca
    area: str          # área do catálogo a que o termo pertence
    scope: str         # 'rj' ou 'remoto_br'
    max_pages: int     # teto de páginas desta busca


@dataclass
class RawJob:
    """O que a fonte entregou sobre uma vaga, sem interpretar (CQ-03-03).

    Não leva hora: toda data gravada vem do relógio do banco (CQ-03-04).
    """

    source: str
    source_job_id: str
    payload: dict[str, Any]


@dataclass(frozen=True)
class Extracted:
    """O que o extract de cada fonte lê do payload para a normalização (SP-02 §4)."""

    title: str | None
    company: str | None
    city: str | None
    state_name: str | None
    state_uf: str | None
    location_text: str | None
    work_mode_hint: str | None
    contract_hint: str | None
    salary_min_num: Decimal | None
    salary_max_num: Decimal | None
    salary_period_hint: str | None
    salary_is_predicted: bool
    source_category: str | None
    snippet: str | None
    text_for_rules: str
    url: str | None
    published_at: datetime | None
    relative_date_text: str | None
    date_precision: str


class Collector(Protocol):
    source: str

    def collect(self, query: SearchQuery) -> Iterator[RawJob]:
        """Gerador: as vagas na ordem da fonte, página a página (CQ-SP01-01), no máximo
        query.max_pages páginas (CQ-SP01-02). A página seguinte só é pedida depois de a
        passagem consumir a última vaga da página atual."""
        ...

    def extract(self, payload: dict[str, Any]) -> Extracted:
        """Os campos para a normalização (SP-02 §4), lidos só do payload."""
        ...
