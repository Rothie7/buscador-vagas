"""Busca de segredos no repositório público (DOC-06 CQ-06-01 e CQ-06-05).

Uso: python -m collector.segredos   (sai com 1 e lista os achados, se houver)
Lê os arquivos que o git versionaria (rastreados e novos, fora do .gitignore).
"""
from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

PATTERNS: dict[str, re.Pattern[str]] = {
    "conexão Postgres": re.compile(r"postgres(ql)?://"),
    # JWT tem três partes separadas por ponto; um base64 de JSON solto (o link da Gupy) não é JWT
    "JWT": re.compile(r"eyJ[A-Za-z0-9_-]{10,}\.eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}"),
    "e-mail": re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+\.[A-Za-z.]{2,}"),
    # separador obrigatório antes dos 4 últimos dígitos: sem ele, qualquer número de
    # 10 ou 11 dígitos casaria (o batch_id 12043338771 de DOC-03, por exemplo)
    "telefone": re.compile(r"(?<!\d)\(?\d{2}\)?[ .-]?9?\d{4}[ .-]\d{4}(?!\d)"),
}
ALLOWED = {
    "e-mail": ("@exemplo.invalid",),
    "telefone": ("0000-0000",),
}
# o .env.example só tem marcadores como <senha>
SKIP_PATTERN_IN = {"conexão Postgres": {".env.example"}}


def find_in_text(text: str, rel: str = "") -> list[tuple[str, str]]:
    found = []
    for name, pattern in PATTERNS.items():
        if Path(rel).name in SKIP_PATTERN_IN.get(name, set()):
            continue
        for m in pattern.finditer(text):
            hit = m.group(0)
            if any(ok in hit for ok in ALLOWED.get(name, ())):
                continue
            found.append((name, hit))
    return found


def repo_files(root: Path = ROOT) -> list[Path]:
    out = subprocess.run(
        ["git", "ls-files", "--cached", "--others", "--exclude-standard", "-z"],
        cwd=root, capture_output=True, check=True,
    ).stdout.decode("utf-8")
    return [root / p for p in out.split("\0") if p]


def scan(root: Path = ROOT) -> list[str]:
    findings = []
    for path in repo_files(root):
        try:
            text = path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, FileNotFoundError):
            continue  # binário ou apagado
        rel = path.relative_to(root).as_posix()
        for line_no, line in enumerate(text.splitlines(), 1):
            for name, hit in find_in_text(line, rel):
                findings.append(f"{rel}:{line_no}: {name}: {hit[:12]}...")
    return findings


def main() -> int:
    findings = scan()
    for f in findings:
        print(f)
    print(f"{len(findings)} achado(s)")
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
