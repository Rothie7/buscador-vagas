"""Integração com o banco: o que o banco garante (DOC-05 §3) e a migração (CQ-05-08).

Roda contra o Supabase da DATABASE_URL, sempre dentro de uma transação desfeita no fim:
nenhum teste deixa linha nem objeto no banco. Sem DATABASE_URL, os testes são pulados
e o pytest diz quantos (nunca contam como aprovados).
"""
from __future__ import annotations

import uuid

import pytest

from collector import migrate
from collector.env import MissingDatabaseUrl, database_url

psycopg = pytest.importorskip("psycopg")

try:
    URL = database_url()
except MissingDatabaseUrl:
    URL = None

pytestmark = [
    pytest.mark.integracao,
    pytest.mark.skipif(URL is None, reason="sem DATABASE_URL"),
]


@pytest.fixture
def conn():
    """Conexão numa transação que é desfeita no fim do teste."""
    c = psycopg.connect(URL)
    # Abre a transação de fora já: sem ela, o primeiro "with c.transaction()" seria a
    # transação principal e faria COMMIT no fim, em vez de um savepoint desfeito.
    c.execute("select 1")
    try:
        yield c
    finally:
        c.rollback()
        c.close()


def _job(**over):
    row = dict(
        title="Assistente Administrativo", area="Administrativo", area_rule="dicionario",
        role_canonical="assistente administrativo", work_mode="presencial", contract="clt",
        seniority="nao_informada", region="Não identificada", url="https://exemplo.invalid/v/1",
        published_at="2026-11-28T09:00:00Z", date_precision="exata", sources=["teste"],
        dedup_key="x" * 40,
    )
    row.update(over)
    cols = ", ".join(row)
    marks = ", ".join(["%s"] * len(row))
    return f"insert into jobs ({cols}) values ({marks}) returning id", list(row.values())


def _raw(**over):
    row = dict(source="teste", source_job_id="1", payload="{}", search_area="Administrativo", search_scope="rj")
    row.update(over)
    cols = ", ".join(row)
    marks = ", ".join(["%s"] * len(row))
    return f"insert into raw_jobs ({cols}) values ({marks}) returning id", list(row.values())


def _sqlstate(conn, sql, params=()):
    """Roda num savepoint e devolve o SQLSTATE do erro, ou None se passou."""
    try:
        with conn.transaction():
            conn.execute(sql, params)
    except psycopg.Error as exc:
        return exc.sqlstate
    return None


def test_cq_05_01_mesma_vaga_bruta_duas_vezes(conn):
    sql, p = _raw(source_job_id=f"dup-{uuid.uuid4()}")
    assert _sqlstate(conn, sql, p) is None
    assert _sqlstate(conn, sql, p) == "23505"


def test_cq_05_02_salario_minimo_maior_que_maximo(conn):
    sql, p = _job(salary_min=3000, salary_max=2000, salary_period="mes")
    assert _sqlstate(conn, sql, p) == "23514"


def test_cq_05_03_bruta_ligada_e_descartada(conn):
    sql, p = _job()
    job_id = conn.execute(sql, p).fetchone()[0]
    sql, p = _raw(source_job_id=f"x-{uuid.uuid4()}", job_id=job_id, discard_reason="fora_do_rj")
    assert _sqlstate(conn, sql, p) == "23514"


def test_cq_05_04_anon_nao_le_jobs(conn):
    assert _sqlstate(conn, "set local role anon; select * from jobs limit 1") == "42501"


def test_cq_05_04_authenticated_nao_le_nenhuma_tabela(conn):
    for tabela in ("jobs", "raw_jobs", "collector_runs", "schema_migrations"):
        assert _sqlstate(conn, f"set local role authenticated; select 1 from {tabela} limit 1") == "42501", tabela


def test_cq_05_05_area_fora_da_lista(conn):
    sql, p = _job(area="Esportes")
    assert _sqlstate(conn, sql, p) == "23514"


def test_cq_05_06_trecho_de_301_caracteres(conn):
    sql, p = _job(snippet="a" * 301)
    assert _sqlstate(conn, sql, p) == "23514"
    sql, p = _job(snippet="a" * 300)
    assert _sqlstate(conn, sql, p) is None


def test_cq_05_09_anon_nao_chama_db_size_bytes(conn):
    assert _sqlstate(conn, "set local role anon; select db_size_bytes()") == "42501"
    assert _sqlstate(conn, "set local role authenticated; select db_size_bytes()") == "42501"


