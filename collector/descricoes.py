"""python -m collector.descricoes: o passo descricoes da rodada (SP-02 §4.2; DOC-07 CQ-07-05; AD-32).

Abre a página de cada vaga bruta ligada das fontes com DETALHE = True, uma vez, e guarda a descrição em
payload.detalhe; ao gravar, normalized_at volta a nulo e o passo normalizar reclassifica a vaga.
"""
from __future__ import annotations

import logging
import sys
from dataclasses import dataclass
from typing import Any, Callable, Mapping, Protocol

from collector.config import SearchConfig, load_search_config
from collector.http import RequestFailed, SourceBlocked, SourceHttp

log = logging.getLogger("descricoes")
TEXT_MAX = 8000


@dataclass
class Pending:
    raw_id: int
    source_job_id: str
    payload: dict[str, Any]


class DetailRepo(Protocol):
    def pending(self, source: str, limit: int) -> list[Pending]: ...
    def save(self, raw_id: int, detalhe: dict[str, Any]) -> None: ...


@dataclass
class Result:
    ok: int = 0
    erros: int = 0
    bloqueada: bool = False


def fetch_source(module: Any, http: Any, repo: DetailRepo, limit: int) -> Result:
    """CQ-SP02-08: cada vaga uma vez (sucesso ou erro gravado); no bloqueio a fonte para."""
    r = Result()
    for p in repo.pending(module.SOURCE, limit):
        try:
            url = module.detail_url(p.source_job_id, p.payload)
            if not url:
                raise RequestFailed("sem endereço da página")
            det = module.parse_detail(http.get(url).text)
            if det.get("texto"):
                det["texto"] = det["texto"][:TEXT_MAX]
            r.ok += 1
        except SourceBlocked as exc:
            log.warning("%s: bloqueada (%s); o resto fica para a próxima rodada", module.SOURCE, exc)
            r.bloqueada = True
            return r
        except Exception as exc:  # 404, página sem o bloco, rede: grava o erro e não abre de novo
            det = {"erro": str(exc)[:200]}
            r.erros += 1
        repo.save(p.raw_id, det)
    return r


class PostgresDetailRepo:
    def __init__(self, conn) -> None:
        self.conn = conn

    def pending(self, source: str, limit: int) -> list[Pending]:
        rows = self.conn.execute(
            "select id, source_job_id, payload from raw_jobs where source = %s and job_id is not null "
            "and not (payload ? 'detalhe') order by first_seen_at desc, id desc limit %s", (source, limit)).fetchall()
        return [Pending(int(a), b, c) for a, b, c in rows]

    def save(self, raw_id: int, detalhe: dict[str, Any]) -> None:
        from psycopg.types.json import Jsonb
        self.conn.execute(
            "update raw_jobs set payload = payload || jsonb_build_object('detalhe', %s::jsonb), normalized_at = null "
            "where id = %s", (Jsonb(detalhe), raw_id))
        self.conn.commit()


def run(config: SearchConfig, repo: DetailRepo, modules: Mapping[str, Any],
        make_http: Callable[[str, float], Any]) -> int:
    for name, src in config.sources.items():
        module = modules.get(name)
        if not src.enabled or src.detail_max < 1 or not getattr(module, "DETALHE", False):
            continue
        r = fetch_source(module, make_http(name, src.interval_s), repo, src.detail_max)
        log.info("%s: %s descrições lidas, %s com erro%s", name, r.ok, r.erros, ", bloqueada" if r.bloqueada else "")
    return 0


def main() -> int:
    import psycopg

    from collector.env import database_url
    from collector.sources import MODULES
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    config = load_search_config()
    with psycopg.connect(database_url()) as conn:
        return run(config, PostgresDetailRepo(conn), MODULES, lambda name, interval: SourceHttp(
            name, interval, config.collect.timeout_s, config.collect.retry_after_max_s))


if __name__ == "__main__":
    sys.exit(main())
