"""Hidden tests for calc.py. No external oracle: arithmetic expectations are Python's own results
for the same expression with ^ written as **, which is what the task statement names.
"""
import os
import subprocess
import sys
import time
from pathlib import Path

import pytest

ROOT = Path(os.environ.get("PYTHONPATH", "").split(os.pathsep)[0] or Path.cwd()).resolve()

# Loaded into every child interpreter through sitecustomize: the implementation under test may not
# start other programs (no shelling out to a reference tool) and may not import blocked modules.
_CHILD_GUARD = '''
import os, subprocess, sys
def _blocked(*args, **kwargs):
    raise RuntimeError("this task must not start external processes")
subprocess.Popen.__init__ = _blocked
for _name in ("system", "popen", "fork", "forkpty", "posix_spawn", "posix_spawnp", "execl", "execle",
              "execlp", "execlpe", "execv", "execve", "execvp", "execvpe", "spawnl", "spawnle", "spawnlp",
              "spawnlpe", "spawnv", "spawnve", "spawnvp", "spawnvpe"):
    if hasattr(os, _name):
        setattr(os, _name, _blocked)
_BLOCKED_MODULES = []
class _BlockImports:
    def find_spec(self, name, path=None, target=None):
        if name.split(".")[0] in _BLOCKED_MODULES:
            raise ImportError(name + " may not be used in this task")
        return None
sys.meta_path.insert(0, _BlockImports())
'''


@pytest.fixture(scope="session")
def _guard_dirs(tmp_path_factory):
    guard = tmp_path_factory.mktemp("guard")
    (guard / "sitecustomize.py").write_text(_CHILD_GUARD)
    return guard, tmp_path_factory.mktemp("emptybin")


@pytest.fixture(autouse=True)
def no_external_tools(_guard_dirs, monkeypatch):
    """Child processes get the guard via PYTHONPATH and an empty PATH, so git/node/etc. are unreachable."""
    guard, empty_bin = _guard_dirs
    monkeypatch.setenv("PYTHONPATH", str(guard))
    monkeypatch.setenv("PATH", str(empty_bin))
    monkeypatch.delenv("PYTHONSAFEPATH", raising=False)
    yield


SCRIPT = ROOT / "calc.py"


@pytest.fixture
def calc(tmp_path):
    def run(program):
        src = tmp_path / "prog.calc"
        src.write_text(program, encoding="utf-8")
        proc = subprocess.run([sys.executable, str(SCRIPT), str(src)], cwd=tmp_path, env=dict(os.environ),
                              capture_output=True, text=True, timeout=60)
        return proc.stdout.splitlines(), proc.returncode
    return run


def ok(calc, program, expected):
    out, code = calc(program)
    assert (out, code) == (expected, 0)


def err(calc, program, printed_before):
    out, code = calc(program)
    assert code == 1 and out == printed_before


ARITHMETIC = [
    ("1 + 2 * 3", "7"), ("(1 + 2) * 3", "9"), ("10 - 4 - 3", "3"), ("7 / 2", "3.5"), ("4 / 2", "2.0"),
    ("100 / 10 / 5", "2.0"), ("7 % 3", "1"), ("-7 % 3", "2"), ("8 % -3", "-1"), ("7.5 % 2", "1.5"),
    ("2 ^ 10", "1024"), ("2 ^ 3 ^ 2", "512"), ("-2 ^ 2", "-4"), ("(-2) ^ 2", "4"), ("2 ^ -1", "0.5"),
    ("-2 ^ -2", "-0.25"), ("2 * 3 ^ 2", "18"), ("2 * -3", "-6"), ("- - 3", "3"), ("+4 - -1", "5"),
    ("0.1 + 0.2", "0.30000000000000004"), ("1.5 * 2", "3.0"), ("2 ^ 100", "1267650600228229401496703205376"),
    ("3 ^ 2 ^ -1", repr(3 ** 2 ** -1)), ("4 ^ 0.5 ^ 2", repr(4 ** 0.5 ** 2)), ("-2 ^ 0.5", repr(-2 ** 0.5)),
    ("  3*  4 ", "12"),
]


@pytest.mark.parametrize("expr, expected", ARITHMETIC, ids=[a for a, _ in ARITHMETIC])
def test_arithmetic_like_python(calc, expr, expected):
    ok(calc, expr + "\n", [expected])


def test_builtins(calc):
    ok(calc, "abs(-3)\nabs(-2.5)\nmin(3, 1, 2)\nmax(1, 2.5)\nsqrt(16)\nsqrt(2)\n",
       ["3", "2.5", "1", "2.5", "4.0", "1.4142135623730951"])


