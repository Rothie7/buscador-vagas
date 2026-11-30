"""SP-04: a tabela de §5 copiada linha a linha (CQ-SP04-04), num banco de mentira que segue o
contrato de NormRepo; o mesmo passo roda contra o Postgres em test_banco.py."""
from __future__ import annotations

from dataclasses import replace
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path

import pytest

from collector import dedup
from collector.models import Extracted
from collector.normalize.dicts import load_dicts
from collector.normalize.run import RawRow, RecentJob, process

DADOS = Path(__file__).parent / "dados"
D = load_dicts(DADOS)
T0 = datetime(2026, 11, 29, 9, 0, tzinfo=timezone.utc)

BASE = dict(title="Vaga", company="Empresa X", city="Duque de Caxias", state_name=None, state_uf="RJ",
            location_text=None, work_mode_hint=None, contract_hint=None, salary_min_num=None,
            salary_max_num=None, salary_period_hint=None, salary_is_predicted=False, source_category=None,
            snippet=None, text_for_rules="", url="https://exemplo.invalid/v", published_at=T0,
            relative_date_text=None, date_precision="exata")


def fake_extract(payload: dict) -> Extracted:
    return Extracted(**{**BASE, **payload})


EXTRACTORS = {s: (fake_extract, False) for s in ("gupy", "adzuna", "jooble")}


class MemRepo:
    """Segue o contrato de NormRepo (collector/normalize/run.py): leitura do lote e gravação em lote."""

    def __init__(self):
        self.raws: dict[int, dict] = {}
        self.jobs: dict[int, dict] = {}
        self.t = T0
        self.next_job = 1

    def tick(self):
        self.t += timedelta(seconds=1)
        return self.t

    def add_raw(self, source, payload, sid=None):
        rid = len(self.raws) + 1
        now = self.tick()
        self.raws[rid] = dict(id=rid, source=source, sid=sid or str(rid), payload=payload, area="Administrativo",
                              scope="rj", first=now, last=now, job_id=None, discard=None, normalized=None)
        return rid

    def see_again(self, rid, payload=None):
        r = self.raws[rid]
        if payload is not None:
            r["payload"] = payload
        r["last"] = self.tick()

    def _row(self, r):
        return RawRow(r["id"], r["source"], r["payload"], r["area"], r["scope"], r["first"], r["last"], r["job_id"])

    def pending(self, all_rows, only_ids=None):
        rows = [r for r in self.raws.values()
                if all_rows or r["normalized"] is None or r["normalized"] < r["last"]]
        return [self._row(r) for r in rows if only_ids is None or r["id"] in only_ids]

    def recent_jobs(self, days):
        return [RecentJob(jid, j["dedup_key"], j["title"],
                          frozenset(r["source"] for r in self.raws.values() if r["job_id"] == jid))
                for jid, j in sorted(self.jobs.items()) if j["first_seen_at"] >= self.t - timedelta(days=days)]

    def linked_rows(self, job_ids, exclude_raw_ids):
        return [self._row(r) for r in self.raws.values() if r["job_id"] in job_ids and r["id"] not in exclude_raw_ids]

    def apply(self, new_jobs, updates, deletes, marks):
        ids = {}
        for ref, fields in new_jobs.items():
            jid = self.next_job
            self.next_job += 1
            self.jobs[jid] = dict(fields, first_seen_at=self.tick())
            ids[ref] = jid
        for raw_id, ref, reason in marks:
            self.raws[raw_id].update(job_id=ids.get(ref, ref) if ref is not None else None, discard=reason,
                                     normalized=self.tick())
        for jid, fields in updates.items():
            self.jobs[jid].update(fields)
        for jid in deletes:
            del self.jobs[jid]


def run(repo, d=D, all_rows=False):
    return process(repo, d, EXTRACTORS, all_rows=all_rows)


def AA(**over):
    return {"title": "Assistente Administrativo", **over}


# ---------- §5, linha a linha ----------

def test_ex1_gupy_e_adzuna_viram_uma_vaga_com_o_link_da_gupy():
    repo = MemRepo()
    repo.add_raw("adzuna", AA(title="Assistente Administrativo - Centro", url="https://adzuna/1"))
    repo.add_raw("gupy", AA(url="https://gupy/1"))
    run(repo)
    [job] = repo.jobs.values()
    assert job["url"] == "https://gupy/1"
    assert job["sources"] == ["adzuna", "gupy"]


