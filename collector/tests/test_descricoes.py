"""SP-02 §4.2 e CQ-SP02-08: a descrição pela página da vaga (AD-32)."""
from pathlib import Path

from collector.config import CollectConfig, SearchConfig, SourceConfig
from collector.descricoes import Pending, fetch_source, run
from collector.http import RequestFailed, SourceBlocked
from collector.normalize.dicts import load_dicts
from collector.normalize.work_mode import work_mode
from collector.sources import infojobs, linkedin

EX = Path(__file__).parent / "exemplos"


def ler(fonte, nome):
    return (EX / fonte / nome).read_text(encoding="utf-8")


class Resp:
    def __init__(self, text):
        self.text = text


class FakeHttp:
    def __init__(self, respostas):
        self.respostas = list(respostas)
        self.urls = []

    def get(self, url, **kw):
        self.urls.append(url)
        r = self.respostas.pop(0)
        if isinstance(r, Exception):
            raise r
        return Resp(r)


class MemRepo:
    def __init__(self, pend):
        self.pend = list(pend)
        self.saved = {}

    def pending(self, source, limit):
        return [p for p in self.pend if p.raw_id not in self.saved][:limit]

    def save(self, raw_id, det):
        self.saved[raw_id] = det


def test_linkedin_descricao_da_pagina_vira_texto_e_modalidade():
    det = linkedin.parse_detail(ler("linkedin", "detalhe.html"))
    assert "Modelo: Híbrido" in det["texto"] and "<" not in det["texto"]
    job_id, card = linkedin.cards(ler("linkedin", "rj.html"))[0]
    e = linkedin.extract({"html": card, "detalhe": det})
    assert det["texto"][:40] in e.text_for_rules and e.snippet and len(e.snippet) <= 300
    assert work_mode(e.work_mode_hint, e.title, e.text_for_rules, "linkedin", "rj", False, load_dicts()) == "hibrido"
    assert linkedin.detail_url("123", {}) == "https://www.linkedin.com/jobs-guest/jobs/api/jobPosting/123"


def test_linkedin_sem_detalhe_continua_como_antes():
    job_id, card = linkedin.cards(ler("linkedin", "rj.html"))[0]
    e = linkedin.extract({"html": card})
    assert e.snippet is None and e.text_for_rules == e.title


def test_infojobs_modalidade_do_cabecalho_quando_o_card_nao_tem():
    det = infojobs.parse_detail(ler("infojobs", "detalhe.html"))
    assert det["modalidade"] == "Híbrido"
    assert "controle de acesso" in det["texto"] and "Sua adequação" not in det["texto"]
    e = infojobs.extract({"html": '<div id="vacancy1" data-href="/vaga-x__1.aspx"><h2 class="js_vacancyTitle">Porteiro</h2></div>', "detalhe": det})
    assert e.work_mode_hint == "Híbrido"
    assert work_mode(e.work_mode_hint, e.title, e.text_for_rules, "infojobs", "rj", False, load_dicts()) == "hibrido"
    assert infojobs.detail_url("1", {"html": 'data-href="/vaga-x__1.aspx"'}) == "https://www.infojobs.com.br/vaga-x__1.aspx"


def test_modalidade_remota_no_texto_conta():
    assert work_mode(None, "Analista de Suporte", "Modalidade: Remoto. Horário comercial", "linkedin", "rj", False, load_dicts()) == "remoto"


def test_cada_vaga_uma_vez_e_erro_gravado():
    pend = [Pending(1, "a", {}), Pending(2, "b", {}), Pending(3, "c", {})]
    repo = MemRepo(pend)
    http = FakeHttp([ler("linkedin", "detalhe.html"), RequestFailed("HTTP 404"), "<html>sem nada</html>"])
    r = fetch_source(linkedin, http, repo, 10)
    assert (r.ok, r.erros) == (1, 2)
    assert "texto" in repo.saved[1] and "erro" in repo.saved[2] and "erro" in repo.saved[3]
    assert fetch_source(linkedin, FakeHttp([]), repo, 10).ok == 0   # nada é aberto de novo


def test_bloqueio_para_a_fonte_sem_gravar_a_vaga():
    repo = MemRepo([Pending(1, "a", {}), Pending(2, "b", {})])
    http = FakeHttp([SourceBlocked("429"), ler("linkedin", "detalhe.html")])
    r = fetch_source(linkedin, http, repo, 10)
    assert r.bloqueada and repo.saved == {} and len(http.urls) == 1


def test_limite_por_rodada_e_so_fontes_com_detalhe():
    repo = MemRepo([Pending(i, str(i), {}) for i in range(5)])
    feitos = []

    def make_http(name, interval):
        feitos.append(name)
        return FakeHttp([ler("linkedin", "detalhe.html")] * 5)
    cfg = SearchConfig(terms=(), sources={
        "linkedin": SourceConfig("linkedin", enabled=True, stop_on_known=False, detail_max=2),
        "gupy": SourceConfig("gupy", enabled=True, stop_on_known=False, detail_max=9),
    }, collect=CollectConfig())
    from collector.sources import MODULES
    run(cfg, repo, MODULES, make_http)
    assert feitos == ["linkedin"] and len(repo.saved) == 2
