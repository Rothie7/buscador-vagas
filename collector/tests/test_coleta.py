"""SP-01 sem rede e sem banco: configuração, cliente HTTP e a rodada.

As tabelas de exemplos normativos de SP-01 §4.2, §4.3 e §6.1 estão copiadas aqui linha a linha.
"""
from __future__ import annotations

from datetime import datetime

import httpx
import pytest

from collector.config import CollectConfig, ConfigError, SearchConfig, SourceConfig, load_search_config
from collector.env import MISSING_MESSAGE, MissingDatabaseUrl, database_url
from collector.http import RequestFailed, SourceBlocked, SourceHttp
from collector.models import RawJob, SearchQuery
from collector.run import default_batch_id, run_all, run_source, should_skip
from collector.store import Run, StoreError, clip_error

# ======================================================================
# configuração
# ======================================================================


def write(tmp_path, text):
    p = tmp_path / "buscas.yaml"
    p.write_text(text, encoding="utf-8")
    return p


def test_config_real_carrega_e_toda_fonte_declara_parar_por_conhecidas():
    cfg = load_search_config()
    assert cfg.terms
    assert list(cfg.sources) == ["gupy", "jooble", "indeed", "catho", "infojobs", "solides", "linkedin"]
    joo = cfg.sources["jooble"]
    assert (joo.every_days, joo.max_pages, joo.scopes) == (1, 1, ("rj",))  # AD-26: cabe em 100 pedidos por dia
    assert cfg.sources["gupy"].stop_on_known is True                       # ordena por data (EF-09)


def test_p1_termo_repetido_fica_na_primeira_area(tmp_path):
    cfg = load_search_config(write(tmp_path,
        "areas: {Administrativo: [recepcionista, auxiliar], Atendimento: [recepcionista, atendente]}\n"
        "fontes: {f: {ligada: true, parar_por_conhecidas: true}}\n"))
    assert cfg.terms == (("recepcionista", "Administrativo"), ("auxiliar", "Administrativo"),
                         ("atendente", "Atendimento"))


def test_cq_sp01_03_uma_busca_por_termo_e_escopo_termo_por_fora(tmp_path):
    cfg = load_search_config(write(tmp_path,
        "areas: {A: [t1, t2]}\nfontes: {f: {ligada: true, max_paginas: 3, parar_por_conhecidas: true}}\n"))
    assert cfg.queries(cfg.sources["f"]) == [
        SearchQuery("t1", "A", "rj", 3), SearchQuery("t1", "A", "remoto_br", 3),
        SearchQuery("t2", "A", "rj", 3), SearchQuery("t2", "A", "remoto_br", 3),
    ]


def test_config_padroes_de_doc_07(tmp_path):
    cfg = load_search_config(write(tmp_path, "areas: {A: [t]}\nfontes: {f: {parar_por_conhecidas: false}}\n"))
    f = cfg.sources["f"]
    assert (f.enabled, f.interval_s, f.every_days, f.max_pages, f.scopes) == (False, 1.0, 1, 5, ("rj", "remoto_br"))
    assert cfg.collect == CollectConfig(20, 30.0, 60.0)


@pytest.mark.parametrize("texto", [
    "areas: {A: []}\nfontes: {}\n",                                                     # sem termo
    "areas: {A: [t]}\nfontes: {f: {ligada: true}}\n",                                   # sem parar_por_conhecidas
    "areas: {A: [t]}\nfontes: {f: {parar_por_conhecidas: true, escopos: [sp]}}\n",      # escopo inválido
    "areas: {A: [t]}\nfontes: {f: {parar_por_conhecidas: true, max_paginas: 0}}\n",
])
def test_config_recusa_o_que_nao_tem_padrao(tmp_path, texto):
    with pytest.raises(ConfigError):
        load_search_config(write(tmp_path, texto))


# ======================================================================
# CQ-SP01-11: DATABASE_URL
# ======================================================================


def test_cq_sp01_11_ambiente_vence_o_env(tmp_path):
    (tmp_path / ".env").write_text("DATABASE_URL=do-arquivo\n", encoding="utf-8")
    assert database_url({"DATABASE_URL": "do-ambiente"}, tmp_path / ".env") == "do-ambiente"


def test_cq_sp01_11_sem_ambiente_le_o_env(tmp_path):
    (tmp_path / ".env").write_text("# comentario\nOUTRA=1\nDATABASE_URL=url-do-arquivo\n", encoding="utf-8")
    assert database_url({}, tmp_path / ".env") == "url-do-arquivo"


