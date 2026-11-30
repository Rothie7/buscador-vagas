"""SP-03: cada tabela de exemplos copiada linha a linha (CQ-SP03-02), com o dicionário fixo
de collector/tests/dados/ (CQ-SP03-09)."""
from __future__ import annotations

from dataclasses import replace
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path

import pytest

from collector.models import Extracted
from collector.normalize.area import area
from collector.normalize.contract import contract
from collector.normalize.dates import published
from collector.normalize.dicts import load_dicts
from collector.normalize.pipeline import Discard, Normalized, normalize_raw
from collector.normalize.region import Location, region
from collector.normalize.role import canonical_role
from collector.normalize.salary import salary
from collector.normalize.seniority import seniority
from collector.normalize.text import limpar_titulo, norm
from collector.normalize.work_mode import work_mode

D = load_dicts(Path(__file__).parent / "dados")


def ts(s):
    return datetime.fromisoformat(s).replace(tzinfo=timezone.utc)


def ext(**over):
    base = dict(title="Vaga", company="Empresa", city=None, state_name=None, state_uf=None, location_text=None,
                work_mode_hint=None, contract_hint=None, salary_min_num=None, salary_max_num=None,
                salary_period_hint=None, salary_is_predicted=False, source_category=None, snippet=None,
                text_for_rules="", url="https://exemplo.invalid/v/1", published_at=None,
                relative_date_text=None, date_precision="exata")
    base.update(over)
    return Extracted(**base)


# ---------- §3 texto normalizado ----------

@pytest.mark.parametrize("entrada, saida", [
    ("Auxiliar Administrativo(a) - PCD", "auxiliar administrativo"),
    ("Analista de Marketing (Cód. 1234)", "analista de marketing"),
    ("Desenvolvedor C#/.NET", "desenvolvedor c#/ net"),
])
def test_s3_norm_limpar_titulo(entrada, saida):
    assert norm(limpar_titulo(entrada)) == saida


# ---------- R1 área ----------

@pytest.mark.parametrize("titulo, categoria, busca, area_esperada, regra", [
    ("Assistente Administrativo", None, "Atendimento", "Administrativo", "dicionario"),
    ("Analista de Social Media Jr", None, "Atendimento", "Marketing e comunicação", "palavra_chave"),
    ("Operador de Empilhadeira", "Logistics & Warehouse Jobs", "Transporte", "Logística", "fonte"),
    ("Colaborador Loja 12", None, "Varejo", "Varejo", "busca"),
])
def test_r1(titulo, categoria, busca, area_esperada, regra):
    assert area(canonical_role(titulo, D), titulo, categoria, busca, D) == (area_esperada, regra)


def test_r1_reserva():
    assert area("Outro", "Mágico de Festas", None, None, D) == ("Outras", "reserva")


def test_r1_desempate_palavra_mais_longa():
    # «vendedor» (8) e «marketing» (9): vence a mais longa
    assert area("Outro", "Vendedor de Marketing", None, None, D) == ("Marketing e comunicação", "palavra_chave")


# ---------- R2 cargo canônico ----------

@pytest.mark.parametrize("titulo, cargo", [
    ("Assistente Administrativo Jr", "assistente administrativo"),
    ("Auxiliar Administrativo(a) - PCD", "auxiliar administrativo"),
    ("Assist. Administrativo", "assistente administrativo"),      # ratio 91,3
    ("Gerente de Vendas", "gerente de vendas"),
    ("Ajudante de Motorista", "Outro"),                            # ratio com «motorista» = 60
    ("Mágico de Festas", "Outro"),
])
def test_r2(titulo, cargo):
    assert canonical_role(titulo, D) == cargo


# ---------- R3 modalidade ----------

@pytest.mark.parametrize("titulo, texto, escopo, filtro, modalidade", [
    ("Analista de Marketing (Remoto)", "", "rj", False, "remoto"),
    ("Vendedor", "Modelo híbrido, 3x presencial", "rj", False, "hibrido"),
    ("Atendente", "Vaga presencial ou home office", "rj", False, "nao_informada"),
    ("Técnico de Suporte", "Atendimento com acesso remoto aos clientes", "rj", False, "nao_informada"),
    ("Recepcionista", "Horário comercial", "rj", False, "nao_informada"),
    ("Analista de Conteúdo", "Produção de textos para blog", "remoto_br", True, "remoto"),
    ("Analista de Conteúdo", "Produção de textos para blog", "remoto_br", False, "nao_informada"),
    ("Designer", "Modelo híbrido no Centro", "remoto_br", True, "hibrido"),
])
def test_r3(titulo, texto, escopo, filtro, modalidade):
    assert work_mode(None, titulo, texto, "gupy", escopo, filtro, D) == modalidade


