"""Fonte Gupy (SP-02), sem rede: lê só os exemplos gravados (CQ-SP02-03)."""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import httpx
import pytest

from collector.http import SourceHttp
from collector.models import SearchQuery
from collector.sources import gupy
from collector.texto import make_snippet

EXEMPLOS = Path(__file__).parent / "exemplos" / "gupy"


def exemplo(nome):
    return json.loads((EXEMPLOS / nome).read_text(encoding="utf-8"))


def fake_http(pages):
    """Serve as páginas em ordem e registra os parâmetros de cada pedido."""
    pedidos = []
    seq = iter(pages)

    def handler(request):
        pedidos.append({k: v[0] for k, v in parse_qs(urlparse(str(request.url)).query).items()})
        return httpx.Response(200, json=next(seq))

    client = httpx.Client(transport=httpx.MockTransport(handler))
    return SourceHttp("gupy", interval_s=0, client=client, sleep=lambda s: None), pedidos


def pagina(n, total, start=0):
    return {"data": [{"id": start + i, "name": f"vaga {start + i}"} for i in range(n)],
            "pagination": {"total": total, "limit": 100, "offset": start}}


def test_cq_sp02_02_escopo_rj_pede_o_estado_e_ordem_por_data():
    http, pedidos = fake_http([exemplo("rj.json")])
    jobs = list(gupy.GupyCollector(http).collect(SearchQuery("assistente administrativo", "Administrativo", "rj", 5)))
    assert len(jobs) == 10
    p = pedidos[0]
    assert (p["state"], p["sortBy"], p["sortOrder"], p["jobName"]) == (
        "Rio de Janeiro", "publishedDate", "desc", "assistente administrativo")
    assert "workplaceType" not in p


def test_cq_sp02_02_escopo_remoto_usa_o_filtro_da_fonte():
    http, pedidos = fake_http([exemplo("remoto_br.json")])
    list(gupy.GupyCollector(http).collect(SearchQuery("x", "A", "remoto_br", 5)))
    assert pedidos[0]["workplaceType"] == "remote" and "state" not in pedidos[0]
    assert gupy.REMOTO_POR_FILTRO is True  # CQ-SP02-07


def test_cq_sp01_02_teto_de_paginas_e_paginacao_por_offset():
    http, pedidos = fake_http([pagina(100, 1000, 0), pagina(100, 1000, 100), pagina(100, 1000, 200)])
    jobs = list(gupy.GupyCollector(http).collect(SearchQuery("x", "A", "rj", 2)))
    assert len(jobs) == 200
    assert [p["offset"] for p in pedidos] == ["0", "100"]


def test_para_quando_a_fonte_acaba():
    http, pedidos = fake_http([pagina(100, 130, 0), pagina(30, 130, 100)])
    jobs = list(gupy.GupyCollector(http).collect(SearchQuery("x", "A", "rj", 5)))
    assert len(jobs) == 130 and len(pedidos) == 2


def test_cq_sp01_01_nao_pede_a_pagina_seguinte_antes_de_consumir():
    http, pedidos = fake_http([pagina(100, 1000, 0), pagina(100, 1000, 100)])
    gen = gupy.GupyCollector(http).collect(SearchQuery("x", "A", "rj", 5))
    for _ in range(100):
        next(gen)
    assert len(pedidos) == 1
    next(gen)
    assert len(pedidos) == 2


def test_extract_do_exemplo_rj():
    job = exemplo("rj.json")["data"][0]
    e = gupy.GupyCollector(None).extract(job)
    assert e.title == job["name"].strip()
    assert e.company == job["careerPageName"]
    assert (e.city, e.state_name, e.state_uf) == (job["city"], job["state"], None)
    assert e.location_text == f'{job["city"]} / {job["state"]}'
    assert e.work_mode_hint in {"on-site", "hybrid", "remote"}
    assert e.contract_hint == job["type"]
    assert e.url == job["jobUrl"]
    assert e.published_at == datetime.fromisoformat(job["publishedDate"].replace("Z", "+00:00"))
    assert e.published_at.tzinfo is not None
    assert e.date_precision == "exata" and e.relative_date_text is None
    assert (e.salary_min_num, e.salary_max_num, e.salary_is_predicted) == (None, None, False)
    assert e.snippet == make_snippet(job["description"]) and len(e.snippet) <= 300
    assert e.text_for_rules.startswith(e.title) and len(e.text_for_rules) > 300


def test_extract_remota_sem_cidade():
    job = next(j for j in exemplo("remoto_br.json")["data"] if not j["city"])
    e = gupy.GupyCollector(None).extract(job)
    assert (e.city, e.state_name, e.location_text) == (None, None, None)
    assert e.work_mode_hint == "remote"


def test_cq_sp02_04_so_campos_que_existem_no_exemplo():
    usados = {"id", "name", "careerPageName", "city", "state", "workplaceType", "type", "description",
              "jobUrl", "publishedDate"}
    for nome in ("rj.json", "remoto_br.json"):
        for job in exemplo(nome)["data"]:
            assert usados <= set(job), set(usados) - set(job)


@pytest.mark.parametrize("entrada, saida", [
    ("<p>Vaga para <b>assistente</b> &amp; recepção</p>", "Vaga para assistente & recepção"),
    ("<br/>", None),
    (None, None),
])
def test_cq_sp02_06_exemplos_do_trecho(entrada, saida):
    assert make_snippet(entrada) == saida


def test_cq_sp02_06_trecho_longo_fica_em_300_com_reticencias():
    texto = ("palavra " * 60).strip()          # 479 caracteres com espaços
    s = make_snippet(texto)
    assert len(s) <= 300 and s.endswith("...") and not s[:-3].endswith(" ")
    sem_espaco = make_snippet("a" * 400)
    assert sem_espaco == "a" * 297 + "..."
