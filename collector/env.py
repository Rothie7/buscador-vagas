"""Leitura da DATABASE_URL: do ambiente e, se ausente, do .env da raiz (SP-01 CQ-SP01-11)."""
from __future__ import annotations

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MISSING_MESSAGE = "DATABASE_URL ausente: defina no ambiente ou no .env"


class MissingDatabaseUrl(Exception):
    pass


def _read_dotenv(path: Path) -> dict[str, str]:
    values: dict[str, str] = {}
    if not path.is_file():
        return values
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        values[key.strip()] = value.strip().strip('"').strip("'")
    return values


def database_url(environ: dict[str, str] | None = None, dotenv: Path | None = None) -> str:
    env = os.environ if environ is None else environ
    url = env.get("DATABASE_URL", "").strip()
    if not url:
        url = _read_dotenv(dotenv or ROOT / ".env").get("DATABASE_URL", "")
    if not url:
        raise MissingDatabaseUrl(MISSING_MESSAGE)
    return url
