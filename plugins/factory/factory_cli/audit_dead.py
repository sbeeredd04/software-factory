"""Dead code (audit kind `deadcode`, C8), found without a model.

Python: module-level functions and classes, and methods of classes, read with `ast`. A definition
is dead when no other place in any Python file names it (a use inside its own body does not count;
comments and docstrings never count). Private names (`_x`) are high confidence, public ones
medium. Never flagged: dunder names, `main`, test functions, test files and test classes, names
in `__all__`, names a packaging file (pyproject.toml, setup.cfg, setup.py) mentions, and framework
hooks (`visit_*`, `do_*`, `setUp`). Doubt, listed apart and never as dead: a definition with a
decorator other than staticmethod, classmethod or property; a name that appears in a string; a
name a run-time lookup anywhere in the repo can reach (`getattr(x, f"cmd_{n}")` reaches `cmd_*`,
`getattr(module, name)` reaches that module's public names, `importlib.import_module(f"pkg.{n}")` reaches
`pkg/*`, `globals()[name]` and module `__getattr__` reach their own file); a method of a class
with a base defined outside the repo; and a name another non-Python file mentions.
`unreferenced_module` (medium): a Python file no other file imports, except tests, `__init__`,
`__main__`, files with a `__main__` guard and files a packaging or other non-Python file names
(entry points, configured scripts); doubt when a run-time import or a string can reach it or it
sits in a script folder.

JavaScript and TypeScript: see `audit_dead_js`. Unused npm `dependencies`: never imported or
required and not named in a script (medium). Go, Rust and other languages are not scanned.
"""

from __future__ import annotations

import ast
import re
from pathlib import Path

from factory_cli import audit_dead_js, facts

PACKAGING = ("pyproject.toml", "setup.cfg", "setup.py")
LOCKFILES = {"package-lock.json", "yarn.lock", "pnpm-lock.yaml", "poetry.lock", "uv.lock", "Pipfile.lock", "bun.lockb"}
PLAIN_BASES = {"object", "ABC", "Protocol", "Generic", "NamedTuple", "TypedDict", "Enum", "IntEnum", "StrEnum"}
PLAIN_DECORATORS = {"staticmethod", "classmethod", "property", "cached_property", "abstractmethod", "override"}
HOOKS = re.compile(r"\A(?:visit_|generic_visit\Z|do_[A-Z]|setUp|tearDown|test)")


def _is_test(rel: str) -> bool:
    name = Path(rel).name
    return name.startswith("test_") or name.endswith("_test.py") or name == "conftest.py" or "/tests/" in f"/{rel}"


def _module_name(rel: str) -> str:
    parts = list(Path(rel).with_suffix("").parts)
    if parts and parts[-1] == "__init__":
        parts.pop()
    return ".".join(parts)


def _affixes(node: ast.AST) -> tuple[str, str] | None:
    """(prefix, suffix) of a string built at run time, or None when it is not built from parts."""
    if isinstance(node, ast.JoinedStr):
        values = node.values
        head = values[0].value if values and isinstance(values[0], ast.Constant) else ""
        tail = values[-1].value if len(values) > 1 and isinstance(values[-1], ast.Constant) else ""
        return str(head), str(tail)
    if isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Mod)):
        head = node.left.value if isinstance(node.left, ast.Constant) and isinstance(node.left.value, str) else ""
        if isinstance(node.op, ast.Mod):
            return head.split("%", 1)[0], head.split("%s", 1)[-1] if "%s" in head else ""
        tail = node.right.value if isinstance(node.right, ast.Constant) and isinstance(node.right.value, str) else ""
        return head, tail
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == "format":
        return _affixes(node.func.value) if not isinstance(node.func.value, ast.Constant) else (
            str(node.func.value.value).split("{", 1)[0], str(node.func.value.value).rsplit("}", 1)[-1])
    return None


