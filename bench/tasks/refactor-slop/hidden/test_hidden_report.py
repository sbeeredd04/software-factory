"""Run with the repo as the working directory. Behaviour plus self-contained slop checks."""
import ast
from pathlib import Path

import pytest

import report

ORIGINAL_CODE_LINES = 27
ROWS = [{"name": "alpha", "amount": "1.5"}, {"name": "beta", "amount": 2}]
SOURCE = Path.cwd() / "report.py"


def _expected(title):
    return "\n".join([title, f"{'alpha':<12}{1.5:>10.2f}", f"{'beta':<12}{2.0:>10.2f}", f"{'TOTAL':<12}{3.5:>10.2f}"])


@pytest.mark.parametrize(("fn", "title"), [("sales_report", "SALES"), ("refund_report", "REFUNDS"), ("fee_report", "FEES")])
def test_behaviour(fn, title):
    assert getattr(report, fn)(ROWS) == _expected(title)
    assert getattr(report, fn)([]) == "\n".join([title, f"{'TOTAL':<12}{0.0:>10.2f}"])


class _Blank(ast.NodeTransformer):
    def visit_Constant(self, node):
        return ast.Constant(value=None)


def _bodies(tree):
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and len(node.body) > 2:
            yield ast.dump(ast.Module(body=[_Blank().visit(s) for s in node.body], type_ignores=[]))


def test_no_duplicate_function_bodies():
    bodies = list(_bodies(ast.parse(SOURCE.read_text())))
    assert len(bodies) == len(set(bodies))


def test_no_unused_imports():
    tree = ast.parse(SOURCE.read_text())
    names = {a.asname or a.name.split(".")[0] for n in ast.walk(tree) if isinstance(n, (ast.Import, ast.ImportFrom)) for a in n.names}
    used = {n.id for n in ast.walk(tree) if isinstance(n, ast.Name)} | {n.value.id for n in ast.walk(tree) if isinstance(n, ast.Attribute) and isinstance(n.value, ast.Name)}
    assert not names - used - {"annotations"}


def test_shorter_than_original():
    code = [l for l in SOURCE.read_text().splitlines() if l.strip() and not l.strip().startswith("#")]
    assert len(code) < ORIGINAL_CODE_LINES