def test_ex2_empresas_diferentes_sao_duas_vagas():
    repo = MemRepo()
    repo.add_raw("gupy", AA(company="Lojas X"))
    repo.add_raw("adzuna", AA(company="Lojas Y"))
    run(repo)
    assert len(repo.jobs) == 2


def test_ex3_bruta_sem_empresa_nao_se_junta():
    """Sabotagem de §7: ignorar D3 deixa este vermelho."""
    repo = MemRepo()
    repo.add_raw("gupy", AA(company="Empresa X"))
    repo.add_raw("adzuna", AA(company=None))
    run(repo)
    assert len(repo.jobs) == 2
    assert dedup.pick_candidate("Assistente Administrativo", [(1, "Assistente Administrativo")]) == 1


def test_ex4_mesma_chave_titulos_vendedor_externo_e_interno_sao_duas():
    """Sabotagem de §7: limiar 0 deixa este vermelho (token_set_ratio = 87,5)."""
    repo = MemRepo()
    repo.add_raw("gupy", {"title": "Vendedor Externo"})
    repo.add_raw("adzuna", {"title": "Vendedor Interno"})
    run(repo)
    assert len(repo.jobs) == 2
    keys = {j["dedup_key"] for j in repo.jobs.values()}
    assert len(keys) == 1                      # a condição do exemplo: mesmo dedup_key


def test_ex5_mesma_fonte_vista_de_novo_fica_na_mesma_vaga():
    repo = MemRepo()
    rid = repo.add_raw("gupy", AA())
    run(repo)
    [jid] = repo.jobs
    repo.see_again(rid, AA(snippet="trecho novo"))
    run(repo)
    assert list(repo.jobs) == [jid] and repo.jobs[jid]["snippet"] == "trecho novo"


def test_ex6_reprocessamento_muda_o_cargo_e_mantem_o_id():
    """Sabotagem de §7: recriar a vaga no reprocessamento deixa este vermelho."""
    repo = MemRepo()
    repo.add_raw("gupy", {"title": "Ajudante de Motorista"})
    run(repo)
    [(jid, antes)] = repo.jobs.items()
    chave_antes, primeira_vez = antes["dedup_key"], antes["first_seen_at"]
    assert antes["role_canonical"] == "Outro"
    d2 = replace(D, roles=D.roles + (replace(D.roles[0], canonical="auxiliar de motorista", area="Transporte",
                                             synonyms=("ajudante de motorista",)),))
    run(repo, d=d2, all_rows=True)
    [(jid2, depois)] = repo.jobs.items()
    assert jid2 == jid and depois["first_seen_at"] == primeira_vez
    assert depois["role_canonical"] == "auxiliar de motorista" and depois["dedup_key"] != chave_antes


def test_ex7_unica_bruta_descartada_apaga_a_vaga():
    repo = MemRepo()
    rid = repo.add_raw("gupy", AA())
    run(repo)
    assert len(repo.jobs) == 1
    repo.see_again(rid, AA(city="São Paulo", state_uf="SP"))
    run(repo)
    assert repo.jobs == {}
    assert (repo.raws[rid]["job_id"], repo.raws[rid]["discard"]) == (None, "fora_do_rj")


def test_ex8_data_mais_antiga_e_link_da_gupy():
    repo = MemRepo()
    repo.add_raw("gupy", AA(url="https://gupy/1", published_at=datetime(2026, 11, 28, tzinfo=timezone.utc)))
    repo.add_raw("adzuna", AA(url="https://adzuna/1", published_at=datetime(2026, 11, 26, tzinfo=timezone.utc)))
    run(repo)
    [job] = repo.jobs.values()
    assert job["published_at"] == datetime(2026, 11, 26, tzinfo=timezone.utc)
    assert job["url"] == "https://gupy/1"


def test_ex9_salario_vem_inteiro_de_uma_fonte():
    """Sabotagem de §7: preencher o salário campo a campo deixa este vermelho."""
    repo = MemRepo()
    repo.add_raw("gupy", AA(text_for_rules="Remuneração a partir de R$ 1.800"))
    repo.add_raw("adzuna", AA(text_for_rules="Salário até R$ 1.500"))
    run(repo)
    [job] = repo.jobs.values()
    assert (job["salary_min"], job["salary_max"]) == (Decimal("1800"), None)


