"""O passo `normalizar` da rodada (SP-03 §2 e SP-04 §2): cada vaga bruta pendente vira vaga ou descarte,
e a vaga é recalculada de todas as suas brutas. Só aqui se escreve em `jobs` (CQ-SP04-05).

Uso: python -m collector.normalize     (as pendentes)
     python -m collector.reprocess     (todas)
"""
from __future__ import annotations

import logging
import sys
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Callable, Mapping, Protocol

from collector.dedup import JOB_FIELDS, Linked, dedup_key, merge, pick_candidate
from collector.models import Extracted
from collector.normalize.dicts import Dicts, load_dicts
from collector.normalize.pipeline import Discard, Normalized, normalize_raw

log = logging.getLogger("collector.normalize")

# fonte -> (extract do payload, REMOTO_POR_FILTRO)
Extractors = Mapping[str, tuple[Callable[[dict], Extracted], bool]]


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


class NormRepo(Protocol):
    def pending(self, all_rows: bool, only_ids: list[int] | None = None) -> list[RawRow]: ...
    def candidates(self, key: str, source: str, days: int) -> list[tuple[int, str]]: ...
    def linked(self, job_id: int) -> list[RawRow]: ...
    def insert_job(self, fields: dict) -> int: ...
    def update_job(self, job_id: int, fields: dict) -> None: ...
    def delete_job(self, job_id: int) -> None: ...
    def mark(self, raw_id: int, job_id: int | None, discard_reason: str | None) -> None: ...
    def commit(self) -> None: ...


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


def recompute(job_id: int, repo: NormRepo, d: Dicts, extractors: Extractors) -> None:
    """D9: a vaga é recalculada de todas as brutas ligadas; sem nenhuma, é apagada."""
    items = []
    for row in repo.linked(job_id):
        n = normalize_row(row, d, extractors)
        if isinstance(n, Normalized):
            items.append(Linked(row.id, row.source, row.first_seen_at, n))
    if not items:
        repo.delete_job(job_id)
    else:
        repo.update_job(job_id, merge(items))


def process_row(row: RawRow, repo: NormRepo, d: Dicts, extractors: Extractors, s: Summary) -> None:
    n = normalize_row(row, d, extractors)
    if isinstance(n, Discard):                                   # D8
        repo.mark(row.id, None, n.reason)
        s.discarded[n.reason] = s.discarded.get(n.reason, 0) + 1
        if row.job_id is not None:
            recompute(row.job_id, repo, d, extractors)
        return
    if row.job_id is not None:                                   # D1: continua na mesma vaga
        job_id = row.job_id
        s.linked_existing += 1
    else:
        job_id = None
        if n.company:                                            # D3: sem empresa não procura
            job_id = pick_candidate(n.title, repo.candidates(dedup_key(n), row.source, 30))   # D4 a D6
        if job_id is None:                                       # D7
            job_id = repo.insert_job(merge([Linked(row.id, row.source, row.first_seen_at, n)]))
            s.linked_new_job += 1
        else:
            s.linked_existing += 1
    repo.mark(row.id, job_id, None)
    recompute(job_id, repo, d, extractors)                       # D9


def process(repo: NormRepo, d: Dicts, extractors: Extractors, all_rows: bool = False,
            only_ids: list[int] | None = None) -> Summary:
    s = Summary()
    for row in repo.pending(all_rows, only_ids):
        s.read += 1
        if row.source not in extractors:
            log.error("bruta %s: fonte %s sem extract; fica pendente", row.id, row.source)
            s.failed += 1
            continue
        process_row(row, repo, d, extractors, s)
        repo.commit()          # uma bruta por vez: uma falha no meio não desfaz as anteriores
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


__all__ = ["JOB_FIELDS", "RawRow", "NormRepo", "process", "main"]
