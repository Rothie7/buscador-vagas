"""R7. Localidade e região (SP-03 R7)."""
from __future__ import annotations

from dataclasses import dataclass

from collector.normalize.dicts import Dicts
from collector.normalize.text import norm

REMOTE = "Remoto"
UNKNOWN = "Não identificada"
OUT = "fora_do_rj"


@dataclass(frozen=True)
class Location:
    city: str | None
    state: str | None
    region: str
    location_text: str | None


def uf_of(state_uf: str | None, state_name: str | None, d: Dicts) -> str | None:
    ufs = set(d.states.values())
    if state_uf and state_uf.strip().upper() in ufs:
        return state_uf.strip().upper()
    if state_name:
        return d.states.get(norm(state_name))
    return None


def region(city: str | None, state_uf: str | None, state_name: str | None, location_text: str | None,
           work_mode: str, search_scope: str, d: Dicts) -> Location | str:
    """Devolve a Location, ou 'fora_do_rj' quando a vaga é descartada."""
    uf = uf_of(state_uf, state_name, d)
    c = norm(city)
    if work_mode == "remoto":                                      # 1
        return Location(city or None, uf, REMOTE, None if city else location_text)
    if uf is not None and uf != "RJ":                              # 2
        return OUT
    if c and c in d.rj_cities:                                     # 3 (vence o homônimo de outra UF)
        ibge, reg = d.rj_cities[c]
        return Location(ibge, "RJ", reg, None)
    if c and c in d.other_cities and uf is None:                   # 4
        return OUT
    if search_scope == "remoto_br":                                # 5
        return OUT
    return Location(None, uf, UNKNOWN, location_text)              # 6 [EM ABERTO: EA-10]