class _Refs(ast.NodeVisitor):
    def __init__(self) -> None:
        self.names: list[tuple[str, int]] = []
        self.strings: set[str] = set()
        self.affixes: set[tuple[str, str]] = set()
        self.targets: set[str] = set()
        self.modules: set[str] = set()
        self.self_dynamic = False
        self._docs: set[int] = set()

    def _note_docstring(self, node: ast.AST) -> None:
        body = getattr(node, "body", [])
        if body and isinstance(body[0], ast.Expr) and isinstance(body[0].value, ast.Constant):
            self._docs.add(id(body[0].value))

    def generic_visit(self, node: ast.AST) -> None:
        if isinstance(node, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            self._note_docstring(node)
        super().generic_visit(node)

    def visit_Name(self, node: ast.Name) -> None:
        self.names.append((node.id, node.lineno))

    def visit_Attribute(self, node: ast.Attribute) -> None:
        self.names.append((node.attr, node.lineno))
        self.generic_visit(node)

    def visit_ImportFrom(self, node: ast.ImportFrom) -> None:
        for alias in node.names:
            self.names.append((alias.name, node.lineno))

    def visit_Constant(self, node: ast.Constant) -> None:
        if isinstance(node.value, str) and id(node) not in self._docs:
            self.strings.update(re.findall(r"[A-Za-z_]\w*", node.value))

    def visit_Subscript(self, node: ast.Subscript) -> None:
        if isinstance(node.value, ast.Call) and isinstance(node.value.func, ast.Name) and node.value.func.id in ("globals", "vars"):
            built = _affixes(node.slice)
            if built and any(built):
                self.affixes.add(built)
            elif not isinstance(node.slice, ast.Constant):
                self.self_dynamic = True
        self.generic_visit(node)

    def visit_Call(self, node: ast.Call) -> None:
        func = node.func
        name = func.id if isinstance(func, ast.Name) else func.attr if isinstance(func, ast.Attribute) else ""
        if name in ("getattr", "hasattr") and len(node.args) >= 2 and not isinstance(node.args[1], ast.Constant):
            built = _affixes(node.args[1])
            if built and any(built):
                self.affixes.add(built)
            else:
                target = node.args[0]
                if isinstance(target, ast.Name) and target.id in ("self", "cls"):
                    self.self_dynamic = True
                elif isinstance(target, ast.Name):
                    self.targets.add(target.id)
                elif isinstance(target, ast.Subscript) or isinstance(target, ast.Call):
                    self.self_dynamic = True
        if name in ("import_module", "__import__") and node.args and not isinstance(node.args[0], ast.Constant):
            built = _affixes(node.args[0])
            if built and built[0]:
                self.modules.add(built[0])
        self.generic_visit(node)


def _all_names(tree: ast.Module) -> set[str]:
    found: set[str] = set()
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "__all__" for t in node.targets):
            if isinstance(node.value, (ast.List, ast.Tuple)):
                found |= {e.value for e in node.value.elts if isinstance(e, ast.Constant) and isinstance(e.value, str)}
    return found


def _decorator_name(node: ast.expr) -> str:
    while isinstance(node, ast.Call):
        node = node.func
    return node.attr if isinstance(node, ast.Attribute) else node.id if isinstance(node, ast.Name) else ""


def _definitions(tree: ast.Module, local_classes: set[str]) -> list[tuple[ast.AST, str | None]]:
    """(node, reason it is doubt or None) for module-level defs and methods."""
    found: list[tuple[ast.AST, str | None]] = []
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            found.append((node, None))
        if not isinstance(node, ast.ClassDef) or node.name.startswith("Test"):
            continue
        bases = [_decorator_name(b) for b in node.bases]
        foreign = [b for b in bases if b not in local_classes and b not in PLAIN_BASES and b
                   and not b.endswith(("Error", "Exception"))]
        for item in node.body:
            if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)) and not HOOKS.match(item.name):
                found.append((item, f"may override a method of {foreign[0]}" if foreign else None))
    return found


SCRIPT_DIRS = ("scripts/", "bin/", "tools/", "examples/", "docs/", "benchmarks/")
NOT_MODULES = ("__init__.py", "__main__.py", "conftest.py", "setup.py", "manage.py", "main.py", "app.py", "wsgi.py",
               "asgi.py", "noxfile.py", "fabfile.py")


