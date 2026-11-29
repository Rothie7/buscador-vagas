"""Contrato comum das fontes (SP-01 §3)."""
from __future__ import annotations

from dataclasses import dataclass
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


class Collector(Protocol):
    source: str

    def collect(self, query: SearchQuery) -> Iterator[RawJob]:
        """Gerador: as vagas na ordem da fonte, página a página (CQ-SP01-01), no máximo
        query.max_pages páginas (CQ-SP01-02). A página seguinte só é pedida depois de a
        passagem consumir a última vaga da página atual."""
        ...

    def extract(self, payload: dict[str, Any]) -> Any:
        """Os campos para a normalização (SP-02 §4); entra com as fontes, na onda 2."""
        ...