def test_cq_sp01_11_ausente_nos_dois(tmp_path):
    with pytest.raises(MissingDatabaseUrl) as exc:
        database_url({}, tmp_path / ".env")
    assert str(exc.value) == MISSING_MESSAGE == "DATABASE_URL ausente: defina no ambiente ou no .env"


def test_batch_id_do_actions_ou_local():
    assert default_batch_id({"GITHUB_RUN_ID": "12043338771"}) == "12043338771"
    assert default_batch_id({}).startswith("local-")


# ======================================================================
# cliente HTTP (SP-01 §6)
# ======================================================================


class FakeClock:
    def __init__(self):
        self.t = 100.0
        self.sleeps: list[float] = []

    def clock(self):
        return self.t

    def sleep(self, s):
        self.sleeps.append(s)
        self.t += s


def make_http(responses, clock, **kw):
    """responses: int (status), (status, headers) ou "timeout"."""
    calls = []
    seq = iter(responses)

    def handler(request):
        calls.append(str(request.url))
        r = next(seq)
        if r == "timeout":
            raise httpx.ReadTimeout("timeout", request=request)
        if isinstance(r, tuple):
            return httpx.Response(r[0], headers=r[1])
        return httpx.Response(r)

    client = httpx.Client(transport=httpx.MockTransport(handler))
    kw.setdefault("interval_s", 0)
    kw.setdefault("retry_after_max_s", 60)
    return SourceHttp("teste", sleep=clock.sleep, clock=clock.clock, client=client, **kw), calls


# SP-01 §6.1, linha a linha: respostas, esperas, resultado
EXEMPLOS_6_1 = [
    ([200], [], "resposta"),
    ([429, 429, 200], [2, 4], "resposta"),
    ([(429, {"Retry-After": "10"}), 200], [10], "resposta"),
    ([(429, {"Retry-After": "3600"}), 200], [60], "resposta"),
    ([429, 429, 429], [2, 4], SourceBlocked),
    ([503, "timeout", 501], [2, 4], RequestFailed),
    ([404], [], RequestFailed),
    ([500, 200], [2], "resposta"),
]


@pytest.mark.parametrize("respostas, esperas, resultado", EXEMPLOS_6_1)
def test_exemplos_6_1(respostas, esperas, resultado):
    clk = FakeClock()
    http, calls = make_http(respostas, clk)
    if resultado == "resposta":
        assert http.get("https://x").status_code == 200
    else:
        with pytest.raises(resultado):
            http.get("https://x")
    assert clk.sleeps == esperas
    assert len(calls) == len(respostas)


def test_h1_espera_o_intervalo_desde_o_pedido_anterior():
    clk = FakeClock()
    http, calls = make_http([200, 200], clk, interval_s=2.0)
    http.get("https://x/1")
    clk.t += 0.5
    http.get("https://x/2")
    assert clk.sleeps == [pytest.approx(1.5)]


def test_h3_erro_de_conexao_se_repete():
    clk = FakeClock()
    seq = iter([httpx.ConnectError("x"), httpx.Response(200)])

    def handler(request):
        r = next(seq)
        if isinstance(r, Exception):
            raise r
        return r

    http = SourceHttp("t", interval_s=0, sleep=clk.sleep, clock=clk.clock,
                      client=httpx.Client(transport=httpx.MockTransport(handler)))
    assert http.get("https://x").status_code == 200
    assert clk.sleeps == [2]


# ======================================================================
# a rodada (SP-01 §4 e §5), com um banco de mentira que segue §5
# ======================================================================