def test_r3_dica_da_fonte_vem_primeiro():
    assert work_mode("hybrid", "Vaga remota", "", "gupy", "rj", False, D) == "hibrido"
    assert work_mode("valor-desconhecido", "Vaga remota", "", "gupy", "rj", False, D) == "remoto"


# ---------- R4 contrato ----------

@pytest.mark.parametrize("titulo, texto, contrato", [
    ("Estágio em RH", "", "estagio"),
    ("Desenvolvedor", "Contratação CLT ou PJ", "clt"),
    ("Designer", "PJ ou CLT, a combinar", "pj"),
    ("Motorista", "", "nao_informado"),
])
def test_r4(titulo, texto, contrato):
    assert contract(None, titulo, texto, "gupy", D) == contrato


def test_r4_dica_da_fonte():
    assert contract("vacancy_legal_entity", "Vaga CLT", "", "gupy", D) == "pj"
    assert contract("valor-desconhecido", "Vaga", "CLT", "gupy", D) == "clt"   # dica sem mapa: segue para as regex


# ---------- R5 senioridade ----------

@pytest.mark.parametrize("titulo, nivel", [
    ("Analista Financeiro Pl", "pleno"),
    ("Assistente Administrativo II", "pleno"),
    ("Coordenadora de Vendas", "lideranca"),
    ("Auxiliar de Limpeza", "nao_informada"),
])
def test_r5(titulo, nivel):
    assert seniority(titulo) == nivel


# ---------- R6 salário ----------

D2 = Decimal


@pytest.mark.parametrize("texto, minimo, maximo, periodo, txt", [
    ("Salário: R$ 5.000", D2("5000"), D2("5000"), "mes", None),
    ("Faixa salarial de R$ 3.001 a R$ 4.000", D2("3001"), D2("4000"), "mes", None),
    ("Salário até R$ 2.000,00", None, D2("2000.00"), "mes", None),
    ("Remuneração a partir de R$ 1.800", D2("1800"), None, "mes", None),
    ("Salário R$ 25/hora", D2("25"), D2("25"), "hora", None),
    ("Salário a combinar", None, None, None, "A combinar"),
    ("Vale-refeição de R$ 30 por dia", None, None, None, None),
    ("Salário R$ 2.000 + bônus de R$ 500", None, None, None, None),
])
def test_r6(texto, minimo, maximo, periodo, txt):
    s = salary(None, None, None, False, "Vaga", texto)
    assert (s.min, s.max, s.period, s.text) == (minimo, maximo, periodo, txt)


def test_r6_salario_previsto_da_adzuna_e_ignorado():
    s = salary(D2("48000"), None, None, True, "Vaga", "")
    assert (s.min, s.max, s.period, s.text) == (None, None, None, None)


# ---------- R7 localidade e região ----------

@pytest.mark.parametrize("modalidade, cidade, uf, escopo, esperado", [
    ("presencial", "Duque de Caxias", "RJ", "rj", Location("Duque de Caxias", "RJ", "Baixada Fluminense", None)),
    ("hibrido", "São Paulo", "SP", "rj", "fora_do_rj"),
    ("remoto", "São Paulo", "SP", "remoto_br", Location("São Paulo", "SP", "Remoto", None)),
    ("nao_informada", "Niterói", None, "rj", Location("Niterói", "RJ", "Leste Metropolitano", None)),
    ("presencial", None, "RJ", "rj", Location(None, "RJ", "Não identificada", None)),
    ("presencial", None, None, "remoto_br", "fora_do_rj"),
])
def test_r7(modalidade, cidade, uf, escopo, esperado):
    assert region(cidade, uf, None, None, modalidade, escopo, D) == esperado


def test_r7_desempate_homonimo_vence_o_rj():
    assert region("Bom Jardim", None, None, None, "presencial", "rj", D).region == "Médio Paraíba"


def test_r7_cidade_de_outra_uf_sem_uf_e_descartada():
    assert region("Campinas", None, None, None, "presencial", "rj", D) == "fora_do_rj"


def test_r7_nome_do_estado_por_extenso_e_grafia_do_ibge():
    assert region("NITEROI", None, "Rio de Janeiro", None, "presencial", "rj", D).city == "Niterói"
    assert region("Cuiabá", None, "Mato Grosso", None, "presencial", "rj", D) == "fora_do_rj"


def test_r7_nao_identificada_guarda_o_texto_da_fonte():
    loc = region("Centro", "RJ", None, "Centro, RJ", "presencial", "rj", D)
    assert (loc.region, loc.location_text) == ("Não identificada", "Centro, RJ")


# ---------- R8 data de publicação ----------

