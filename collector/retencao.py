"""python -m collector.retencao [--simular]: a limpeza das vagas antigas (DOC-05 §4; AD-34).

Roda no fim da rodada, depois do passo normalizar. A idade conta pela última vez em que a fonte mostrou a
vaga (last_seen_at), e não pela publicação: vaga velha que a fonte ainda mostra fica.
"""
from __future__ import annotations

import argparse
import logging
import sys
from dataclasses import dataclass

from collector.config import RetentionConfig, load_search_config

log = logging.getLogger("retencao")

# CQ-05-07: a bruta ligada só sai junto com todas as outras da mesma vaga; assim a vaga nunca fica montada
# de uma bruta que já não existe.
RAW_SQL = """
    delete from raw_jobs r
     where r.last_seen_at < clock_timestamp() - make_interval(days => %(dias)s)
       and (r.job_id is null or not exists (
            select 1 from raw_jobs o
             where o.job_id = r.job_id
               and o.last_seen_at >= clock_timestamp() - make_interval(days => %(dias)s)))
"""
JOBS_SQL = "delete from jobs j where not exists (select 1 from raw_jobs r where r.job_id = j.id)"
RUNS_SQL = "delete from collector_runs where started_at < clock_timestamp() - make_interval(days => %(passagens)s)"


@dataclass(frozen=True)
class Cleaned:
    raw: int
    jobs: int
    runs: int


def clean(conn, cfg: RetentionConfig) -> Cleaned:
    """As três limpezas na transação de quem chama; quem chama confirma ou desfaz."""
    p = {"dias": cfg.days, "passagens": cfg.runs_days}
    raw = conn.execute(RAW_SQL, p).rowcount
    jobs = conn.execute(JOBS_SQL).rowcount
    runs = conn.execute(RUNS_SQL, p).rowcount
    return Cleaned(raw, jobs, runs)


def main(argv: list[str] | None = None) -> int:
    import psycopg

    from collector.env import database_url
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    parser = argparse.ArgumentParser(prog="python -m collector.retencao")
    parser.add_argument("--simular", action="store_true", help="conta o que sairia e desfaz")
    args = parser.parse_args(argv)
    cfg = load_search_config().retention
    with psycopg.connect(database_url()) as conn:
        r = clean(conn, cfg)
        if args.simular:
            conn.rollback()
    log.info("limpeza%s: %s brutas e %s vagas não vistas há %s dias, %s passagens com mais de %s dias",
             " (simulada, nada apagado)" if args.simular else "", r.raw, r.jobs, cfg.days, r.runs, cfg.runs_days)
    return 0


if __name__ == "__main__":
    sys.exit(main())
