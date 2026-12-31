"""Teste de arquitetura (DOC-08 T1.4): CQ-01-01, CQ-04-02, CQ-04-03.

Lê os imports com `ast`, sem executar nada. Cada regra tem um caso sabotado que DEVE ser pego.
"""
from __future__ import annotations

import ast
import re
import tomllib
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]

# CQ-01-01: nenhum SDK de modelo de IA (AD-01)
AI_PACKAGES = {
    "anthropic", "openai", "cohere", "mistralai", "groq", "together", "replicate", "ollama",
    "google.generativeai", "google.genai", "vertexai", "langchain", "langchain_core", "langchain_openai",
    "llama_index", "transformers", "huggingface_hub", "litellm", "sentence_transformers",
}


def imports_of(path: Path) -> list[tuple[str, int]]:
    """(módulo importado, nível relativo) de cada import do arquivo."""
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    out = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            out += [(a.name, 0) for a in node.names]
        elif isinstance(node, ast.ImportFrom):
            base = node.module or ""
            out.append((base, node.level))
            if node.level and not base:  # "from . import x"
                out += [(a.name, node.level) for a in node.names]
    return out


def ai_violations(root: Path) -> list[str]:
    found = []
    for py in (root / "collector").rglob("*.py"):
        for mod, _ in imports_of(py):
            if any(mod == p or mod.startswith(p + ".") for p in AI_PACKAGES):
                found.append(f"{py.relative_to(root)}: {mod}")
    pyproject = root / "pyproject.toml"
    if pyproject.is_file():
        project = tomllib.loads(pyproject.read_text(encoding="utf-8")).get("project", {})
        deps = list(project.get("dependencies", []))
        for extra in project.get("optional-dependencies", {}).values():
            deps += extra
        for dep in deps:
            name = re.split(r"[<>=!~\[; ]", dep, maxsplit=1)[0].lower().replace("-", "_")
            if name in {p.replace(".", "_") for p in AI_PACKAGES} or name.startswith("langchain"):
                found.append(f"pyproject.toml: {dep}")
    return found


def collector_web_violations(root: Path) -> list[str]:
    """CQ-04-02: collector/ não importa de web/, e web/ não importa de collector/."""
    found = []
    for py in (root / "collector").rglob("*.py"):
        for mod, _ in imports_of(py):
            if mod == "web" or mod.startswith("web."):
                found.append(f"{py.relative_to(root)}: {mod}")
    web = root / "web"
    if web.is_dir():
        pattern = re.compile(r"""(?:from\s+|import\s*\(?\s*|require\s*\(\s*)['"][^'"]*\bcollector\b""")
        for f in web.rglob("*"):
            if f.suffix in {".ts", ".tsx", ".js", ".jsx", ".mjs"} and "node_modules" not in f.parts:
                if pattern.search(f.read_text(encoding="utf-8", errors="ignore")):
                    found.append(str(f.relative_to(root)))
    return found


def source_to_source_violations(root: Path) -> list[str]:
    """CQ-04-03: um módulo de fonte não importa outro módulo de fonte."""
    sources_dir = root / "collector" / "sources"
    names = {p.stem for p in sources_dir.glob("*.py") if p.stem != "__init__"}
    found = []
    for py in sources_dir.glob("*.py"):
        if py.stem == "__init__":
            continue
        for mod, level in imports_of(py):
            if level:
                target = mod.split(".")[0] if mod else ""
            elif mod.startswith("collector.sources."):
                target = mod.split(".")[2]
            else:
                continue
            if target in names and target != py.stem:
                found.append(f"{py.relative_to(root)}: {mod or '.'}")
    return found


CHECKS = [ai_violations, collector_web_violations, source_to_source_violations]


@pytest.mark.parametrize("check", CHECKS, ids=lambda c: c.__name__)
def test_repositorio_sem_violacao(check):
    assert check(ROOT) == []


# ---------- sabotagem: um import proibido de propósito DEVE ser pego ----------


def _repo(tmp_path: Path, files: dict[str, str]) -> Path:
    for rel, text in files.items():
        p = tmp_path / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")
    return tmp_path


@pytest.mark.parametrize("texto", ["import anthropic\n", "from openai import OpenAI\n",
                                   "import google.generativeai as genai\n"])
def test_cq_01_01_pega_sdk_de_ia(tmp_path, texto):
    root = _repo(tmp_path, {"collector/normalize/area.py": texto})
    assert ai_violations(root)


def test_cq_01_01_pega_sdk_de_ia_no_pyproject(tmp_path):
    root = _repo(tmp_path, {"collector/x.py": "", "pyproject.toml":
                            '[project]\nname = "x"\ndependencies = ["httpx", "openai>=1.0"]\n'})
    assert ai_violations(root) == ["pyproject.toml: openai>=1.0"]


def test_cq_04_02_pega_collector_importando_web(tmp_path):
    root = _repo(tmp_path, {"collector/run.py": "from web.lib import x\n"})
    assert collector_web_violations(root)


def test_cq_04_02_pega_web_importando_collector(tmp_path):
    root = _repo(tmp_path, {"collector/run.py": "", "web/app/page.tsx": "import x from '../../collector/run'\n"})
    assert collector_web_violations(root)


@pytest.mark.parametrize("texto", ["from collector.sources.adzuna import parse\n",
                                   "from .adzuna import parse\n", "from . import adzuna\n"])
def test_cq_04_03_pega_fonte_importando_outra(tmp_path, texto):
    root = _repo(tmp_path, {"collector/sources/__init__.py": "", "collector/sources/adzuna.py": "",
                            "collector/sources/gupy.py": texto})
    assert source_to_source_violations(root)


def test_cq_04_03_fonte_pode_importar_o_comum(tmp_path):
    root = _repo(tmp_path, {"collector/sources/__init__.py": "", "collector/sources/gupy.py":
                            "from collector.http import SourceHttp\nfrom collector.models import RawJob\n"})
    assert source_to_source_violations(root) == []


def test_cq_sp04_05_so_a_gravacao_da_vaga_escreve_em_jobs():
    """Só a gravação da vaga (SP-04) escreve em jobs; a retenção (DOC-05 §4) só apaga."""
    write = re.compile(r"(insert\s+into|update|delete\s+from)\s+jobs\b", re.IGNORECASE)
    found = {p.relative_to(ROOT).as_posix(): {m.lower().split()[0] for m in write.findall(p.read_text(encoding="utf-8"))}
             for p in (ROOT / "collector").rglob("*.py")
             if "tests" not in p.parts and write.search(p.read_text(encoding="utf-8"))}
    assert set(found) == {"collector/normalize/repo.py", "collector/retencao.py"}
    assert found["collector/retencao.py"] == {"delete"}