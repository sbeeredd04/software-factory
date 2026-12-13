"""Backlog lints, run by backlog_validate.py. Standard library only; never calls a model.

L1 (no restating): a ticket fails if it shares a run of RUN or more tokens with an earlier ticket
or with the seed's docs. Tokens are lower-cased runs of letters and digits; the seed's docs are
the files under repo/ (data/ left out) whose suffix is in DOC_SUFFIXES.

L2 (discoverability): every hidden test carries at least one tag in a comment, "# rule: Tk.Rn"
or "# seed: <path under repo/>", written in the test's own lines or in the comment lines right
above it. A rule tag resolves when tickets/Tk.md has a rule line Rn (backlog_layout.RULE_LINE); a
seed tag resolves when the file exists in repo/ (an optional ":line" or "::name" suffix is
dropped). A cross-ticket test (marked with two or more ticket ids) needs resolving tags from two
distinct sources (two tickets, or a ticket and a seed file).
Feature ids in the marks must be in features.toml.

Cross coverage: every declared interaction pair (a, b) has a test in hidden/b marked with both.
"""
from __future__ import annotations

import ast
import importlib.util
import re
from pathlib import Path

from backlog_layout import SHARED_GRADER, TICKET, feature_map, interaction_pairs, ticket_ids, ticket_rules, tnum

RUN = 8
DOC_SUFFIXES = (".md", ".rst", ".txt")
TOKEN = re.compile(r"[a-z0-9]+")
TAG = re.compile(r"#\s*(rule|seed):\s*([^\s,]+)")


def _load_grader():
    spec = importlib.util.spec_from_file_location("backlog_build_grade", SHARED_GRADER)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


GRADE = _load_grader()


def tokens(text: str) -> list[str]:
    return TOKEN.findall(text.lower())


def runs(toks: list[str], n: int = RUN) -> set[tuple[str, ...]]:
    return {tuple(toks[i:i + n]) for i in range(len(toks) - n + 1)}


def seed_docs(backlog: Path) -> list[Path]:
    repo = backlog / "repo"
    return sorted(p for p in repo.rglob("*") if p.is_file() and p.suffix.lower() in DOC_SUFFIXES
                  and "data" not in p.relative_to(repo).parts[:1])


def lint_l1(backlog: Path, n: int = RUN) -> list[dict]:
    """One problem per ticket that restates text, with up to three of the shared runs."""
    seen: dict[tuple[str, ...], str] = {}
    for doc in seed_docs(backlog):
        for run in runs(tokens(doc.read_text(errors="replace")), n):
            seen.setdefault(run, f"repo/{doc.relative_to(backlog / 'repo').as_posix()}")
    problems = []
    for tid in ticket_ids(backlog):
        mine = runs(tokens((backlog / "tickets" / f"{tid}.md").read_text()), n)
        shared = sorted(r for r in mine if r in seen)
        if shared:
            problems.append({"lint": "L1", "ticket": tid, "shared_runs": len(shared),
                             "examples": [{"text": " ".join(r), "source": seen[r]} for r in shared[:3]]})
        for run in mine:
            seen.setdefault(run, f"tickets/{tid}.md")
    return problems


def _tests_with_lines(tree: ast.Module) -> list[tuple[ast.AST, int]]:
    """(test function, first line its tags may sit on) for module-level and class tests."""
    found = []

    def walk(body: list[ast.stmt], start: int) -> None:
        prev_end = start
        for stmt in body:
            if isinstance(stmt, (ast.FunctionDef, ast.AsyncFunctionDef)) and stmt.name.startswith("test"):
                found.append((stmt, prev_end + 1))
            elif isinstance(stmt, ast.ClassDef) and stmt.name.startswith("Test"):
                walk(stmt.body, stmt.lineno)
            prev_end = stmt.end_lineno or stmt.lineno

    walk(tree.body, 0)
    return found


def tags_of_tests(path: Path) -> list[dict]:
    """Every test in one file: id, feature ids from the marks, and its (kind, value) tags."""
    text = path.read_text(encoding="utf-8")
    lines, tree = text.splitlines(), ast.parse(text)
    base = GRADE._file_ids(tree)
    out = []
    for func, first in _tests_with_lines(tree):
        ids = list(base)
        for dec in func.decorator_list:
            ids += GRADE._marker_ids(dec)
        own = lines[first - 1:func.end_lineno]
        out.append({"test": func.name, "features": sorted(set(ids)),
                    "tags": [m.groups() for line in own for m in TAG.finditer(line)]})
    return out


def resolves(backlog: Path, kind: str, value: str, rules: dict[str, list[str]]) -> bool:
    if kind == "rule":
        tid, _, rid = value.partition(".")
        return rid in rules.get(tid, [])
    rel = value.split("::", 1)[0]
    rel = re.sub(r":\d+$", "", rel)
    repo = (backlog / "repo").resolve()
    target = (repo / rel).resolve()
    return target.is_file() and repo in target.parents


def lint_l2(backlog: Path) -> list[dict]:
    rules, known, problems = ticket_rules(backlog), set(feature_map(backlog)), []
    for path in sorted((backlog / "hidden").rglob("test_*.py")):
        rel = path.relative_to(backlog / "hidden").as_posix()
        for test in tags_of_tests(path):
            where = {"lint": "L2", "test": f"{rel}::{test['test']}"}
            good = {t for t in test["tags"] if resolves(backlog, *t, rules)}
            bad = [f"{k}: {v}" for k, v in test["tags"] if (k, v) not in good]
            unknown = [f for f in test["features"] if f not in known]
            need = 2 if len([f for f in test["features"] if TICKET.match(f)]) >= 2 else 1
            sources = {v.partition(".")[0] if k == "rule" else f"seed:{v}" for k, v in good}
            if bad:
                problems.append({**where, "problem": "unresolved tag", "tags": bad})
            if len(sources) < need:
                problems.append({**where, "problem": f"needs {need} resolving tag(s) from distinct sources, "
                                                     f"has {len(sources)}"})
            if unknown or not test["features"]:
                problems.append({**where, "problem": "feature mark missing or not in features.toml",
                                 "features": unknown})
    return problems


def cross_coverage(backlog: Path) -> list[dict]:
    """Declared interaction pairs (a, b) with no test in hidden/b marked with both a and b."""
    problems = []
    for a, b in interaction_pairs(backlog):
        suite = backlog / "hidden" / b
        marked = [t for p in sorted(suite.rglob("test_*.py")) for t in tags_of_tests(p)] if suite.is_dir() else []
        if not any(a in t["features"] and b in t["features"] for t in marked):
            problems.append({"lint": "cross", "pair": [a, b], "problem": f"no test in hidden/{b} marked {a} and {b}"})
    return sorted(problems, key=lambda p: tnum(p["pair"][1]))