def test_cq_05_10_nenhuma_funcao_de_public_executavel_por_anon(conn):
    rows = conn.execute(
        "select p.proname from pg_proc p join pg_namespace n on n.oid = p.pronamespace "
        "where n.nspname = 'public' and has_function_privilege('anon', p.oid, 'execute')"
    ).fetchall()
    assert rows == []


def test_cq_05_09_service_role_chama_db_size_bytes(conn):
    with conn.transaction():
        conn.execute("set local role service_role")
        size = conn.execute("select db_size_bytes()").fetchone()[0]
    assert size > 0


def test_cq_05_08_migracao_em_banco_vazio_e_de_novo(conn):
    """Banco vazio simulado por um esquema novo; a 2ª chamada não aplica nada."""
    schema = f"teste_mig_{uuid.uuid4().hex[:8]}"
    conn.execute(f"create schema {schema}")
    conn.execute(f"set local search_path = {schema}")
    primeira = migrate.apply(conn)
    segunda = migrate.apply(conn)
    assert primeira == sorted(p.name for p in migrate.MIGRATIONS.glob("*.sql"))
    assert primeira[:2] == ["001_inicial.sql", "002_db_size_sem_anon.sql"]
    assert segunda == []
    tabelas = {r[0] for r in conn.execute(
        "select table_name from information_schema.tables where table_schema = %s", (schema,))}
    assert tabelas == {"schema_migrations", "jobs", "raw_jobs", "collector_runs"}


# ---------- SP-01 §5 contra o banco real (CQ-SP01-04, 12, 14) ----------


def test_sp01_5_gravacao_da_vaga_bruta(conn):
    from collector.models import RawJob
    from collector.store import PostgresStore

    store = PostgresStore(conn=conn)
    vid = f"t-{uuid.uuid4()}"
    run1 = store.start_run("teste", "b-teste")
    assert store.save_raw(RawJob("teste", vid, {"v": 1}), "Administrativo", "rj", run1) == "nova"
    # a mesma vaga vista de novo na mesma passagem, por outra busca, com outra área e escopo
    assert store.save_raw(RawJob("teste", vid, {"v": 2}), "Atendimento", "remoto_br", run1) == "desta_passagem"
    store.finish_run(run1, 2, 1, 0, "ok", None)
    run2 = store.start_run("teste", "b-teste")
    assert store.save_raw(RawJob("teste", vid, {"v": 3}), "Atendimento", "remoto_br", run2) == "conhecida"
    area, scope, payload, first, last = conn.execute(
        "select search_area, search_scope, payload, first_seen_at, last_seen_at from raw_jobs "
        "where source = 'teste' and source_job_id = %s", (vid,)).fetchone()
    assert (area, scope) == ("Administrativo", "rj")   # CQ-SP01-12: só na inserção
    assert payload == {"v": 3}                          # o payload se atualiza
    assert last > first


def test_sp01_passagem_ok_e_horas_desde_a_ultima(conn):
    from collector.store import PostgresStore

    store = PostgresStore(conn=conn)
    fonte = f"teste{uuid.uuid4().hex[:6]}"
    assert store.hours_since_last_ok(fonte) is None
    run = store.start_run(fonte, "b")
    store.finish_run(run, 0, 0, 0, "erro", "x")
    assert store.hours_since_last_ok(fonte) is None    # só passagem ok conta
    run = store.start_run(fonte, "b")
    store.finish_run(run, 0, 0, 0, "ok", None)
    assert 0 <= store.hours_since_last_ok(fonte) < 0.1
    store.record_closed_run(fonte, "b", "pulada", None)
    status = [r[0] for r in conn.execute(
        "select status::text from collector_runs where source = %s order by id", (fonte,))]
    assert status == ["erro", "ok", "pulada"]

# ---------- SP-04 contra o banco real: o passo normalizar inteiro, numa transação desfeita ----------


