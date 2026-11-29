"""Busca de segredos (DOC-06 CQ-06-01 e CQ-06-05).

Os casos que casam são montados juntando pedaços, porque escritos por inteiro seriam
achados pela própria busca neste arquivo (DOC-06 CQ-06-05).
"""
from __future__ import annotations

import re

import pytest

from collector import segredos

CELULAR = "(21) " + "99999-1234"
FIXO = "21 " + "3333-4444"
EMAIL = "contato" + "@empresa.com.br"
CONEXAO = "postgres" + "ql://usuario:senha@host:5432/postgres"
JWT = "ey" + "JhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiIxMjM0NTY3ODkwIn0.dozjgNryP4J3jVmNHl0w5N_XgL0n3I9PlFUP0THsR8U"


@pytest.mark.parametrize("texto, padrao", [
    (CELULAR, "telefone"), (FIXO, "telefone"), (EMAIL, "e-mail"), (CONEXAO, "conexão Postgres"), (JWT, "JWT"),
])
def test_cq_06_05_casa(texto, padrao):
    assert padrao in {name for name, _ in segredos.find_in_text(texto)}


@pytest.mark.parametrize("texto", [
    "12043338771",               # o batch_id de DOC-03
    "1204333877",                # 10 dígitos: a sabotagem do separador opcional deixa este vermelho
    "2026-11-28",
    "0000-0000",
    "R$ 1.800-2.500",
    "@pytest.mark.parametrize",
    "pessoa@exemplo.invalid",    # o marcador da anonimização (SP-02 CQ-SP02-05)
    "https://x.gupy.io/job/eyJqb2JJZCI6MTI4NDA2NzEsInNvdXJjZSI6Imd1cHlfcG9ydGFsIn0",  # base64 de JSON, não JWT
])
def test_cq_06_05_nao_casa(texto):
    assert segredos.find_in_text(texto) == []


def test_conexao_permitida_so_no_env_example():
    assert segredos.find_in_text(CONEXAO, ".env.example") == []
    assert segredos.find_in_text(CONEXAO, "config/buscas.yaml") != []


def test_sabotagem_separador_opcional_e_pega():
    """Com o separador tornado opcional, um número de 10 dígitos passaria a casar."""
    sabotado = re.compile(segredos.PATTERNS["telefone"].pattern.replace(r"[ .-]\d{4}(?!\d)", r"[ .-]?\d{4}(?!\d)"))
    assert sabotado.pattern != segredos.PATTERNS["telefone"].pattern
    assert sabotado.search("1204333877")
    assert not segredos.PATTERNS["telefone"].search("1204333877")


def test_cq_06_01_repositorio_limpo():
    assert segredos.scan() == []