class MemStore:
    """Relógio lógico: cada operação avança 1. Segue SP-01 §5 e DOC-03 §6."""

    def __init__(self):
        self.t = 0
        self.first_seen: dict[tuple[str, str], int] = {}
        self.area: dict[tuple[str, str], tuple[str, str]] = {}
        self.runs: list[dict] = []
        self.fail_on_save = False
        self.now_h = 0.0

    def tick(self):
        self.t += 1
        return self.t

    def seed(self, source, ids, this_run=False):
        """Vaga que já existia antes da passagem (C) ou gravada nela por outra busca (M)."""
        for i in ids:
            self.first_seen[(source, str(i))] = 10**9 if this_run else 0

    def start_run(self, source, batch_id):
        started = self.tick()
        self.runs.append(dict(id=len(self.runs) + 1, source=source, batch=batch_id, status="rodando",
                              started=started, started_h=self.now_h))
        return Run(len(self.runs), started)

    def record_closed_run(self, source, batch_id, status, error):
        self.runs.append(dict(id=len(self.runs) + 1, source=source, batch=batch_id, status=status,
                              error=error, started=self.tick()))

    def hours_since_last_ok(self, source):
        oks = [r for r in self.runs if r["source"] == source and r["status"] == "ok"]
        return None if not oks else self.now_h - max(r["started_h"] for r in oks)

    def save_raw(self, job, area, scope, run):
        if self.fail_on_save:
            raise StoreError("conexão caiu")
        key = (job.source, job.source_job_id)
        now = self.tick()
        if key not in self.first_seen:
            self.first_seen[key] = now
            self.area[key] = (area, scope)
            return "nova"
        return "conhecida" if self.first_seen[key] < run.started_at else "desta_passagem"

    def finish_run(self, run, read, new, failed, status, error):
        self.runs[run.id - 1].update(read=read, new=new, failed=failed, status=status, error=error)

    def by_source(self, source):
        return [r for r in self.runs if r["source"] == source]


class ListCollector:
    """Devolve as vagas em páginas e registra cada página pedida."""

    def __init__(self, source, ids, page_size=100, fail_on_query=None, fail_create=False):
        self.source = source
        self.ids = ids
        self.page_size = page_size
        self.fail_on_query = fail_on_query or set()
        self.pages_requested = 0
        self.queries: list[SearchQuery] = []

    def collect(self, query):
        self.queries.append(query)
        if query.term in self.fail_on_query:
            raise RuntimeError(f"fonte quebrou em {query.term}")
        for page in range(query.max_pages):
            chunk = self.ids[page * self.page_size:(page + 1) * self.page_size]
            if not chunk:
                return
            self.pages_requested += 1
            for i in chunk:
                yield RawJob(self.source, str(i), {"id": i})

    def extract(self, payload):
        return payload


def config(sources, terms=(("t", "A"),), k=3):
    return SearchConfig(terms=tuple(terms), sources={s.name: s for s in sources}, collect=CollectConfig(k, 30, 60))


def src(name="f", **kw):
    kw.setdefault("enabled", True)
    kw.setdefault("scopes", ("rj",))
    return SourceConfig(name, **kw)


# SP-01 §4.2, linha a linha. C conhecida, N nova, M gravada nesta passagem por outra busca.
# Última coluna: a fonte tem mais vagas depois da sequência (para provar que a parada não as lê).
EXEMPLOS_4_2 = [
    ("NNCCCNN", True, 5, 5, 2, True),
    ("CCNCCC", True, 5, 6, 1, True),
    ("NNN", True, 5, 3, 3, False),      # a fonte acabou
    ("CC", True, 5, 2, 0, False),       # a fonte acabou
    ("MMMNN", True, 5, 5, 2, False),    # a fonte acabou
    ("CCCN", False, 1, 4, 1, True),     # parar_por_conhecidas = false e 1 página de 4 vagas
    ("CMCC", True, 5, 4, 0, True),      # M não zera a contagem (SP-01 §4.2, v1.1)
]


@pytest.mark.parametrize("seq, stop_on_known, pages, lidas, novas, tem_mais", EXEMPLOS_4_2)
def test_exemplos_4_2(seq, stop_on_known, pages, lidas, novas, tem_mais):
    store = MemStore()
    ids = list(range(len(seq)))
    store.seed("f", [i for i, c in zip(ids, seq) if c == "C"])
    store.seed("f", [i for i, c in zip(ids, seq) if c == "M"], this_run=True)
    page_size = 4 if pages == 1 else 100
    col = ListCollector("f", ids + ([999] if tem_mais else []), page_size=page_size)
    s = src(stop_on_known=stop_on_known, max_pages=pages)
    assert run_source(s, config([s]), store, {"f": lambda c, cc: col}, "b") == 0
    [r] = store.by_source("f")
    assert (r["read"], r["new"], r["status"]) == (lidas, novas, "ok")


def test_cq_sp01_01_parar_nao_pede_a_pagina_seguinte():
    store = MemStore()
    store.seed("f", range(10))
    col = ListCollector("f", list(range(20)), page_size=5)
    s = src(stop_on_known=True, max_pages=4)
    run_source(s, config([s]), store, {"f": lambda c, cc: col}, "b")
    assert col.pages_requested == 1