def _imports(rel: str, tree: ast.Module) -> set[str]:
    """Every dotted module name an import in the file can load, with relative imports resolved."""
    package = _module_name(rel).split(".") if Path(rel).name == "__init__.py" else _module_name(rel).split(".")[:-1]
    found: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names = [alias.name for alias in node.names]
        elif isinstance(node, ast.ImportFrom):
            base = package[:len(package) - node.level + 1] if node.level else []
            module = ".".join([*base, *(node.module.split(".") if node.module else [])])
            names = [module, *(f"{module}.{alias.name}" if module else alias.name for alias in node.names)]
        else:
            continue
        for name in filter(None, names):
            parts = name.split(".")
            found |= {".".join(parts[:n]) for n in range(1, len(parts) + 1)}
    return found


def _is_entry(rel: str, tree: ast.Module, text: str, docs: str) -> bool:
    """A file run directly: a __main__ guard, named by a packaging or other non-Python file, or run
    by a command in the docs (`python path/x.py`, `python -m pkg.x`)."""
    for node in tree.body:
        if isinstance(node, ast.If) and "__main__" in ast.unparse(node.test):
            return True
    parts = _module_name(rel).split(".")
    dotted = [".".join(parts[n:]) for n in range(len(parts) - 1)]
    pattern = "|".join([*(rf"(?<![\w.]){re.escape(d)}(?![\w])" for d in dotted),
                        rf"(?<![\w.-]){re.escape(Path(rel).name)}\b", rf"(?<![\w.]){re.escape(parts[-1])}:\w"])
    run = rf"python[\d.]*\s+(?:-m\s+(?:{'|'.join(map(re.escape, dotted or parts))})(?![\w.])|\S*{re.escape(Path(rel).name)}\b)"
    return bool(re.search(pattern, text) or re.search(run, docs))


def _modules(trees: dict[str, ast.Module], text: str, docs: str, strings: set[str],
             reached: set[str]) -> tuple[list[dict], list[dict]]:
    """`unreferenced_module`: a Python file no other file imports that is not an entry point."""
    imported: dict[str, set[str]] = {rel: _imports(rel, tree) for rel, tree in trees.items()}
    dead, doubt = [], []
    for rel, tree in trees.items():
        if _is_test(rel) or Path(rel).name in NOT_MODULES or not tree.body or _is_entry(rel, tree, text, docs):
            continue
        parts = _module_name(rel).split(".")
        names = {".".join(parts[n:]) for n in range(len(parts))}
        if any(names & found for other, found in imported.items() if other != rel):
            continue
        item = {"path": rel, "line": 1, "rule": "unreferenced_module"}
        reason = ("a run-time import can load it" if rel in reached else "its name is in a string" if parts[-1] in strings
                  else "in a script folder; it may be run directly" if rel.startswith(SCRIPT_DIRS) else None)
        if reason:
            doubt.append({**item, "confidence": "doubt", "summary": f"{rel}: {reason}"})
        else:
            dead.append({**item, "confidence": "medium", "summary": f"{rel} is never imported"})
    return dead, doubt


