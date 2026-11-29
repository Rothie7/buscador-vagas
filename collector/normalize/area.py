"""R1. Área (SP-03 R1): a primeira regra que decide vence, e area_rule diz qual foi."""
from __future__ import annotations

import re

from collector.normalize.dicts import Dicts
from collector.normalize.text import norm

RESERVE = ("Outras", "reserva")


def area(role: str, title: str | None, source_category: str | None, search_area: str | None,
         d: Dicts) -> tuple[str, str]:
    # 1. o cargo canônico tem área em cargos.yaml
    for r in d.roles:
        if r.canonical == role and r.area:
            return r.area, "dicionario"
    # 2. palavra-chave inteira no título; desempate: a mais longa, depois a primeira área do arquivo
    t = norm(title)
    best: tuple[int, int, str] | None = None
    for idx, a in enumerate(d.areas):
        for kw in a.keywords:
            if kw and re.search(rf"\b{re.escape(kw)}\b", t):
                cand = (-len(kw), idx, a.name)
                if best is None or cand < best:
                    best = cand
    if best is not None:
        return best[2], "palavra_chave"
    # 3. categoria da fonte
    if source_category:
        for a in d.areas:
            if source_category in a.source_categories:
                return a.name, "fonte"
    # 4. área do termo de busca
    if search_area and search_area in d.area_names:
        return search_area, "busca"
    return RESERVE
