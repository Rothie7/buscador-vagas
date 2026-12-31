"""Leitura de config/buscas.yaml (DOC-03 §10; SP-01 §2)."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import yaml

from collector.models import SCOPES, SearchQuery

CONFIG_DIR = Path(__file__).resolve().parent.parent / "config"


@dataclass(frozen=True)
class SourceConfig:
    name: str
    enabled: bool = False
    interval_s: float = 1.0
    every_days: int = 1
    max_pages: int = 5
    stop_on_known: bool = True
    scopes: tuple[str, ...] = SCOPES
    detail_max: int = 0             # SP-02 §4.2: páginas de vaga abertas por rodada (AD-32)


@dataclass(frozen=True)
class CollectConfig:
    stop_after_known: int = 20
    timeout_s: float = 30.0
    retry_after_max_s: float = 60.0


@dataclass(frozen=True)
class RetentionConfig:
    days: int = 15                  # DOC-05 §4: dias sem a fonte mostrar a vaga (AD-34)
    runs_days: int = 180


MIN_RETENTION_DAYS = 7              # o período padrão do site (SP-05 §4.1): a limpeza nunca o alcança


@dataclass(frozen=True)
class SearchConfig:
    terms: tuple[tuple[str, str], ...]          # (termo, área), na ordem do catálogo
    sources: dict[str, SourceConfig]            # na ordem do arquivo
    collect: CollectConfig
    retention: RetentionConfig = RetentionConfig()

    def queries(self, source: SourceConfig) -> list[SearchQuery]:
        """Uma busca por termo e escopo, termo por fora (CQ-SP01-03)."""
        return [
            SearchQuery(term=term, area=area, scope=scope, max_pages=source.max_pages)
            for term, area in self.terms
            for scope in source.scopes
        ]


class ConfigError(ValueError):
    pass


def _terms(areas: dict) -> tuple[tuple[str, str], ...]:
    """Termo repetido em duas áreas fica só na primeira em que aparece (P1)."""
    seen: set[str] = set()
    out = []
    for area, terms in areas.items():
        for term in terms or []:
            term = str(term).strip()
            if term and term not in seen:
                seen.add(term)
                out.append((term, str(area)))
    return tuple(out)


def _source(name: str, raw: dict) -> SourceConfig:
    if "parar_por_conhecidas" not in raw:
        # sem padrão: depende de a fonte ordenar por data (SP-02 CQ-SP02-01)
        raise ConfigError(f"buscas.yaml: fonte {name} sem 'parar_por_conhecidas'")
    scopes = tuple(raw.get("escopos", SCOPES))
    bad = [s for s in scopes if s not in SCOPES]
    if bad or not scopes:
        raise ConfigError(f"buscas.yaml: fonte {name} com escopo inválido {bad or scopes}")
    every = int(raw.get("a_cada_dias", 1))
    pages = int(raw.get("max_paginas", 5))
    if every < 1 or pages < 1:
        raise ConfigError(f"buscas.yaml: fonte {name}: a_cada_dias e max_paginas devem ser >= 1")
    return SourceConfig(
        name=name,
        enabled=bool(raw.get("ligada", False)),
        interval_s=float(raw.get("intervalo_s", 1.0)),
        every_days=every,
        max_pages=pages,
        stop_on_known=bool(raw["parar_por_conhecidas"]),
        scopes=scopes,
        detail_max=int(raw.get("detalhes_max", 0)),
    )


def load_search_config(path: Path = CONFIG_DIR / "buscas.yaml") -> SearchConfig:
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    terms = _terms(data.get("areas") or {})
    if not terms:
        raise ConfigError("buscas.yaml: 'areas' sem nenhum termo")
    sources = {name: _source(name, raw or {}) for name, raw in (data.get("fontes") or {}).items()}
    c = data.get("coleta") or {}
    collect = CollectConfig(
        stop_after_known=int(c.get("parar_apos_conhecidas", 20)),
        timeout_s=float(c.get("timeout_s", 30)),
        retry_after_max_s=float(c.get("retry_after_max_s", 60)),
    )
    r = data.get("retencao") or {}
    retention = RetentionConfig(int(r.get("dias", 15)), int(r.get("passagens_dias", 180)))
    if min(retention.days, retention.runs_days) < MIN_RETENTION_DAYS:
        raise ConfigError(f"buscas.yaml: retencao com menos de {MIN_RETENTION_DAYS} dias")
    return SearchConfig(terms=terms, sources=sources, collect=collect, retention=retention)
