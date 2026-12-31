"""A rodada de coleta: a passagem de cada fonte, em sequência, cada uma isolada (SP-01 §4).

Uso: python -m collector.run [--batch <id>] [--fonte <nome> | --fonte-de-teste]
Sem --batch: GITHUB_RUN_ID no Actions, ou "local-" e um UUID na máquina (DOC-03 §4).
"""
from __future__ import annotations

import argparse
import logging
import os
import sys
import traceback
import uuid
from dataclasses import dataclass, field
from typing import Callable, Mapping

from collector.config import CollectConfig, SearchConfig, SourceConfig, load_search_config
from collector.http import SourceBlocked
from collector.models import Collector
from collector.store import Store, StoreError

log = logging.getLogger("collector")

Factory = Callable[[SourceConfig, CollectConfig], Collector]


@dataclass
class Tally:
    read: int = 0
    new: int = 0
    failed: int = 0
    errors: list[str] = field(default_factory=list)


def should_skip(src: SourceConfig, hours_since_last_ok: float | None) -> bool:
    """CQ-SP01-09: com a_cada_dias = N > 1, roda se a última passagem ok começou há pelo
    menos (N - 1) * 24 + 12 horas, ou se não houve passagem ok."""
    if src.every_days <= 1 or hours_since_last_ok is None:
        return False
    return hours_since_last_ok < (src.every_days - 1) * 24 + 12


def _run_queries(collector: Collector, src: SourceConfig, config: SearchConfig, store: Store, run, t: Tally) -> str:
    """P4 e P5. Devolve o status da passagem. StoreError sobe (CQ-SP01-08)."""
    queries = config.queries(src)
    k = config.collect.stop_after_known
    for q in queries:
        known_in_a_row = 0
        try:
            for raw in collector.collect(q):
                t.read += 1
                result = store.save_raw(raw, q.area, q.scope, run)
                if result == "nova":
                    t.new += 1
                    known_in_a_row = 0
                elif result == "conhecida":
                    known_in_a_row += 1
                    if src.stop_on_known and known_in_a_row >= k:
                        break  # P5: para de consumir esta busca
                # "desta_passagem": nem nova nem conhecida, não mexe na contagem (SP-01 §4.2)
        except StoreError:
            raise
        except SourceBlocked as exc:  # CQ-SP01-07: as buscas seguintes não rodam
            t.errors.append(f"{q.term} [{q.scope}]: {exc}")
            return "bloqueado"
        except Exception as exc:  # CQ-SP01-05: erro encerra só esta busca
            t.failed += 1
            t.errors.append(f"{q.term} [{q.scope}]: {type(exc).__name__}: {exc}")
    return "erro" if queries and t.failed == len(queries) else "ok"  # CQ-SP01-06


def run_source(
    src: SourceConfig, config: SearchConfig, store: Store, factories: Mapping[str, Factory], batch_id: str
) -> int:
    """A passagem de uma fonte (P1 a P6). Devolve o código de saída dela."""
    name = src.name
    if not src.enabled:
        return 0  # P2: sem linha
    factory = factories.get(name)
    if factory is None:  # CQ-SP01-10
        store.record_closed_run(name, batch_id, "erro", "sem coletor")
        log.error("%s: sem coletor", name)
        return 1
    if should_skip(src, store.hours_since_last_ok(name)):
        store.record_closed_run(name, batch_id, "pulada", None)
        log.info("%s: pulada (a_cada_dias = %s)", name, src.every_days)
        return 0

    run = store.start_run(name, batch_id)  # P3: o início da passagem vem do banco
    t = Tally()
    try:
        collector = factory(src, config.collect)
        status = _run_queries(collector, src, config, store, run, t)
    except StoreError:
        raise
    except Exception:  # CQ-SP01-15: exceção fora das buscas fecha a linha com erro
        status = "erro"
        t.errors.append(traceback.format_exc(limit=5))
    store.finish_run(run, t.read, t.new, t.failed, status, "\n".join(t.errors) or None)  # P6
    log.info("%s: %s lidas, %s novas, %s buscas com erro, %s", name, t.read, t.new, t.failed, status)
    return 1 if status in ("erro", "bloqueado") else 0


def run_all(
    config: SearchConfig, store: Store, factories: Mapping[str, Factory], batch_id: str, only: str | None = None,
    reserve_hours: float | None = None,
) -> int:
    """Sem `only`, todas as fontes de buscas.yaml, na ordem do arquivo. Saída 1 se alguma passagem deu 1.
    Com `reserve_hours`, só as fontes sem passagem ok nesse tempo (CQ-07-03)."""
    if only is not None and only not in config.sources:
        log.error("fonte %s não está em config/buscas.yaml", only)
        return 1
    code = 0
    for name, src in config.sources.items():
        if only is not None and name != only:
            continue
        try:
            if reserve_hours is not None and src.enabled and ja_buscou(src, store, reserve_hours):
                log.info("%s: já teve busca ok, este horário de reserva não a repete", name)
                continue
            code = max(code, run_source(src, config, store, factories, batch_id))
        except StoreError as exc:  # CQ-SP01-08: a linha fica 'rodando' e a saúde a mostra como erro
            log.error("%s: falha do banco: %s", name, exc)
            code = 1
        except Exception:  # CQ-SP01-15: nada de uma passagem impede as seguintes
            log.error("%s: exceção fora da passagem\n%s", name, traceback.format_exc(limit=5))
            code = 1
    return code


def ja_buscou(src: SourceConfig, store: Store, horas: float) -> bool:
    """CQ-07-03: no horário de reserva, a fonte com passagem ok nas últimas `horas` não roda de novo, e a que
    falhou ou foi bloqueada roda. Fora do dia dela (a_cada_dias), também não."""
    h = store.hours_since_last_ok(src.name)
    return h is not None and (h < horas or should_skip(src, h))


def default_batch_id(environ: Mapping[str, str] = os.environ) -> str:
    return environ.get("GITHUB_RUN_ID") or f"local-{uuid.uuid4()}"


def main(argv: list[str] | None = None) -> int:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    parser = argparse.ArgumentParser(prog="python -m collector.run")
    parser.add_argument("--batch", default=None)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--fonte", default=None)
    group.add_argument("--fonte-de-teste", action="store_true",
                       help="só a fonte de teste, com 3 vagas fixas e sem rede (DOC-08 §2)")
    parser.add_argument("--pular-se-buscou-em", type=float, default=None, metavar="HORAS",
                        help="só as fontes sem passagem ok nas últimas HORAS (horários de reserva, CQ-07-03)")
    args = parser.parse_args(argv)

    from collector.env import MissingDatabaseUrl
    from collector.sources import FACTORIES
    from collector.store import PostgresStore

    try:
        store = PostgresStore()
    except MissingDatabaseUrl as exc:  # CQ-SP01-11
        print(exc, file=sys.stderr)
        return 1
    except StoreError as exc:
        print(f"falha ao conectar no banco: {exc}", file=sys.stderr)
        return 1
    batch_id = args.batch or default_batch_id()
    config = load_search_config()
    if args.fonte_de_teste:
        from dataclasses import replace

        from collector.sources import teste

        config = replace(config, sources={"teste": teste.SOURCE_CONFIG})
    return run_all(config, store, FACTORIES, batch_id, args.fonte, args.pular_se_buscou_em)


if __name__ == "__main__":
    sys.exit(main())
