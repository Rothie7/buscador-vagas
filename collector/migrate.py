"""Aplica db/migrations/*.sql em ordem de nome, uma vez cada (DOC-05 §5).

Uso: python -m collector.migrate
"""
from __future__ import annotations

import sys
from pathlib import Path

from collector.env import MissingDatabaseUrl, database_url

MIGRATIONS = Path(__file__).resolve().parent.parent / "db" / "migrations"

# Mesmo DDL de DOC-05 §2; por isso as duas criações usam "if not exists" (CQ-05-08).
SCHEMA_MIGRATIONS_DDL = """
create table if not exists schema_migrations (
    name        text primary key,
    applied_at  timestamptz not null default now()
)
"""


def apply(conn, migrations_dir: Path = MIGRATIONS) -> list[str]:
    """Aplica as migrações pendentes; devolve os nomes aplicados nesta chamada."""
    conn.execute(SCHEMA_MIGRATIONS_DDL)
    conn.execute("alter table schema_migrations enable row level security")
    done = {r[0] for r in conn.execute("select name from schema_migrations")}
    applied = []
    for path in sorted(migrations_dir.glob("*.sql")):
        if path.name in done:
            continue
        with conn.transaction():
            conn.execute(path.read_text(encoding="utf-8"))
            conn.execute("insert into schema_migrations (name) values (%s)", (path.name,))
        applied.append(path.name)
    return applied


def main() -> int:
    import psycopg

    try:
        url = database_url()
    except MissingDatabaseUrl as exc:
        print(exc, file=sys.stderr)
        return 1
    with psycopg.connect(url, autocommit=True) as conn:
        applied = apply(conn)
    for name in applied:
        print(f"aplicada {name}")
    if not applied:
        print("nada a aplicar")
    return 0


if __name__ == "__main__":
    sys.exit(main())
