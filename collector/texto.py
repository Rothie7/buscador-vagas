"""Limpeza de texto que as fontes compartilham (SP-02 CQ-SP02-06)."""
from __future__ import annotations

import html
import re

SNIPPET_MAX = 300
_TAG = re.compile(r"<[^>]+>")
_SPACES = re.compile(r"\s+")


def clean_html(text: str | None) -> str | None:
    """Tags viram espaço, entidades são decodificadas, espaços colapsados; vazio vira None."""
    if text is None:
        return None
    text = _TAG.sub(" ", text)
    text = html.unescape(text)
    text = _SPACES.sub(" ", text).strip()
    return text or None


def make_snippet(text: str | None) -> str | None:
    """Limpo; acima de 300, corta no último espaço até o 297 e soma «...» (no máximo 300)."""
    text = clean_html(text)
    if text is None or len(text) <= SNIPPET_MAX:
        return text
    cut = text[: SNIPPET_MAX - 3]
    space = cut.rfind(" ")
    if space > 0:
        cut = cut[:space]
    return cut.rstrip() + "..."
