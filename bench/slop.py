"""Slop metrics for one trial: compare the original repo with the repo after the run.

Usage: python3 slop.py ORIG_DIR WORK_DIR   (prints one JSON object)

Counts only Python source outside tests and outside the factory's own state folders, so
the factory arm is not charged for its ticket files.
"""
from __future__ import annotations

import ast
import json
import sys
from pathlib import Path

SKIP_PARTS = {".git", ".factory", ".claude", "__pycache__", "tests"}


def sources(root: Path) -> dict[str, str]:
    """Map relative path to text for every counted .py file under root."""
    found = {}
    for path in sorted(root.rglob("*.py")):
        rel = path.relative_to(root)
        if SKIP_PARTS & set(rel.parts) or rel.name == "conftest.py":
            continue
        found[str(rel)] = path.read_text(errors="replace")
    return found


def code_lines(text: str) -> int:
    return sum(1 for line in text.splitlines() if line.strip() and not line.strip().startswith("#"))


class _Blank(ast.NodeTransformer):
    def visit_Constant(self, node: ast.Constant) -> ast.Constant:
        return ast.Constant(value=None)


def duplicate_bodies(texts: list[str]) -> int:
    """Function bodies (3+ statements) that equal another body once constants are blanked."""
    seen: dict[str, int] = {}
    for text in texts:
        try:
            tree = ast.parse(text)
        except SyntaxError:
            continue
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and len(node.body) > 2:
                key = ast.dump(ast.Module(body=[_Blank().visit(s) for s in node.body], type_ignores=[]))
                seen[key] = seen.get(key, 0) + 1
    return sum(n - 1 for n in seen.values() if n > 1)


def unused_imports(text: str) -> int:
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return 0
    imported = {
        alias.asname or alias.name.split(".")[0]
        for node in ast.walk(tree)
        if isinstance(node, (ast.Import, ast.ImportFrom))
        for alias in node.names
    }
    used = {n.id for n in ast.walk(tree) if isinstance(n, ast.Name)}
    exported = {
        elt.value
        for node in ast.walk(tree)
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "__all__" for t in node.targets)
        for elt in getattr(node.value, "elts", [])
        if isinstance(elt, ast.Constant)
    }
    return len(imported - used - exported - {"annotations", "*"})


def metrics(orig: Path, work: Path) -> dict:
    before, after = sources(orig), sources(work)
    return {
        "net_code_lines": sum(map(code_lines, after.values())) - sum(map(code_lines, before.values())),
        "new_py_files": len(set(after) - set(before)),
        "duplicate_bodies_before": duplicate_bodies(list(before.values())),
        "duplicate_bodies_after": duplicate_bodies(list(after.values())),
        "unused_imports_before": sum(map(unused_imports, before.values())),
        "unused_imports_after": sum(map(unused_imports, after.values())),
    }


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit("usage: slop.py ORIG_DIR WORK_DIR")
    print(json.dumps(metrics(Path(sys.argv[1]), Path(sys.argv[2]))))
