"""Small git repos built in tmp_path for the diagnose, profile and audit tests.

They are built from Python, not committed as fixtures: the seeded repos carry dead links and
dead code on purpose, which the repo's own doc and lint checks would otherwise report.
"""

from __future__ import annotations

import subprocess
from pathlib import Path


def make_repo(root: Path, files: dict[str, str]) -> Path:
    """A git repo on main with the given files in one commit."""
    root.mkdir(parents=True, exist_ok=True)
    for rel, text in files.items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    for args in (("init", "-q", "-b", "main"), ("config", "user.email", "test@example.com"),
                 ("config", "user.name", "Test"), ("add", "-A"), ("commit", "-q", "-m", "init")):
        subprocess.run(["git", *args], cwd=root, check=True, capture_output=True)
    return root


def covered(root: Path, rels: list[str]) -> list[dict]:
    """`covered` entries for an audit draft, as a model that read each file would write them."""
    entries = []
    for rel in rels:
        lines = (root / rel).read_text(encoding="utf-8").split("\n")
        lines = lines[:-1] if lines and lines[-1] == "" else lines
        filled = [text for text in lines if text.strip()]
        entries.append({"path": rel, "lines": len(lines), "last": filled[-1] if filled else ""})
    return entries


def commit(root: Path, message: str = "change") -> None:
    subprocess.run(["git", "add", "-A"], cwd=root, check=True, capture_output=True)
    subprocess.run(["git", "commit", "-q", "-m", message], cwd=root, check=True, capture_output=True)


PYTHON_PYTEST = {
    "pyproject.toml": "[project]\nname = \"calc\"\nversion = \"0.1.0\"\n\n[tool.pytest.ini_options]\ntestpaths = [\"tests\"]\n",
    "calc.py": "def add(a, b):\n    return a + b\n",
    "tests/test_calc.py": "from calc import add\n\n\ndef test_add():\n    assert add(1, 2) == 3\n\n\ndef test_add_zero():\n    assert add(0, 0) == 0\n",
}

NODE_TEST = {
    "package.json": '{\n  "name": "calc",\n  "version": "0.1.0",\n  "scripts": {\n    "test": "node --test"\n  }\n}\n',
    "calc.js": "exports.add = (a, b) => a + b;\n",
    "test/calc.test.js": "const test = require('node:test');\nconst assert = require('node:assert');\n"
                         "const { add } = require('../calc.js');\n\ntest('add', () => { assert.strictEqual(add(1, 2), 3); });\n",
}


def line_of(root: Path, rel: str, needle: str) -> int:
    for number, line in enumerate((root / rel).read_text(encoding="utf-8").splitlines(), 1):
        if needle in line:
            return number
    raise AssertionError(f"{needle!r} not in {rel}")
