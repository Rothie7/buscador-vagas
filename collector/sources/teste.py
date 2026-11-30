"""Fonte de teste da onda 1 (DOC-08 §2): 3 vagas fixas, sem rede.

Não está em config/buscas.yaml: só roda com `python -m collector.run --fonte-de-teste`,
que o workflow `coletar` chama quando a entrada `fonte_de_teste` do disparo manual é marcada.
Depois do aceite da onda 1, as linhas dela são apagadas.
"""
from __future__ import annotations

from typing import Any, Iterator

from collector.config import CollectConfig, SourceConfig
from collector.models import Extracted, RawJob, SearchQuery

REMOTO_POR_FILTRO = False

VAGAS = [
    {"id": "teste-1", "titulo": "Assistente Administrativo", "cidade": "Rio de Janeiro"},
    {"id": "teste-2", "titulo": "Analista de Marketing", "cidade": "Niterói"},
    {"id": "teste-3", "titulo": "Recepcionista", "cidade": "Duque de Caxias"},
]

SOURCE_CONFIG = SourceConfig("teste", enabled=True, max_pages=1, stop_on_known=False, scopes=("rj",))


class TesteCollector:
    source = "teste"

    def collect(self, query: SearchQuery) -> Iterator[RawJob]:
        for vaga in VAGAS:
            yield RawJob(self.source, vaga["id"], dict(vaga))

    def extract(self, payload: dict[str, Any]) -> Extracted:
        return extract(payload)


def extract(payload: dict[str, Any]) -> Extracted:
    return Extracted(
        title=payload.get("titulo"), company="Empresa de Teste", city=payload.get("cidade"),
        state_name="Rio de Janeiro", state_uf=None, location_text=payload.get("cidade"),
        work_mode_hint=None, contract_hint=None, salary_min_num=None, salary_max_num=None,
        salary_period_hint=None, salary_is_predicted=False, source_category=None, snippet=None,
        text_for_rules=payload.get("titulo") or "", url=f"https://exemplo.invalid/teste/{payload.get('id')}",
        published_at=None, relative_date_text=None, date_precision="primeira_vez_vista",
    )


def factory(src: SourceConfig, collect: CollectConfig) -> TesteCollector:
    return TesteCollector()
