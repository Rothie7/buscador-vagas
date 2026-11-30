"""NormRepo no Postgres: as leituras e escritas do passo normalizar (SP-03 §2; SP-04)."""
from __future__ import annotations

from collector.dedup import JOB_FIELDS
from collector.normalize.run import RawRow

RAW_COLS = "id, source, payload, search_area, search_scope::text, first_seen_at, last_seen_at, job_id"


class PostgresNormRepo:
    def __init__(self, url: str | None = None, conn=None, autocommit_each_row: bool = True) -> None:
        import psycopg

        if conn is None:
            from collector.env import database_url

            conn = psycopg.connect(url or database_url())
        self.conn = conn
        self._commit = autocommit_each_row

    def _rows(self, sql: str, params=()) -> list[RawRow]:
        return [RawRow(*r) for r in self.conn.execute(sql, params).fetchall()]

    def pending(self, all_rows: bool, only_ids: list[int] | None = None) -> list[RawRow]:
        where = [] if all_rows else ["(normalized_at is null or normalized_at < last_seen_at)"]
        params: list = []
        if only_ids is not None:
            where.append("id = any(%s)")
            params.append(only_ids)
        clause = f"where {' and '.join(where)}" if where else ""
        return self._rows(f"select {RAW_COLS} from raw_jobs {clause} order by id", params)

    def candidates(self, key: str, source: str, days: int) -> list[tuple[int, str]]:
        return [tuple(r) for r in self.conn.execute(
            """
            select j.id, j.title from jobs j
             where j.dedup_key = %s
               and j.first_seen_at >= clock_timestamp() - make_interval(days => %s)
               and not exists (select 1 from raw_jobs r where r.job_id = j.id and r.source = %s)
             order by j.id
            """, (key, days, source)).fetchall()]

    def linked(self, job_id: int) -> list[RawRow]:
        return self._rows(f"select {RAW_COLS} from raw_jobs where job_id = %s order by id", (job_id,))

    def insert_job(self, fields: dict) -> int:
        cols = list(JOB_FIELDS)
        sql = f"insert into jobs ({', '.join(cols)}) values ({', '.join(['%s'] * len(cols))}) returning id"
        return int(self.conn.execute(sql, [fields[c] for c in cols]).fetchone()[0])

    def update_job(self, job_id: int, fields: dict) -> None:
        cols = list(JOB_FIELDS)
        sets = ", ".join(f"{c} = %s" for c in cols)
        self.conn.execute(f"update jobs set {sets}, updated_at = clock_timestamp() where id = %s",
                          [fields[c] for c in cols] + [job_id])

    def delete_job(self, job_id: int) -> None:
        self.conn.execute("delete from jobs where id = %s", (job_id,))

    def mark(self, raw_id: int, job_id: int | None, discard_reason: str | None) -> None:
        self.conn.execute(
            "update raw_jobs set job_id = %s, discard_reason = %s, normalized_at = clock_timestamp() where id = %s",
            (job_id, discard_reason, raw_id))

    def commit(self) -> None:
        if self._commit:
            self.conn.commit()