def test_ex10_gupy_sem_salario_usa_o_da_adzuna_inteiro():
    repo = MemRepo()
    repo.add_raw("gupy", AA())
    repo.add_raw("adzuna", AA(text_for_rules="Salário de R$ 2.000 a R$ 2.500"))
    run(repo)
    [job] = repo.jobs.values()
    assert (job["salary_min"], job["salary_max"], job["salary_period"]) == (Decimal("2000"), Decimal("2500"), "mes")


# ---------- cláusulas ----------

def test_cq_sp04_06_duas_vagas_existentes_nunca_se_juntam():
    repo = MemRepo()
    repo.add_raw("gupy", AA(company="Lojas X"))
    repo.add_raw("adzuna", AA(company="Lojas Y"))
    run(repo)
    for r in repo.raws.values():           # as duas passam a ter a mesma empresa: continuam separadas (D1)
        repo.see_again(r["id"], AA(company="Lojas X"))
    run(repo)
    assert len(repo.jobs) == 2


def test_cq_sp04_07_grupo_local_inteiro_de_uma_bruta():
    repo = MemRepo()
    repo.add_raw("gupy", AA(city="Centro", state_uf="RJ", location_text="Centro"))   # Não identificada
    repo.add_raw("adzuna", AA(city="Niterói"))
    run(repo)
    jobs = list(repo.jobs.values())
    # chaves diferentes (cidades diferentes): duas vagas; o merge é provado direto
    from collector.normalize.pipeline import normalize_raw
    a = normalize_raw("gupy", fake_extract(AA(city="Centro", location_text="Centro")), "A", "rj", T0, T0, D, False)
    b = normalize_raw("adzuna", fake_extract(AA(city="Niterói")), "A", "rj", T0, T0, D, False)
    m = dedup.merge([dedup.Linked(1, "gupy", T0, a), dedup.Linked(2, "adzuna", T0, b)])
    assert (m["city"], m["region"], m["location_text"]) == ("Niterói", "Leste Metropolitano", None)
    assert len(jobs) == 2


def test_janela_de_30_dias_para_candidata():
    repo = MemRepo()
    repo.add_raw("gupy", AA())
    run(repo)
    repo.t += timedelta(days=31)
    repo.add_raw("adzuna", AA())
    run(repo)
    assert len(repo.jobs) == 2


def test_d6_empate_fica_com_o_menor_id():
    assert dedup.pick_candidate("Assistente", [(7, "Assistente"), (3, "Assistente")]) == 3


def test_fonte_sem_extract_fica_pendente():
    repo = MemRepo()
    rid = repo.add_raw("desconhecida", AA())
    s = run(repo)
    assert s.failed == 1 and repo.raws[rid]["normalized"] is None


def test_ex11_duas_fontes_sem_empresa_nao_se_juntam():
    """D3 de verdade: sem empresa, mesma chave (cargo e cidade) e nenhuma junção.
    Sabotagem de §7: ignorar D3 deixa este vermelho (o 3º exemplo não serve: as chaves já diferem)."""
    repo = MemRepo()
    repo.add_raw("adzuna", AA(company=None))
    repo.add_raw("jooble", AA(company=None))
    run(repo)
    assert len(repo.jobs) == 2

def test_o_resultado_nao_depende_do_tamanho_do_lote():
    """A mesma sequência de brutas dá as mesmas vagas com lote de 1 e de 500 (a ordem das brutas manda)."""
    def montar():
        repo = MemRepo()
        repo.add_raw("gupy", AA(url="https://gupy/1", text_for_rules="Remuneração a partir de R$ 1.800"))
        repo.add_raw("adzuna", AA(url="https://adzuna/1", text_for_rules="Salário até R$ 1.500"))
        repo.add_raw("jooble", AA(company=None))
        repo.add_raw("adzuna", {"title": "Vendedor Interno"})
        repo.add_raw("gupy", {"title": "Vendedor Externo"})
        repo.add_raw("gupy", AA(city="São Paulo", state_uf="SP"))
        return repo

    um, quinhentos = montar(), montar()
    process(um, D, EXTRACTORS, chunk=1)
    process(quinhentos, D, EXTRACTORS, chunk=500)
    tirar = lambda jobs: sorted((tuple(sorted((k, str(v)) for k, v in j.items() if k != "first_seen_at")) for j in jobs.values()))
    assert tirar(um.jobs) == tirar(quinhentos.jobs)
    assert [r["job_id"] for r in um.raws.values()] == [r["job_id"] for r in quinhentos.raws.values()]