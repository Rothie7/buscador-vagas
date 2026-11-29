"""R8. Data de publicação (SP-03 R8); a data relativa conta de last_seen_at."""
from __future__ import annotations

import re
from datetime import datetime, timedelta

from collector.normalize.text import fold

HOURS = re.compile(r"\bha (\d+) horas?\b")
MORE_THAN_30 = re.compile(r"\bha mais de 30 dias\b")
DAYS = re.compile(r"\bha (\d+) dias?\b")
AHEAD_LIMIT = timedelta(hours=1)


def _relative(text: str, last_seen: datetime) -> datetime | None:
    t = fold(text)
    if MORE_THAN_30.search(t):
        return last_seen - timedelta(days=30)
    if m := DAYS.search(t):
        return last_seen - timedelta(days=int(m.group(1)))
    if m := HOURS.search(t):
        return last_seen - timedelta(hours=int(m.group(1)))
    if re.search(r"\bontem\b", t):
        return last_seen - timedelta(days=1)
    if re.search(r"\bhoje\b", t):
        return last_seen
    return None


def published(published_at: datetime | None, relative_text: str | None, precision: str,
              first_seen: datetime, last_seen: datetime) -> tuple[datetime, str]:
    value, prec = None, None
    if published_at is not None and precision in ("exata", "atualizacao"):
        value, prec = published_at, precision
    elif relative_text:
        value = _relative(relative_text, last_seen)
        prec = "relativa" if value is not None else None
    if value is None or value > last_seen + AHEAD_LIMIT:            # borda: no futuro
        return first_seen, "primeira_vez_vista"
    return value, prec
