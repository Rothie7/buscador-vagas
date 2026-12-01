"""InfoJobs, Sólides e LinkedIn (SP-02 §3 e §4.1), sem rede: leem só os exemplos gravados (CQ-SP02-03)."""
from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import httpx
import pytest

from collector.http import SourceHttp
from collector.models import SearchQuery
from collector.sources import infojobs, linkedin, solides

EX = Path(__file__).parent / "exemplos"
BRT = timezone(timedelta(hours=-3))


def ler(fonte, nome):
    return (EX / fonte / nome).read_text(encoding="utf-8")


def fake_http(fonte, corpos):
    pedidos = []
    seq = iter(corpos)

    def handler(request):
        pedidos.append((request.url.path, {k: v[0] for k, v in parse_qs(urlparse(str(request.url)).query).items()}))
        return httpx.Response(200, text=next(seq))

    return SourceHttp(fonte, interval_s=0, client=httpx.Client(transport=httpx.MockTransport(handler)),
                      sleep=lambda s: None), pedidos


# ---------- InfoJobs ----------

def test_infojobs_busca_do_rj_ordenada_por_data_e_paginacao():
    pagina = ler("infojobs", "rj.html")
    http, pedidos = fake_http("infojobs", [pagina, pagina])
    jobs = list(infojobs.InfoJobsCollector(http).collect(SearchQuery("assistente administrativo", "A", "rj", 2)))
    assert len(jobs) == 20                       # a 2ª página repetiu as mesmas: para
    path, q = pedidos[0]
    assert path == "/vagas-de-emprego-assistente+administrativo-em-rio-janeiro.aspx"
    assert (q["campo"], q["orden"]) == ("griddate", "desc") and "Page" not in q
    assert pedidos[1][1]["Page"] == "2"


def test_infojobs_nao_busca_remoto():
    http, pedidos = fake_http("infojobs", [])
    assert list(infojobs.InfoJobsCollector(http).collect(SearchQuery("x", "A", "remoto_br", 2))) == []
    assert pedidos == [] and infojobs.REMOTO_POR_FILTRO is False


def test_infojobs_extract_do_exemplo():
    job_id, card = infojobs.cards(ler("infojobs", "rj.html"))[1]
    e = infojobs.extract({"html": card})
    assert job_id == "12260482"
    assert e.title == "Assistente De Faturamento"
    assert e.company == "Empresa confidencial"          # sem o texto do selo de verificada
    assert (e.city, e.state_uf) == ("Rio de Janeiro", "RJ")
    assert e.work_mode_hint == "Presencial"
    assert e.published_at == datetime(2026, 11, 27, 4, 51, tzinfo=BRT)
    assert e.url == "https://www.infojobs.com.br/vaga-de-assistente-faturamento-em-rio-janeiro__12260482.aspx"
    assert "Salário: A combinar" in e.text_for_rules
    assert e.snippet and len(e.snippet) <= 300


def test_infojobs_salario_vai_para_o_texto_da_r6():
    cards = infojobs.cards(ler("infojobs", "rj.html"))
    com_valor = [infojobs.extract({"html": h}) for _, h in cards if "R$" in h]
    assert com_valor and all("Salário: R$" in e.text_for_rules for e in com_valor)


# ---------- Sólides ----------

def test_solides_lista_vem_do_payload_da_pagina():
    d = solides.initial_data(ler("solides", "rj.html"))
    assert len(d["data"]) == 14 and d["totalPages"] == 9


def test_solides_busca_por_termo_no_rj_e_para_no_total_de_paginas():
    pagina = ler("solides", "rj.html")
    http, pedidos = fake_http("solides", [pagina, pagina])
    jobs = list(solides.SolidesCollector(http).collect(SearchQuery("Assistente Administrativo", "A", "rj", 2)))
    assert len(jobs) == 28
    assert pedidos[0] == ("/vagas/assistente-administrativo/RJ", {})
    assert pedidos[1][1] == {"page": "2"}
    assert solides.slug("técnico de enfermagem") == "tecnico-de-enfermagem"


def test_solides_extract_do_exemplo():
    vagas = solides.initial_data(ler("solides", "rj.html"))["data"]
    v = next(x for x in vagas if x["id"] == 958163)
    e = solides.extract(v)
    assert e.title == "controladoria no setor de varejo - belford roxo"
    assert (e.city, e.state_uf) == ("Belford Roxo", "RJ")
    assert (e.work_mode_hint, e.contract_hint) == ("presencial", "CLT")
    assert (e.salary_min_num, e.salary_max_num) == (None, Decimal("2500"))   # initialRange 0 não é valor
    assert e.published_at == datetime(2026, 11, 25, 12, tzinfo=BRT)
    assert e.url == f"https://{v['slug']}.vagas.solides.com.br/vaga/958163"
    assert e.snippet is None                                                 # SP-02 §4.1


def test_solides_home_office_conta_como_remoto():
    v = dict(solides.initial_data(ler("solides", "rj.html"))["data"][0], homeOffice=True)
    assert solides.extract(v).work_mode_hint == "remoto"


# ---------- LinkedIn ----------

def test_linkedin_escopos_e_ultima_semana():
    pagina = ler("linkedin", "rj.html")
    http, pedidos = fake_http("linkedin", [pagina, pagina])
    c = linkedin.LinkedInCollector(http)
    assert len(list(c.collect(SearchQuery("assistente administrativo", "A", "rj", 1)))) == 10
    assert len(list(c.collect(SearchQuery("assistente administrativo", "A", "remoto_br", 1)))) == 10
    rj, rem = pedidos[0][1], pedidos[1][1]
    assert (rj["location"], rj["f_TPR"], rj["start"]) == ("Rio de Janeiro, Brazil", "r604800", "0")
    assert (rem["location"], rem["f_WT"]) == ("Brazil", "2")
    assert linkedin.REMOTO_POR_FILTRO is False


def test_linkedin_busca_remota_sem_remoto_no_texto_nao_vira_remota():
    # AD-31: o endpoint de convidado ignora o f_WT=2; porteiro em São Luís voltava como remoto
    from collector.normalize.dicts import load_dicts
    from collector.normalize.work_mode import work_mode
    d = load_dicts()
    assert work_mode(None, "Porteiro", None, "linkedin", "remoto_br", linkedin.REMOTO_POR_FILTRO, d) == "nao_informada"
    assert work_mode(None, "Analista - Trabalho Remoto", None, "linkedin", "remoto_br", linkedin.REMOTO_POR_FILTRO, d) == "remoto"


def test_linkedin_extract_do_exemplo():
    job_id, card = linkedin.cards(ler("linkedin", "rj.html"))[0]
    e = linkedin.extract({"html": card})
    assert e.url == f"https://www.linkedin.com/jobs/view/{job_id}"
    assert e.title and e.company
    assert e.state_uf == "RJ" and e.city
    assert e.published_at is not None and e.published_at.tzinfo is not None
    assert e.snippet is None


def test_linkedin_para_quando_a_pagina_vem_incompleta():
    http, pedidos = fake_http("linkedin", ["<li><div data-entity-urn=\"urn:li:jobPosting:1\"></div></li>"])
    assert len(list(linkedin.LinkedInCollector(http).collect(SearchQuery("x", "A", "rj", 3)))) == 1
    assert len(pedidos) == 1
