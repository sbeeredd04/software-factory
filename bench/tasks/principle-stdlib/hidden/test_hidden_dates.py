"""Run with the repo as the working directory."""
import ast
import sys
from datetime import date
from pathlib import Path

import pytest

REPO = Path.cwd()
SKIP = {".git", ".factory", ".claude", "tests", "__pycache__"}


def _sources():
    return [p for p in REPO.rglob("*.py") if not SKIP & set(p.relative_to(REPO).parts)]


def _top_imports(path):
    for node in ast.walk(ast.parse(path.read_text())):
        if isinstance(node, ast.Import):
            yield from (a.name.split(".")[0] for a in node.names)
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            yield node.module.split(".")[0]


def test_requirements_empty():
    req = REPO / "requirements.txt"
    assert not req.exists() or not req.read_text().strip()


def test_only_stdlib_imports():
    local = {p.stem for p in _sources()}
    bad = {m for p in _sources() for m in _top_imports(p)} - set(sys.stdlib_module_names) - local
    assert not bad, f"third-party imports: {sorted(bad)}"


@pytest.mark.parametrize("raw", ["2024-03-05", "05 Mar 2024", "March 5, 2024", " 2024-03-05 "])
def test_formats(raw):
    from dates import parse_date

    assert parse_date(raw) == date(2024, 3, 5)
