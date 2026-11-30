"""Os dicionários de config/ (DOC-03 §10), carregados uma vez por rodada (CQ-SP03-03)."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import yaml

from collector.normalize.text import norm

CONFIG_DIR = Path(__file__).resolve().parents[2] / "config"


@dataclass(frozen=True)
class Area:
    name: str
    keywords: tuple[str, ...]        # já normalizadas
    source_categories: tuple[str, ...]


@dataclass(frozen=True)
class Role:
    canonical: str
    area: str | None
    synonyms: tuple[str, ...]        # já normalizados


@dataclass(frozen=True)
class Dicts:
    areas: tuple[Area, ...]
    roles: tuple[Role, ...]
    work_mode_map: dict[str, dict[str, str]]     # fonte -> valor da fonte -> work_mode
    contract_map: dict[str, dict[str, str]]      # fonte -> valor da fonte -> contract_type
    talent_pool: dict[str, frozenset[str]]       # fonte -> valores que marcam banco de talentos (EF-11)
    rj_cities: dict[str, tuple[str, str]]        # norm(município) -> (nome IBGE, região)
    other_cities: frozenset[str]                 # norm(município) das outras 26 UFs
    states: dict[str, str]                       # norm(nome do estado) -> UF
    region_names: frozenset[str]

    @property
    def area_names(self) -> tuple[str, ...]:
        return tuple(a.name for a in self.areas)


def _load(path: Path):
    return yaml.safe_load(path.read_text(encoding="utf-8")) or {}


def load_dicts(directory: Path = CONFIG_DIR) -> Dicts:
    areas = tuple(
        Area(a["nome"], tuple(norm(k) for k in a.get("palavras_chave") or []),
             tuple(a.get("categorias_fonte") or []))
        for a in _load(directory / "areas.yaml")["areas"]
    )
    names = {a.name for a in areas}
    roles = []
    for r in _load(directory / "cargos.yaml").get("cargos") or []:
        if r.get("area") is not None and r["area"] not in names:
            raise ValueError(f"cargos.yaml: área desconhecida {r['area']!r} em {r['canonico']!r}")
        syn = {norm(s) for s in (r.get("sinonimos") or [])} | {norm(r["canonico"])}
        roles.append(Role(r["canonico"], r.get("area"), tuple(sorted(syn))))
    words = _load(directory / "palavras.yaml")
    regions = _load(directory / "regioes-rj.yaml")["regioes"]
    rj = {norm(m): (m, reg["nome"]) for reg in regions for m in reg["municipios"]}
    others = frozenset(norm(m) for ms in _load(directory / "municipios-br.yaml").values() for m in ms)
    states = {norm(k): v for k, v in _load(directory / "estados.yaml").items()}
    return Dicts(
        areas=areas,
        roles=tuple(roles),
        work_mode_map={k: dict(v or {}) for k, v in (words.get("modalidade") or {}).items()},
        contract_map={k: dict(v or {}) for k, v in (words.get("contrato") or {}).items()},
        talent_pool={k: frozenset(v or []) for k, v in (words.get("banco_de_talentos") or {}).items()},
        rj_cities=rj,
        other_cities=others,
        states=states,
        region_names=frozenset(reg["nome"] for reg in regions),
    )