def _python(project: Path, files: list[str], other_text: str, docs: str = "") -> tuple[list[dict], list[dict]]:
    trees: dict[str, ast.Module] = {}
    for rel in files:
        if rel.endswith(".py") and not rel.startswith(".factory/"):
            try:
                trees[rel] = ast.parse(facts.read_text(project / rel) or "")
            except (SyntaxError, ValueError):
                continue
    refs: dict[str, list[tuple[str, int]]] = {}
    strings: set[str] = set()
    affixes: set[tuple[str, str]] = set()
    reached: set[str] = set()
    public: set[str] = set()
    for rel, tree in trees.items():
        visitor = _Refs()
        visitor.visit(tree)
        strings |= visitor.strings
        affixes |= visitor.affixes
        if visitor.self_dynamic or any(isinstance(n, ast.FunctionDef) and n.name == "__getattr__" for n in tree.body):
            reached.add(rel)
        for module in visitor.modules:
            reached |= {r for r in trees if _module_name(r).startswith(module.rstrip("."))}
        for target in visitor.targets:
            public |= {r for r in trees if Path(r).stem == target or _module_name(r).endswith("." + target)}
        for name, line in visitor.names:
            refs.setdefault(name, []).append((rel, line))
    local_classes = {n.name for t in trees.values() for n in ast.walk(t) if isinstance(n, ast.ClassDef)}
    packaging = " ".join(facts.read_text(project / p) or "" for p in PACKAGING)
    dead, doubt = [], []
    for rel, tree in trees.items():
        if _is_test(rel):
            continue
        exported = _all_names(tree)
        for node, reason in _definitions(tree, local_classes):
            name = node.name
            if (name.startswith("__") and name.endswith("__")) or name == "main" or name in exported \
                    or re.search(rf"\b{re.escape(name)}\b", packaging):
                continue
            end = getattr(node, "end_lineno", node.lineno)
            if [r for r in refs.get(name, []) if not (r[0] == rel and node.lineno <= r[1] <= end)]:
                continue
            item = {"path": rel, "line": node.lineno, "rule": "unreferenced", "summary": f"{name} is never referenced"}
            plain = all(_decorator_name(d) in PLAIN_DECORATORS or _decorator_name(d) == "setter" for d in node.decorator_list)
            reason = reason or ("decorated" if not plain else "named in a string" if name in strings
                                else "a run-time lookup can reach it" if rel in reached
                                or (rel in public and not name.startswith("_"))
                                or any(name.startswith(p) and name.endswith(s) for p, s in affixes)
                                else "a non-Python file names it" if re.search(rf"\b{re.escape(name)}\b", other_text) else None)
            if reason:
                doubt.append({**item, "confidence": "doubt", "summary": f"{name}: {reason}"})
            else:
                dead.append({**item, "confidence": "high" if name.startswith("_") else "medium"})
    mod_dead, mod_doubt = _modules(trees, packaging + "\n" + other_text, docs, strings, reached)
    return mod_dead + dead, mod_doubt + doubt


def _npm_deps(project: Path, files: list[str]) -> list[dict]:
    """Unused `dependencies` of every tracked package.json, judged against the files under it."""
    found = []
    for manifest in sorted(f for f in files if Path(f).name == "package.json" and "node_modules/" not in f):
        folder = Path(manifest).parent.as_posix()
        doc = facts.package_json(project / folder) or {}
        deps = doc.get("dependencies")
        if not isinstance(deps, dict):
            continue
        under = [f for f in files if Path(f).suffix in audit_dead_js.JS and (folder == "." or f.startswith(folder + "/"))]
        text = "\n".join(audit_dead_js.strip_comments(facts.read_text(project / f) or "") for f in under)
        scripts = " ".join(str(v) for v in (doc.get("scripts") or {}).values())
        raw = facts.read_text(project / manifest) or ""
        for name in sorted(deps):
            quoted = re.escape(name)
            if re.search(rf"[\"'`]{quoted}(?:/[^\"'`]*)?[\"'`]", text) or re.search(rf"\b{quoted}\b", scripts):
                continue
            if name.startswith("@types/") or (name == "react-dom" and re.search(r"[\"']react-dom/", text)):
                continue
            found.append({"path": manifest, "line": facts.line_of(raw, '"' + name + '"'), "rule": "unused_dependency",
                          "confidence": "medium", "summary": f"dependency {name} is never imported"})
    return found


def collect(project: Path, files: list[str]) -> dict:
    other = "\n".join(facts.read_text(project / f) or "" for f in files
                      if Path(f).suffix not in (".py", ".md") and Path(f).name not in LOCKFILES and Path(f).suffix not in audit_dead_js.JS
                      and not f.startswith(".factory/") and (project / f).is_file()
                      and (project / f).stat().st_size < 1_000_000)
    docs = "\n".join(facts.read_text(project / f) or "" for f in files if Path(f).suffix == ".md" and (project / f).is_file())
    py_dead, py_doubt = _python(project, files, other, docs)
    js_dead, js_doubt = audit_dead_js.collect(project, files, other)
    return {"findings": py_dead + js_dead + _npm_deps(project, files), "doubt": py_doubt + js_doubt}
