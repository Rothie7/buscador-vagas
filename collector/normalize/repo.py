"""NormRepo no Postgres: as leituras e a gravação em lote do passo normalizar (SP-03 §2; SP-04)."""
from __future__ import annotations

from collector.dedup import JOB_FIELDS
from collector.normalize.run import RawRow, RecentJob

RAW_COLS = "id, source, payload, search_area, search_scope::text, first_seen_at, last_seen_at, job_id"


class PostgresNormRepo:
    def __init__(self, url: str | None = None, conn=None, autocommit_each_row: bool = True) -> None:
        import psycopg

        if conn is None:
            from collector.env import database_url

            conn = psycopg.connect(url or database_url())
        self.conn = conn
        self._commit = autocommit_each_row

    def pending(self, all_rows: bool, only_ids: list[int] | None = None) -> list[RawRow]:
        where = [] if all_rows else ["(normalized_at is null or normalized_at < last_seen_at)"]
        params: list = []
        if only_ids is not None:
            where.append("id = any(%s)")
            params.append(only_ids)
        clause = f"where {' and '.join(where)}" if where else ""
        return [RawRow(*r) for r in self.conn.execute(f"select {RAW_COLS} from raw_jobs {clause} order by id", params)]

    def recent_jobs(self, days: int) -> list[RecentJob]:
        rows = self.conn.execute(
            """
            select j.id, j.dedup_key, j.title,
                   coalesce(array_agg(distinct r.source) filter (where r.source is not null), '{}')
              from jobs j left join raw_jobs r on r.job_id = j.id
             where j.first_seen_at >= clock_timestamp() - make_interval(days => %s)
             group by j.id
            """, (days,)).fetchall()
        return [RecentJob(i, k, t, frozenset(s)) for i, k, t, s in rows]

    def linked_rows(self, job_ids: list[int], exclude_raw_ids: set[int]) -> list[RawRow]:
        if not job_ids:
            return []
        rows = self.conn.execute(
            f"select {RAW_COLS} from raw_jobs where job_id = any(%s) and not (id = any(%s)) order by id",
            (job_ids, list(exclude_raw_ids))).fetchall()
        return [RawRow(*r) for r in rows]

    def apply(self, new_jobs: dict[int, dict], updates: dict[int, dict], deletes: list[int],
              marks: list[tuple[int, int | None, str | None]]) -> None:
        cols = list(JOB_FIELDS)
        ids: dict[int, int] = {}
        with self.conn.transaction():
            with self.conn.cursor() as cur:
                if new_jobs:
                    refs = list(new_jobs)
                    cur.executemany(
                        f"insert into jobs ({', '.join(cols)}) values ({', '.join(['%s'] * len(cols))}) returning id",
                        [[new_jobs[r][c] for c in cols] for r in refs], returning=True)
                    for ref in refs:
                        ids[ref] = int(cur.fetchone()[0])
                        cur.nextset()
                if marks:
                    cur.executemany(
                        "update raw_jobs set job_id = %s, discard_reason = %s, normalized_at = clock_timestamp() where id = %s",
                        [(ids.get(ref, ref) if ref is not None else None, reason, raw_id) for raw_id, ref, reason in marks])
                if updates:
                    sets = ", ".join(f"{c} = %s" for c in cols)
                    cur.executemany(f"update jobs set {sets}, updated_at = clock_timestamp() where id = %s",
                                    [[f[c] for c in cols] + [jid] for jid, f in updates.items()])
                if deletes:
                    cur.execute("delete from jobs where id = any(%s)", (deletes,))
        if self._commit:
            self.conn.commit()