def test_cq_sp01_02_teto_de_paginas_vale_por_busca():
    store = MemStore()
    col = ListCollector("f", list(range(50)), page_size=5)
    s = src(stop_on_known=False, max_pages=2, scopes=("rj", "remoto_br"))
    run_source(s, config([s]), store, {"f": lambda c, cc: col}, "b")
    assert [q.max_pages for q in col.queries] == [2, 2]
    assert col.pages_requested == 4
    [r] = store.by_source("f")
    assert (r["read"], r["new"]) == (20, 10)  # a 2ª busca relê as mesmas 10: desta passagem


def test_cq_sp01_04_e_12_a_vaga_desta_passagem_nao_e_conhecida_e_guarda_a_primeira_busca():
    store = MemStore()
    col = ListCollector("f", [1, 2, 3])
    s = src(stop_on_known=True, scopes=("rj", "remoto_br"))
    run_source(s, config([s], k=1), store, {"f": lambda c, cc: col}, "b")
    [r] = store.by_source("f")
    assert (r["read"], r["new"]) == (6, 3)  # com k = 1, uma conhecida teria parado a 2ª busca
    assert store.area[("f", "1")] == ("A", "rj")


def test_cq_sp01_05_erro_numa_busca_encerra_so_ela():
    """Sabotagem de SP-01 §8: try em volta do laço de buscas deixa este teste vermelho."""
    store = MemStore()
    col = ListCollector("f", [1, 2], fail_on_query={"t1"})
    s = src()
    code = run_source(s, config([s], terms=(("t1", "A"), ("t2", "A"))), store, {"f": lambda c, cc: col}, "b")
    [r] = store.by_source("f")
    assert (r["status"], r["new"], r["failed"], code) == ("ok", 2, 1, 0)
    assert "fonte quebrou em t1" in r["error"]


def test_cq_sp01_06_todas_as_buscas_falharam_e_erro():
    store = MemStore()
    col = ListCollector("f", [1], fail_on_query={"t1", "t2"})
    s = src()
    code = run_source(s, config([s], terms=(("t1", "A"), ("t2", "A"))), store, {"f": lambda c, cc: col}, "b")
    [r] = store.by_source("f")
    assert (r["status"], r["failed"], code) == ("erro", 2, 1)


def test_cq_sp01_06_e_07_bloqueio_encerra_a_passagem():
    class Bloqueada(ListCollector):
        def collect(self, query):
            self.queries.append(query)
            raise SourceBlocked("HTTP 429 em 3 tentativas")
            yield  # pragma: no cover

    store = MemStore()
    col = Bloqueada("f", [])
    s = src()
    code = run_source(s, config([s], terms=(("t1", "A"), ("t2", "A"))), store, {"f": lambda c, cc: col}, "b")
    [r] = store.by_source("f")
    assert (r["status"], code, len(col.queries)) == ("bloqueado", 1, 1)


def test_cq_sp01_08_falha_do_banco_deixa_a_linha_rodando_e_a_proxima_fonte_roda():
    store = MemStore()
    store.fail_on_save = True
    a, b = src("a"), src("b")

    def liga_b(c, cc):
        store.fail_on_save = False  # o banco voltou
        return ListCollector("b", [1])

    code = run_all(config([a, b]), store, {"a": lambda c, cc: ListCollector("a", [1]), "b": liga_b}, "b1")
    assert code == 1
    assert [r["status"] for r in store.by_source("a")] == ["rodando"]
    assert [r["status"] for r in store.by_source("b")] == ["ok"]


def test_cq_sp01_09_exemplos_4_3():
    """SP-01 §4.3, rodada às 06:17 de 30/11; horas desde o início da última passagem ok."""
    rodada = datetime(2026, 11, 30, 6, 17)

    def h(dia, hora, minuto):
        return (rodada - datetime(2026, 11, dia, hora, minuto)).total_seconds() / 3600

    exemplos = [
        (1, h(29, 15, 0), True),
        (2, h(29, 6, 17), False),
        (2, h(28, 6, 17), True),
        (2, h(28, 15, 0), True),
        (2, h(28, 6, 17), True),   # a de 29/11 deu erro: conta a última ok, 28/11
        (2, None, True),
    ]
    for every, horas, roda in exemplos:
        assert should_skip(SourceConfig("f", every_days=every), horas) is (not roda), (every, horas)


def test_cq_sp01_09_so_passagem_ok_conta():
    store = MemStore()
    store.now_h = 48.0
    store.runs = [dict(source="f", status="ok", started_h=0.0), dict(source="f", status="erro", started_h=24.0)]
    assert store.hours_since_last_ok("f") == 48.0


