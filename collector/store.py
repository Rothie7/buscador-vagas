"""Gravação no Postgres (SP-01 §4 e §5). A rodada fala só com a interface Store.

Toda hora gravada vem do relógio do banco (CQ-03-04). Usa clock_timestamp(), e não now(),
porque now() fica parado dentro de uma transação e a vaga gravada nesta passagem
precisa ter first_seen_at depois do início dela (CQ-SP01-04).
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Literal, Protocol

from collector.models import RawJob

SaveResult = Literal["nova", "conhecida", "desta_passagem"]
ERROR_MAX = 4000  # DOC-05: error text check (char_length(error) <= 4000)


class StoreError(Exception):
    """Falha do banco (conexão, escrita): encerra a passagem com 1 (CQ-SP01-08)."""


@dataclass(frozen=True)
class Run:
    id: int
    started_at: datetime


class Store(Protocol):
    def start_run(self, source: str, batch_id: str) -> Run: ...

    def record_closed_run(self, source: str, batch_id: str, status: str, error: str | None) -> None:
        """Linha que nasce já fechada: 'pulada' ou 'erro' de 'sem coletor'."""
        ...

    def hours_since_last_ok(self, source: str) -> float | None: ...

    def hours_since_any_ok(self) -> float | None:
        """Horas desde o início da última passagem ok de qualquer fonte, fora a de teste (CQ-07-03)."""
        ...

    def save_raw(self, job: RawJob, area: str, scope: str, run: Run) -> SaveResult: ...

    def finish_run(self, run: Run, read: int, new: int, failed: int, status: str, error: str | None) -> None: ...


def clip_error(error: str | None) -> str | None:
    if error is None or len(error) <= ERROR_MAX:
        return error
    return error[: ERROR_MAX - 3] + "..."


class PostgresStore:
    def __init__(self, url: str | None = None, conn=None) -> None:
        import psycopg

        self._errors = (psycopg.Error,)
        if conn is not None:
            self.conn = conn
        else:
            from collector.env import database_url

            try:
                self.conn = psycopg.connect(url or database_url(), autocommit=True)
            except psycopg.Error as exc:
                raise StoreError(str(exc)) from exc

    def _exec(self, sql: str, params=()):
        try:
            return self.conn.execute(sql, params)
        except self._errors as exc:
            raise StoreError(str(exc).strip()) from exc

    def start_run(self, source: str, batch_id: str) -> Run:
        rid, started = self._exec(
            "insert into collector_runs (batch_id, source, started_at) values (%s, %s, clock_timestamp()) "
            "returning id, started_at",
            (batch_id, source),
        ).fetchone()
        return Run(int(rid), started)

    def record_closed_run(self, source: str, batch_id: str, status: str, error: str | None) -> None:
        self._exec(
            "insert into collector_runs (batch_id, source, started_at, finished_at, status, error) "
            "values (%s, %s, clock_timestamp(), clock_timestamp(), %s, %s)",
            (batch_id, source, status, clip_error(error)),
        )

    def hours_since_last_ok(self, source: str) -> float | None:
        row = self._exec(
            "select extract(epoch from clock_timestamp() - max(started_at)) / 3600.0 "
            "from collector_runs where source = %s and status = 'ok'",
            (source,),
        ).fetchone()
        return None if row[0] is None else float(row[0])

    def hours_since_any_ok(self) -> float | None:
        row = self._exec(
            "select extract(epoch from clock_timestamp() - max(started_at)) / 3600.0 "
            "from collector_runs where status = 'ok' and source <> 'teste'"
        ).fetchone()
        return None if row[0] is None else float(row[0])

    def save_raw(self, job: RawJob, area: str, scope: str, run: Run) -> SaveResult:
        from psycopg.types.json import Jsonb

        inserted, first_seen = self._exec(
            """
            insert into raw_jobs (source, source_job_id, payload, search_area, search_scope,
                                  first_seen_at, last_seen_at)
            values (%s, %s, %s, %s, %s, clock_timestamp(), clock_timestamp())
            on conflict (source, source_job_id) do update
               set payload = excluded.payload, last_seen_at = clock_timestamp()
            returning (xmax = 0), first_seen_at
            """,
            (job.source, job.source_job_id, Jsonb(job.payload), area, scope),
        ).fetchone()
        if inserted:
            return "nova"
        return "conhecida" if first_seen < run.started_at else "desta_passagem"

    def finish_run(self, run: Run, read: int, new: int, failed: int, status: str, error: str | None) -> None:
        self._exec(
            """
            update collector_runs
               set finished_at = clock_timestamp(), jobs_read = %s, jobs_new = %s,
                   queries_failed = %s, status = %s, error = %s
             where id = %s
            """,
            (read, new, failed, status, clip_error(error), run.id),
        )