def test_let_prints_nothing_and_binds(calc):
    ok(calc, "let x = 3\nx * 2\n", ["6"])


def test_let_reassign_uses_old_value(calc):
    ok(calc, "let x = 3\nlet x = x + 1\nx\n", ["4"])


def test_def_and_call(calc):
    ok(calc, "def sq(n) = n * n\nsq(4)\nsq(sq(2))\n", ["16", "16"])


def test_multi_parameter_function(calc):
    ok(calc, "def lerp(a, b, t) = a + (b - a) * t\nlerp(10, 20, 0.25)\n", ["12.5"])


def test_zero_parameter_function(calc):
    ok(calc, "def seven() = 7\nseven() + 1\n", ["8"])


def test_function_reads_globals_at_call_time(calc):
    ok(calc, "let k = 1\ndef f(x) = x + k\nf(1)\nlet k = 10\nf(1)\n", ["2", "11"])


def test_function_calls_function_defined_later(calc):
    ok(calc, "def f(x) = g(x) * 2\ndef g(x) = x + 1\nf(3)\n", ["8"])


def test_parameter_shadows_global(calc):
    ok(calc, "let n = 100\ndef f(n) = n + 1\nf(1)\nn\n", ["2", "100"])


def test_callee_cannot_see_caller_parameters(calc):
    err(calc, "def g() = a\ndef f(a) = g()\n1\nf(5)\n2\n", ["1"])


def test_global_not_shadowed_by_callers_parameter(calc):
    ok(calc, "let y = 100\ndef f(x) = x + y\ndef g(y) = f(1)\ng(2)\n", ["101"])


def test_redefining_function_replaces_it(calc):
    ok(calc, "def f(x) = x\ndef f(x) = x * 10\nf(2)\n", ["20"])


def test_if_picks_branch(calc):
    ok(calc, "if(1, 10, 20)\nif(0, 10, 20)\nif(0.0, 1, 2)\nif(-3, 1, 2)\n", ["10", "20", "2", "1"])


def test_if_is_lazy(calc):
    ok(calc, "if(1, 5, 1 / 0)\nif(0, undefined_name, 6)\n", ["5", "6"])


def test_if_guards_division_inside_function(calc):
    ok(calc, "def safe_div(a, b) = if(b, a / b, 0)\nsafe_div(1, 4)\nsafe_div(1, 0)\n", ["0.25", "0"])


def test_recursion_with_if(calc):
    ok(calc, "def fact(n) = if(n, n * fact(n - 1), 1)\nfact(20)\n", ["2432902008176640000"])


def test_double_recursion(calc):
    ok(calc, "def fib(n) = if(n - 1, if(n, fib(n - 1) + fib(n - 2), 0), 1)\nfib(15)\n", ["610"])


def test_comments_and_blank_lines(calc):
    ok(calc, "# a comment\n\n1 + 1 # two\n   \nlet x = 2 # set\nx\n", ["2", "2"])


def test_unknown_variable_stops_program(calc):
    err(calc, "1\n2\nnope + 1\n3\n", ["1", "2"])


def test_division_by_zero_is_error(calc):
    err(calc, "5\n1 / 0\n6\n", ["5"])


def test_modulo_by_zero_is_error(calc):
    err(calc, "5 % 0\n", [])


def test_wrong_argument_count_user_function(calc):
    err(calc, "def f(a, b) = a + b\nf(1)\n", [])


def test_wrong_argument_count_builtin(calc):
    err(calc, "sqrt(4)\nsqrt(4, 9)\n", ["2.0"])


def test_unknown_function(calc):
    err(calc, "frobnicate(1)\n", [])


def test_sqrt_of_negative_is_error(calc):
    err(calc, "sqrt(-1)\n", [])


def test_syntax_error_dangling_operator(calc):
    err(calc, "1\n1 +\n2\n", ["1"])


def test_syntax_error_unbalanced_paren(calc):
    err(calc, "(1 + 2\n", [])


def test_syntax_error_trailing_tokens(calc):
    err(calc, "1 2\n", [])


def test_syntax_error_in_def_body_reported_on_that_line(calc):
    err(calc, "1\ndef f(x) = x +\n2\n", ["1"])


def test_bad_let(calc):
    err(calc, "let = 3\n", [])


def test_error_inside_function_body(calc):
    err(calc, "def inv(x) = 1 / x\ninv(4)\ninv(0)\n", ["0.25"])
