"""O passo `normalizar` da rodada (SP-03 §2 e SP-04 §2): cada vaga bruta pendente vira vaga ou descarte,
e a vaga é recalculada de todas as suas brutas. Só aqui se escreve em `jobs` (CQ-SP04-05).

Em lotes: lê de uma vez o que o lote precisa, decide em memória na ordem das brutas (D1 a D9, as mesmas
regras de antes) e grava o lote numa transação. Uma falha no meio não desfaz os lotes anteriores.

Uso: python -m collector.normalize     (as pendentes)
     python -m collector.reprocess     (todas)
"""
from __future__ import annotations

import logging
import sys
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Callable, Mapping, Protocol

from collector.dedup import JOB_FIELDS, WINDOW_DAYS, Linked, dedup_key, merge, pick_candidate
from collector.models import Extracted
from collector.normalize.dicts import Dicts, load_dicts
from collector.normalize.pipeline import Discard, Normalized, normalize_raw

log = logging.getLogger("collector.normalize")

# fonte -> (extract do payload, REMOTO_POR_FILTRO)
Extractors = Mapping[str, tuple[Callable[[dict], Extracted], bool]]
CHUNK = 500
NEW = 10**12        # referência provisória de vaga nova no lote: sempre maior que um id real (D6 prefere o menor)


@dataclass(frozen=True)
class RawRow:
    id: int
    source: str
    payload: dict[str, Any]
    search_area: str
    search_scope: str
    first_seen_at: datetime
    last_seen_at: datetime
    job_id: int | None


@dataclass(frozen=True)
class RecentJob:
    id: int
    dedup_key: str
    title: str
    sources: frozenset[str]      # as fontes das brutas ligadas a ela (D4: sem bruta da mesma fonte)


class NormRepo(Protocol):
    def pending(self, all_rows: bool, only_ids: list[int] | None = None) -> list[RawRow]: ...
    def recent_jobs(self, days: int) -> list[RecentJob]: ...
    def linked_rows(self, job_ids: list[int], exclude_raw_ids: set[int]) -> list[RawRow]: ...
    def apply(self, new_jobs: dict[int, dict], updates: dict[int, dict], deletes: list[int],
              marks: list[tuple[int, int | None, str | None]]) -> None:
        """Grava o lote numa transação: cria as vagas novas (refs provisórias), liga ou descarta as brutas,
        atualiza as vagas recalculadas e apaga as que ficaram sem bruta."""
        ...


@dataclass
class Summary:
    read: int = 0
    linked_new_job: int = 0
    linked_existing: int = 0
    discarded: dict[str, int] = field(default_factory=dict)
    failed: int = 0


def normalize_row(row: RawRow, d: Dicts, extractors: Extractors) -> Normalized | Discard:
    extract, remoto_por_filtro = extractors[row.source]
    return normalize_raw(row.source, extract(row.payload), row.search_area, row.search_scope,
                         row.first_seen_at, row.last_seen_at, d, remoto_por_filtro)


def _chunk(rows: list[RawRow], repo: NormRepo, d: Dicts, extractors: Extractors, s: Summary) -> None:
    norm: dict[int, Normalized | Discard] = {}
    ok: list[RawRow] = []
    for r in rows:
        if r.source not in extractors:
            log.error("bruta %s: fonte %s sem extract; fica pendente", r.id, r.source)
            s.failed += 1
            continue
        norm[r.id] = normalize_row(r, d, extractors)
        ok.append(r)
    if not ok:
        return

    index: dict[str, list[dict]] = defaultdict(list)
    for j in repo.recent_jobs(WINDOW_DAYS):
        index[j.dedup_key].append({"id": j.id, "title": j.title, "sources": set(j.sources)})

    assign: dict[int, int | None] = {}
    affected: set[int] = set()
    novas = 0
    for r in ok:                                                  # na ordem das brutas, como antes
        n = norm[r.id]
        if isinstance(n, Discard):                                # D8
            assign[r.id] = None
            s.discarded[n.reason] = s.discarded.get(n.reason, 0) + 1
            if r.job_id is not None:
                affected.add(r.job_id)
            continue
        if r.job_id is not None:                                  # D1: continua na mesma vaga
            assign[r.id] = r.job_id
            affected.add(r.job_id)
            s.linked_existing += 1
            continue
        key = dedup_key(n)
        ref = None
        if n.company:                                             # D3: sem empresa não procura
            cands = [(j["id"], j["title"]) for j in index[key] if r.source not in j["sources"]]   # D4
            ref = pick_candidate(n.title, cands)                  # D5 e D6
        if ref is None:                                           # D7
            ref = NEW + novas
            novas += 1
            index[key].append({"id": ref, "title": n.title, "sources": {r.source}})
            s.linked_new_job += 1
        else:
            next(j for j in index[key] if j["id"] == ref)["sources"].add(r.source)
            s.linked_existing += 1
        assign[r.id] = ref
        affected.add(ref)

    # D9: cada vaga tocada é recalculada de todas as suas brutas (as do lote e as que já estavam ligadas)
    pending_ids = {r.id for r in ok}
    reais = sorted(j for j in affected if j < NEW)
    items: dict[int, list[Linked]] = defaultdict(list)
    for r in repo.linked_rows(reais, pending_ids):
        n = normalize_row(r, d, extractors) if r.source in extractors else None
        if isinstance(n, Normalized):
            items[r.job_id].append(Linked(r.id, r.source, r.first_seen_at, n))
    for r in ok:
        ref = assign[r.id]
        if ref is not None:
            items[ref].append(Linked(r.id, r.source, r.first_seen_at, norm[r.id]))

    new_jobs = {ref: merge(items[ref]) for ref in sorted(affected) if ref >= NEW}
    updates = {j: merge(items[j]) for j in reais if items[j]}
    deletes = [j for j in reais if not items[j]]
    marks = [(r.id, assign[r.id], norm[r.id].reason if isinstance(norm[r.id], Discard) else None) for r in ok]
    repo.apply(new_jobs, updates, deletes, marks)


def process(repo: NormRepo, d: Dicts, extractors: Extractors, all_rows: bool = False,
            only_ids: list[int] | None = None, chunk: int = CHUNK) -> Summary:
    rows = repo.pending(all_rows, only_ids)
    s = Summary(read=len(rows))
    for i in range(0, len(rows), chunk):
        _chunk(rows[i:i + chunk], repo, d, extractors, s)
    return s


def default_extractors() -> dict[str, tuple[Callable[[dict], Extracted], bool]]:
    from collector.sources import MODULES

    return {name: (m.extract, m.REMOTO_POR_FILTRO) for name, m in MODULES.items()}


def main(all_rows: bool = False) -> int:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    from collector.env import MissingDatabaseUrl
    from collector.normalize.repo import PostgresNormRepo

    try:
        repo = PostgresNormRepo()
    except MissingDatabaseUrl as exc:
        print(exc, file=sys.stderr)
        return 1
    s = process(repo, load_dicts(), default_extractors(), all_rows=all_rows)
    log.info("normalização: %s brutas, %s vagas novas, %s ligadas a vaga existente, descartes %s, %s com falha",
             s.read, s.linked_new_job, s.linked_existing, s.discarded or "{}", s.failed)
    return 1 if s.failed else 0


__all__ = ["JOB_FIELDS", "RawRow", "RecentJob", "NormRepo", "process", "main"]
