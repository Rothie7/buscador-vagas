"""Texto normalizado (SP-03 §3)."""
from __future__ import annotations

import re
import unicodedata

_NOT_KEPT = re.compile(r"[^\w/+#]|_")
_SPACES = re.compile(r"\s+")


def strip_accents(s: str) -> str:
    return "".join(ch for ch in unicodedata.normalize("NFKD", s) if not unicodedata.combining(ch))


def norm(s: str | None) -> str:
    """Minúsculas, sem acento, só letra, dígito, '/', '+' e '#', espaços colapsados."""
    if not s:
        return ""
    s = strip_accents(s.lower())
    s = _NOT_KEPT.sub(" ", s)
    return _SPACES.sub(" ", s).strip()


def fold(s: str | None) -> str:
    """Minúsculas e sem acento, mantendo a pontuação (para ler salário e datas)."""
    return strip_accents((s or "").lower())


_GENDER = re.compile(r"(?<=\w)(\((?:a|o)\)|/(?:a|o)\b)", re.IGNORECASE)
_PAREN_WITH_DIGIT = re.compile(r"\([^)]*\d[^)]*\)")
_TAIL = re.compile(r"\s*[-|]\s*(exclusiva para pcd|vaga afirmativa|banco de talentos|pcd)\b", re.IGNORECASE)


def limpar_titulo(t: str | None) -> str:
    """Tira (a), (o), /a, /o colados; parênteses com dígito; e, depois de - ou |, as marcas de vaga."""
    if not t:
        return ""
    t = _GENDER.sub("", t)
    t = _PAREN_WITH_DIGIT.sub(" ", t)
    t = _TAIL.sub(" ", t)
    return t
