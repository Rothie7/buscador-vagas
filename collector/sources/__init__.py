"""Registro das fontes. Cada fonte é um módulo isolado neste pacote (AD-06; CQ-04-03).

Para ligar uma fonte nova: crie sources/<nome>.py com uma classe que siga
collector.models.Collector (SP-01 §3) e declare REMOTO_POR_FILTRO (SP-02 CQ-SP02-07);
depois acrescente a fábrica dela em FACTORIES.
"""
from __future__ import annotations

from collector.run import Factory
from collector.sources import gupy, infojobs, linkedin, solides, teste

# nome da fonte -> função que recebe a config da fonte e a da coleta e devolve o coletor
FACTORIES: dict[str, Factory] = {
    "gupy": gupy.factory,
    "solides": solides.factory,
    "infojobs": infojobs.factory,
    "linkedin": linkedin.factory,
    "teste": teste.factory,   # só roda com --fonte-de-teste (DOC-08 §2)
}

# nome da fonte -> módulo, com extract(payload) e REMOTO_POR_FILTRO, para a normalização
MODULES = {"gupy": gupy, "solides": solides, "infojobs": infojobs, "linkedin": linkedin, "teste": teste}