def test_sp04_passo_normalizar_no_postgres(conn):
    from collector.models import Extracted
    from collector.normalize.dicts import load_dicts
    from collector.normalize.repo import PostgresNormRepo
    from collector.normalize.run import process
    from pathlib import Path
    from datetime import datetime, timezone
    from psycopg.types.json import Jsonb

    base = dict(title="Assistente Administrativo", company="Empresa X", city="Duque de Caxias", state_name=None,
                state_uf="RJ", location_text=None, work_mode_hint=None, contract_hint=None, salary_min_num=None,
                salary_max_num=None, salary_period_hint=None, salary_is_predicted=False, source_category=None,
                snippet=None, text_for_rules="", url="https://exemplo.invalid/v", published_at=None,
                relative_date_text=None, date_precision="exata")
    ext = {s: (lambda p: Extracted(**{**base, **p}), False) for s in ("gupy", "adzuna")}
    ids = []
    for source, payload in [
        ("gupy", {"url": "https://exemplo.invalid/gupy", "published_at": "2026-11-28T10:00:00+00:00",
                  "text_for_rules": "Remuneração a partir de R$ 1.800"}),
        ("adzuna", {"url": "https://exemplo.invalid/adz", "published_at": "2026-11-26T10:00:00+00:00",
                    "text_for_rules": "Salário até R$ 1.500"}),
        ("gupy", {"title": "Vaga em SP", "city": "São Paulo", "state_uf": "SP", "url": "https://exemplo.invalid/sp"}),
    ]:
        payload["published_at"] = datetime.fromisoformat(payload["published_at"]) if "published_at" in payload else None
        stored = {k: (v.isoformat() if isinstance(v, datetime) else v) for k, v in payload.items()}
        rid = conn.execute(
            "insert into raw_jobs (source, source_job_id, payload, search_area, search_scope) "
            "values (%s, %s, %s, 'Administrativo', 'rj') returning id",
            (source, f"t-{uuid.uuid4()}", Jsonb(stored))).fetchone()[0]
        ids.append(rid)

    def from_json(p):
        p = dict(p)
        if p.get("published_at"):
            p["published_at"] = datetime.fromisoformat(p["published_at"])
        return p

    ext = {s: (lambda p, f=f: f(from_json(p)), False) for s, (f, _) in ext.items()}
    repo = PostgresNormRepo(conn=conn, autocommit_each_row=False)
    s = process(repo, load_dicts(Path(__file__).parent / "dados"), ext, only_ids=ids)
    assert (s.read, s.linked_new_job, s.linked_existing, s.discarded) == (3, 1, 1, {"fora_do_rj": 1})
    job_ids = {r[0] for r in conn.execute("select job_id from raw_jobs where id = any(%s) and job_id is not null", (ids,))}
    assert len(job_ids) == 1
    url, sources, smin, smax, pub = conn.execute(
        "select url, sources, salary_min, salary_max, published_at from jobs where id = %s", (job_ids.pop(),)).fetchone()
    assert url == "https://exemplo.invalid/gupy" and sources == ["adzuna", "gupy"]
    assert (smin, smax) == (1800, None)                                   # CQ-SP04-07 no banco real
    assert pub == datetime(2026, 11, 26, 10, tzinfo=timezone.utc)         # CQ-SP04-02
    reason = conn.execute("select discard_reason::text from raw_jobs where id = %s", (ids[2],)).fetchone()[0]
    assert reason == "fora_do_rj"
    assert process(repo, load_dicts(Path(__file__).parent / "dados"), ext, only_ids=ids).read == 0  # nada pendente


def test_cq_05_07_retencao(conn):
    """Aceite da onda 5 (DOC-08 §4): 16 dias sai, 14 fica; e a vaga com uma bruta recente fica inteira."""
    from collector.config import RetentionConfig
    from collector.retencao import clean

    def vaga(*dias, ligada=True):
        jid = None
        if ligada:
            sql, p = _job()
            jid = conn.execute(sql, p).fetchone()[0]
        brutas = []
        for d in dias:
            sql, p = _raw(source_job_id=f"ret-{uuid.uuid4()}", job_id=jid)
            rid = conn.execute(sql, p).fetchone()[0]
            conn.execute("update raw_jobs set last_seen_at = clock_timestamp() - make_interval(days => %s) "
                         "where id = %s", (d, rid))
            brutas.append(rid)
        return jid, brutas

    velha, nova, mista = vaga(16), vaga(14), vaga(16, 1)
    solta_velha, solta_nova = vaga(16, ligada=False), vaga(14, ligada=False)
    runs = [conn.execute("insert into collector_runs (batch_id, source, started_at, finished_at, status) values "
                         "('b', 'teste', clock_timestamp() - make_interval(days => %s), clock_timestamp(), 'ok') "
                         "returning id", (d,)).fetchone()[0] for d in (181, 179)]
    clean(conn, RetentionConfig(15, 180))

    def existem(tabela, ids):
        return {r[0] for r in conn.execute(f"select id from {tabela} where id = any(%s)", (ids,))}

    assert existem("jobs", [velha[0], nova[0], mista[0]]) == {nova[0], mista[0]}
    todas = velha[1] + nova[1] + mista[1] + solta_velha[1] + solta_nova[1]
    assert existem("raw_jobs", todas) == set(nova[1] + mista[1] + solta_nova[1])
    assert existem("collector_runs", runs) == {runs[1]}