def test_pulada_grava_linha_e_sai_com_0():
    store = MemStore()
    store.now_h = 24.0
    store.runs = [dict(id=1, source="f", status="ok", started_h=0.0)]
    s = src(every_days=2)
    assert run_source(s, config([s]), store, {"f": lambda c, cc: ListCollector("f", [1])}, "b") == 0
    assert store.runs[-1]["status"] == "pulada"


def test_p2_desligada_nao_grava_linha():
    store = MemStore()
    s = src(enabled=False)
    assert run_source(s, config([s]), store, {}, "b") == 0
    assert store.runs == []


def test_cq_sp01_10_ligada_sem_coletor():
    store = MemStore()
    s = src()
    assert run_source(s, config([s]), store, {}, "b") == 1
    [r] = store.runs
    assert (r["status"], r["error"]) == ("erro", "sem coletor")


def test_cq_sp01_14_nova_so_na_insercao():
    store = MemStore()
    store.seed("f", [1])
    s = src()
    run_source(s, config([s]), store, {"f": lambda c, cc: ListCollector("f", [1, 2, 2])}, "b")
    [r] = store.by_source("f")
    assert (r["read"], r["new"]) == (3, 1)


def test_cq_sp01_15_excecao_na_criacao_nao_impede_a_proxima_fonte():
    """Sabotagem de SP-01 §8: sem o isolamento entre passagens, este teste fica vermelho."""
    store = MemStore()

    def quebra(c, cc):
        raise RuntimeError("não montou o coletor")

    a, b = src("a"), src("b")
    code = run_all(config([a, b]), store, {"a": quebra, "b": lambda c, cc: ListCollector("b", [1])}, "b1")
    [ra], [rb] = store.by_source("a"), store.by_source("b")
    assert ra["status"] == "erro" and "não montou o coletor" in ra["error"]
    assert (rb["status"], rb["new"]) == ("ok", 1)
    assert code == 1


def test_fonte_pedida_que_nao_existe():
    store = MemStore()
    assert run_all(config([src("a")]), store, {}, "b", only="zzz") == 1
    assert store.runs == []


def test_so_a_fonte_pedida():
    store = MemStore()
    a, b = src("a"), src("b")
    run_all(config([a, b]), store, {"a": lambda c, cc: ListCollector("a", [1]),
                                    "b": lambda c, cc: ListCollector("b", [1])}, "b1", only="b")
    assert [r["source"] for r in store.runs] == ["b"]


def test_erro_cortado_no_teto_do_banco():
    assert clip_error("x" * 5000).__len__() == 4000
    assert clip_error("curto") == "curto"


def test_cq_07_03_reserva_roda_so_a_fonte_que_falta():
    class S:
        horas = {"ok_hoje": 3.0, "bloqueada_hoje": 24.0, "nunca": None}
        abertas: list[str] = []

        def hours_since_last_ok(self, source):
            return self.horas[source]

        def record_closed_run(self, source, batch_id, status, error):
            self.abertas.append(source)     # sem coletor: a linha mostra que a fonte tentou rodar

    fontes = {n: SourceConfig(n, enabled=True) for n in S.horas} | {"desligada": SourceConfig("desligada")}
    cfg = SearchConfig(terms=(("t", "A"),), sources=fontes, collect=CollectConfig())
    s = S()
    run_all(cfg, s, {}, "b", reserve_hours=20)
    assert s.abertas == ["bloqueada_hoje", "nunca"]
    s.abertas.clear()
    run_all(cfg, s, {}, "b")                # a rodada principal roda todas as ligadas
    assert s.abertas == ["ok_hoje", "bloqueada_hoje", "nunca"]


def test_cq_07_03_reserva_respeita_a_cada_dias():
    from collector.run import ja_buscou

    class S:
        def hours_since_last_ok(self, source):
            return 24.0

    assert ja_buscou(SourceConfig("f", enabled=True, every_days=2), S(), 20) is True
    assert ja_buscou(SourceConfig("f", enabled=True), S(), 20) is False


def test_ad_34_retencao_padrao_e_minimo(tmp_path):
    base = "areas: {A: [t]}\nfontes: {}\n"
    r = load_search_config(write(tmp_path, base)).retention
    assert (r.days, r.runs_days) == (15, 180)
    with pytest.raises(ConfigError):         # abaixo do período padrão do site
        load_search_config(write(tmp_path, base + "retencao: {dias: 6}\n"))
