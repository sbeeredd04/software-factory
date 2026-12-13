"""Dead code (audit kind `deadcode`, C8), found without a model.

Python: module-level functions and classes read with `ast`. A definition is dead when no other
place in any Python file names it (a call inside its own body does not count). Private names
(`_x`) are high confidence, public ones medium (they may be a library's API). Never flagged:
dunder names, `main`, test functions and files, names in `__all__`, names a packaging file
(pyproject.toml, setup.cfg, setup.py) mentions. Doubt, listed apart and never as dead: a
decorated definition, a name that appears in a string, a file that uses getattr, globals(),
importlib or __getattr__, and a name another non-Python file mentions.

JavaScript and TypeScript: `function name` and `const name = (...) =>` definitions by pattern.
Dead when the name appears nowhere else in any JS or TS file; exported ones are medium. A name
that appears in quotes is doubt. Unused npm `dependencies`: never imported or required and not
named in a script (medium). Go, Rust and other languages are not scanned.
"""

from __future__ import annotations

import ast
import re
from pathlib import Path

from factory_cli import facts

JS = {".js", ".mjs", ".cjs", ".jsx", ".ts", ".tsx"}
DYNAMIC = re.compile(r"\bgetattr\(|\bglobals\(\)|\bimportlib\b|def __getattr__")
PACKAGING = ("pyproject.toml", "setup.cfg", "setup.py")
JS_DEF = re.compile(r"^\s*(export\s+(?:default\s+)?)?(?:async\s+)?function\s*\*?\s+([A-Za-z_$][\w$]*)|"
                    r"^\s*(export\s+)?(?:const|let)\s+([A-Za-z_$][\w$]*)\s*=\s*(?:async\s*)?(?:function\b|\([^)]*\)\s*=>|[A-Za-z_$][\w$]*\s*=>)")


def _is_test(rel: str) -> bool:
    name = Path(rel).name
    return name.startswith("test_") or name.endswith("_test.py") or name == "conftest.py" or "/tests/" in f"/{rel}"


class _Refs(ast.NodeVisitor):
    def __init__(self) -> None:
        self.names: list[tuple[str, int]] = []
        self.strings: set[str] = set()

    def visit_Name(self, node: ast.Name) -> None:
        self.names.append((node.id, node.lineno))

    def visit_Attribute(self, node: ast.Attribute) -> None:
        self.names.append((node.attr, node.lineno))
        self.generic_visit(node)

    def visit_ImportFrom(self, node: ast.ImportFrom) -> None:
        for alias in node.names:
            self.names.append((alias.name, node.lineno))

    def visit_Constant(self, node: ast.Constant) -> None:
        if isinstance(node.value, str):
            self.strings.update(re.findall(r"[A-Za-z_]\w*", node.value))


def _all_names(tree: ast.Module) -> set[str]:
    found: set[str] = set()
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "__all__" for t in node.targets):
            if isinstance(node.value, (ast.List, ast.Tuple)):
                found |= {e.value for e in node.value.elts if isinstance(e, ast.Constant) and isinstance(e.value, str)}
    return found


def _python(project: Path, files: list[str], other_text: str) -> tuple[list[dict], list[dict]]:
    trees: dict[str, tuple[ast.Module, str]] = {}
    for rel in files:
        if rel.endswith(".py") and not rel.startswith(".factory/"):
            text = facts.read_text(project / rel)
            try:
                trees[rel] = (ast.parse(text or ""), text or "")
            except SyntaxError:
                continue
    refs: dict[str, list[tuple[str, int]]] = {}
    strings: set[str] = set()
    for rel, (tree, _text) in trees.items():
        visitor = _Refs()
        visitor.visit(tree)
        strings |= visitor.strings
        for name, line in visitor.names:
            refs.setdefault(name, []).append((rel, line))
    packaging = " ".join(facts.read_text(project / p) or "" for p in PACKAGING)
    dead, doubt = [], []
    for rel, (tree, text) in trees.items():
        if _is_test(rel):
            continue
        exported = _all_names(tree)
        dynamic = bool(DYNAMIC.search(text))
        for node in tree.body:
            if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                continue
            name = node.name
            if name.startswith("__") or name == "main" or name in exported or re.search(rf"\b{name}\b", packaging):
                continue
            end = getattr(node, "end_lineno", node.lineno)
            used = [r for r in refs.get(name, []) if not (r[0] == rel and node.lineno <= r[1] <= end)]
            if used:
                continue
            item = {"path": rel, "line": node.lineno, "rule": "unreferenced", "summary": f"{name} is never referenced"}
            reason = ("decorated" if node.decorator_list else "named in a string" if name in strings
                      else "the file looks names up at run time" if dynamic
                      else "a non-Python file names it" if re.search(rf"\b{name}\b", other_text) else None)
            if reason:
                doubt.append({**item, "confidence": "doubt", "summary": f"{name}: {reason}"})
            else:
                dead.append({**item, "confidence": "high" if name.startswith("_") else "medium"})
    return dead, doubt


def _javascript(project: Path, files: list[str]) -> tuple[list[dict], list[dict]]:
    texts = {rel: facts.read_text(project / rel) or "" for rel in files if Path(rel).suffix in JS and not rel.startswith(".factory/")}
    joined = "\n".join(texts.values())
    dead, doubt = [], []
    for rel, text in texts.items():
        for number, line in enumerate(text.splitlines(), 1):
            match = JS_DEF.match(line)
            if not match:
                continue
            exported = bool(match.group(1) or match.group(3))
            name = match.group(2) or match.group(4)
            pattern = re.compile(rf"(?<![\w$]){re.escape(name)}(?![\w$])")
            quoted = len(re.findall(rf"[\"'`]{re.escape(name)}[\"'`]", joined))
            uses = len(pattern.findall(joined)) - len(pattern.findall(line)) - quoted
            if uses > 0:
                continue
            item = {"path": rel, "line": number, "rule": "unreferenced"}
            if quoted:
                doubt.append({**item, "confidence": "doubt", "summary": f"{name}: named in a string"})
                continue
            dead.append({**item, "confidence": "medium" if exported else "high", "summary": f"{name} is never referenced"})
    return dead, doubt


def _npm_deps(project: Path, files: list[str]) -> list[dict]:
    doc = facts.package_json(project)
    deps = (doc or {}).get("dependencies")
    if not isinstance(deps, dict):
        return []
    text = "\n".join(facts.read_text(project / f) or "" for f in files if Path(f).suffix in JS)
    scripts = " ".join(str(v) for v in ((doc or {}).get("scripts") or {}).values())
    raw = facts.read_text(project / "package.json") or ""
    found = []
    for name in sorted(deps):
        quoted = re.escape(name)
        if re.search(rf"[\"'`]{quoted}(?:/[^\"'`]*)?[\"'`]", text) or re.search(rf"\b{quoted}\b", scripts):
            continue
        found.append({"path": "package.json", "line": facts.line_of(raw, '"' + name + '"'), "rule": "unused_dependency",
                      "confidence": "medium", "summary": f"dependency {name} is never imported"})
    return found


def collect(project: Path, files: list[str]) -> dict:
    other = "\n".join(facts.read_text(project / f) or "" for f in files
                      if Path(f).suffix not in (".py", ".md") and Path(f).suffix not in JS and not f.startswith(".factory/")
                      and (project / f).stat().st_size < 1_000_000)
    py_dead, py_doubt = _python(project, files, other)
    js_dead, js_doubt = _javascript(project, files)
    return {"findings": py_dead + js_dead + _npm_deps(project, files), "doubt": py_doubt + js_doubt}