@pytest.mark.parametrize("last_seen, texto, esperado", [
    ("2026-11-30T06:20:00", "há 2 dias", "2026-11-28T06:20:00"),
    ("2026-12-03T06:20:00", "há 5 dias", "2026-11-28T06:20:00"),
    ("2026-11-30T06:20:00", "ontem", "2026-11-29T06:20:00"),
])
def test_r8_relativa_conta_de_last_seen(last_seen, texto, esperado):
    first = ts("2026-11-30T06:20:00")
    assert published(None, texto, "relativa", first, ts(last_seen)) == (ts(esperado), "relativa")


def test_r8_tabela_da_fonte():
    first, last = ts("2026-11-20T06:00:00"), ts("2026-11-30T06:00:00")
    assert published(ts("2026-11-25T10:00:00"), None, "exata", first, last) == (ts("2026-11-25T10:00:00"), "exata")
    assert published(ts("2026-11-25T10:00:00"), None, "atualizacao", first, last)[1] == "atualizacao"
    assert published(None, "hoje", "relativa", first, last) == (last, "relativa")
    assert published(None, "há 3 horas", "relativa", first, last) == (ts("2026-11-30T03:00:00"), "relativa")
    assert published(None, "há mais de 30 dias", "relativa", first, last) == (ts("2026-10-31T06:00:00"), "relativa")
    assert published(None, None, "exata", first, last) == (first, "primeira_vez_vista")


def test_r8_borda_data_no_futuro():
    first, last = ts("2026-11-20T06:00:00"), ts("2026-11-30T06:00:00")
    assert published(ts("2026-11-30T07:30:00"), None, "exata", first, last) == (first, "primeira_vez_vista")


# ---------- §5 descartes e o caminho inteiro ----------

FIRST, LAST = ts("2026-11-28T09:00:00"), ts("2026-11-29T09:00:00")


def run(e, scope="rj", filtro=True, source="gupy", search_area="Administrativo"):
    return normalize_raw(source, e, search_area, scope, FIRST, LAST, D, filtro)


@pytest.mark.parametrize("e, motivo", [
    (ext(url=None), "sem_link"),
    (ext(url="  "), "sem_link"),
    (ext(title=""), "sem_titulo"),
    (ext(city="São Paulo", state_uf="SP"), "fora_do_rj"),
    (ext(city="Campinas"), "fora_do_rj"),
    (ext(contract_hint="vacancy_type_talent_pool", state_uf="RJ"), "banco_de_talentos"),
    (ext(title="1. BANCO DE TALENTOS PESSOA ASSISTENTE ADM", state_uf="RJ"), "banco_de_talentos"),
    (ext(title="Auxiliar - Banco de Talentos", city="São Paulo", state_uf="SP"), "banco_de_talentos"),
])
def test_s5_descartes(e, motivo):
    assert run(e) == Discard(motivo)


def test_s5_remota_de_busca_nacional_sem_local_e_descartada_sem_filtro():
    assert run(ext(title="Analista"), scope="remoto_br", filtro=False) == Discard("fora_do_rj")


def test_caminho_inteiro_uma_vaga_gupy_rj():
    e = ext(title="Assistente Administrativo Jr", city="Duque de Caxias", state_name="Rio de Janeiro",
            work_mode_hint="on-site", contract_hint="vacancy_type_effective",
            text_for_rules="Assistente Administrativo Jr Salário: R$ 2.500", published_at=ts("2026-11-28T12:00:00"))
    n = run(e)
    assert isinstance(n, Normalized)
    assert (n.area, n.area_rule, n.role_canonical) == ("Administrativo", "dicionario", "assistente administrativo")
    assert (n.work_mode, n.contract, n.seniority) == ("presencial", "clt", "junior")
    assert (n.salary_min, n.salary_max, n.salary_period) == (D2("2500"), D2("2500"), "mes")
    assert (n.city, n.state, n.region) == ("Duque de Caxias", "RJ", "Baixada Fluminense")
    assert (n.published_at, n.date_precision) == (ts("2026-11-28T12:00:00"), "exata")


def test_cq_sp03_05_sem_regra_fica_a_reserva():
    n = run(ext(title="Mágico de Festas", state_uf="RJ"), search_area="Nenhuma")
    assert (n.area, n.area_rule, n.role_canonical, n.contract, n.seniority, n.work_mode) == (
        "Outras", "reserva", "Outro", "nao_informado", "nao_informada", "nao_informada")
    assert (n.salary_min, n.salary_max, n.salary_period, n.salary_text) == (None, None, None, None)


def test_cq_sp03_06_mesmo_bruto_mesmo_resultado():
    e = ext(title="Vendedor Externo", text_for_rules="Salário a combinar, modelo híbrido", state_uf="RJ")
    assert run(e) == run(replace(e)) == run(e)


def test_cq_sp03_09_os_testes_nao_leem_config():
    assert D.region_names == {"Capital", "Baixada Fluminense", "Leste Metropolitano", "Médio Paraíba"}
