"""The configured test judged per failing test against the whole base run."""

from __future__ import annotations

import subprocess
import sys
from contextlib import nullcontext
from pathlib import Path
from types import SimpleNamespace

import pytest

from conftest import git
from factory_cli import tier, verify_examples, verify_run

PYTEST = f"{sys.executable} -m pytest -q -p no:cacheprovider"


def _verify(project: Path, cli, files: dict[str, str], changed: dict[str, str], whole: bool = False) -> dict:
    for rel, text in files.items():
        (project / rel).parent.mkdir(parents=True, exist_ok=True)
        (project / rel).write_text(text)
    (project / ".gitignore").write_text("__pycache__/\n")
    for args in (("setup",), ("config", "set-checks", "--test", PYTEST), ("setup",)):
        code, data, _ = cli(project, *args)
        assert code == 0, data
    git(project, "add", "-A")
    git(project, "commit", "-q", "-m", "base")
    code, data, _ = cli(project, "begin", "t6", "--session", "s", "--ask", "Make VALUE two.")
    assert code == 0, data
    for rel, text in changed.items():
        (project / rel).write_text(text)
    git(project, "add", "-A")
    git(project, "commit", "-q", "-m", "change")
    extra = ("--whole-suite",) if whole else ()
    code, data, _ = cli(project, "verify", "t6", "--session", "s", "--timeout", "120", *extra)
    assert code == 0, data
    return next(item for item in data["evidence"] if item["check"] == "test")


VALUE_TEST = "import app\n\n\ndef test_value():\n    assert app.VALUE == 2\n"


def test_a_test_failing_only_in_the_whole_suite_falls_back_to_the_whole_base_run(project: Path, cli):
    files = {
        "app.py": "VALUE = 1\nSTATE = []\n\n\ndef add(x):\n    return x\n",
        "tests/test_a.py": "import app\n\n\ndef test_a():\n    assert app.add(1) == 1\n",
        "tests/test_b.py": "import app\n\n\ndef test_b():\n    assert app.STATE == []\n",
    }
    polluting = "VALUE = 2\nSTATE = []\n\n\ndef add(x):\n    STATE.append(x)\n    return x\n"
    test = _verify(project, cli, files, {"app.py": polluting, "tests/test_value.py": VALUE_TEST})
    assert (test["result"], test["detail"].startswith("passes on the base, fails on the change (exit 1)")) == ("fail", True)


def test_parametrised_ids_red_on_the_base_with_a_space_and_a_dollar_stay_inconclusive(project: Path, cli):
    legacy = (
        "import pytest\n\n\n@pytest.mark.parametrize('v', ['a b', 'x$y'])\n"
        "def test_p(v):\n    assert v == 'never'\n"
    )
    files = {"app.py": "VALUE = 1\n", "tests/test_legacy.py": legacy}
    test = _verify(project, cli, files, {"app.py": "VALUE = 2\n", "tests/test_value.py": VALUE_TEST}, whole=True)
    assert (test["result"], test["detail"].startswith("fails on the base too (base exit 1, change exit 1)")) == ("inconclusive", True)


def test_a_red_test_unrelated_to_the_change_is_not_among_the_related_ones(project: Path, cli):
    files = {"app.py": "VALUE = 1\n", "tests/test_legacy.py": "def test_legacy():\n    assert False\n"}
    test = _verify(project, cli, files, {"app.py": "VALUE = 2\n", "tests/test_value.py": VALUE_TEST})
    assert (test["result"], test["command"]) == ("skipped", "")


def test_renaming_a_test_red_on_the_base_reads_as_a_new_failing_test(project: Path, cli):
    files = {"app.py": "VALUE = 1\n", "tests/test_legacy.py": "def test_old():\n    assert False\n"}
    changed = {
        "app.py": "VALUE = 2\n",
        "tests/test_value.py": VALUE_TEST,
        "tests/test_legacy.py": "def test_renamed():\n    assert False\n",
    }
    test = _verify(project, cli, files, changed, whole=True)
    assert (test["result"], "not on the base: tests/test_legacy.py::test_renamed" in test["detail"]) == ("fail", True)


def _summary(units: list[str], passed: tuple[str, ...] = ()) -> str:
    lines = [f"FAILED {unit} - assert False" for unit in units] + [f"PASSED {unit}" for unit in passed]
    tally = f"{len(units)} failed" + (f", {len(passed)} passed" if passed else "")
    return "\n".join(["=" * 27 + " short test summary info " + "=" * 28, *lines, f"{tally} in 0.01s"])


def test_only_a_test_check_whose_base_run_exited_1_is_read_one_test_at_a_time(project: Path):
    (project / "tests").mkdir()
    (project / "tests" / "test_b.py").write_text("def test_b():\n    pass\n")
    git(project, "add", "-A")
    git(project, "commit", "-q", "-m", "b")
    side = SimpleNamespace(ctx=SimpleNamespace(project=project), sha=git(project, "rev-parse", "HEAD"))
    files = frozenset({"tests/test_b.py"})
    head = {"code": 1, "output": _summary(["tests/test_b.py::test_b"]), "detail": "exit 1"}
    base = {"code": 1, "output": _summary(["tests/test_legacy.py::test_legacy"], passed=("tests/test_b.py::test_b",))}
    judge = verify_run._judge_units
    assert judge("test", "pytest -q", base, head, side, files)["result"] == "fail"
    assert judge("test", "pytest -q", {**base, "code": 2}, head, side, files) is None
    assert judge("lint", "pytest -q", base, head, side, files) is None


def test_a_test_the_base_records_passing_is_still_blamed_through_verify(project: Path, cli):
    files = {"app.py": "VALUE = 1\n\n\ndef half(x):\n    return x / 2\n",
             "tests/test_half.py": "import app\n\n\ndef test_half():\n    assert app.half(4) == 2\n",
             "tests/test_legacy.py": "def test_legacy():\n    assert False\n"}
    changed = {"app.py": "VALUE = 2\n\n\ndef half(x):\n    return x\n", "tests/test_value.py": VALUE_TEST}
    test = _verify(project, cli, files, changed, whole=True)
    assert (test["result"], "passes on the base, fails on the change: tests/test_half.py::test_half" in test["detail"]) == ("fail", True)


def test_by_default_a_related_test_the_change_breaks_is_a_fail(project: Path, cli):
    files = {"app.py": "VALUE = 1\n\n\ndef half(x):\n    return x / 2\n",
             "tests/test_half.py": "import app\n\n\ndef test_half():\n    assert app.half(4) == 2\n",
             "tests/test_legacy.py": "def test_legacy():\n    assert False\n"}
    changed = {"app.py": "VALUE = 2\n\n\ndef half(x):\n    return x\n", "tests/test_value.py": VALUE_TEST}
    test = _verify(project, cli, files, changed)
    assert (test["result"], test["command"]) == ("fail", f"{PYTEST} tests/test_half.py")
    assert test["detail"].startswith("passes on the base, fails on the change")


def _base_runs(monkeypatch, codes: dict[str, int]) -> list[tuple[str, dict | None]]:
    seen: list[tuple[str, dict | None]] = []

    def fake(command, cwd, timeout, env=None):
        seen.append((command, env))
        code = codes.get(command, 1)
        return {"result": "pass" if code == 0 else "fail", "code": code, "detail": "", "output": command}

    monkeypatch.setattr(verify_run, "run_shell", fake)
    return seen


def test_only_the_base_run_of_a_known_test_runner_gets_the_pass_listing_flag(monkeypatch, tmp_path: Path):
    seen = _base_runs(monkeypatch, {})
    for key, command in (("test", "python3 -m pytest -q"), ("test", "go test ./..."), ("lint", "python3 -m pytest -q"),
                         ("test", "make test")):
        verify_run._base_run(key, command, tmp_path, 60)
    assert seen == [("python3 -m pytest -rfEp -q", None), ("go test -v ./...", None), ("python3 -m pytest -q", None),
                    ("make test", None)]


def test_a_flagged_base_run_the_runner_refuses_runs_again_as_configured(monkeypatch, tmp_path: Path):
    command = "python3 -m pytest -p no:terminal"
    seen = _base_runs(monkeypatch, {"python3 -m pytest -rfEp -p no:terminal": 4, command: 0})
    assert verify_run._base_run("test", command, tmp_path, 60)["code"] == 0
    assert [run[0] for run in seen] == ["python3 -m pytest -rfEp -p no:terminal", command]


def test_a_flagged_base_run_that_exits_0_or_1_is_the_base(monkeypatch, tmp_path: Path):
    for code in (0, 1):
        seen = _base_runs(monkeypatch, {"go test -v ./...": code})
        assert verify_run._base_run("test", "go test ./...", tmp_path, 60)["code"] == code
        assert len(seen) == 1


def test_a_file_name_or_an_output_that_is_not_utf_8_does_not_crash(project: Path, tmp_path: Path):
    git(project, "init", "-q")
    blob = subprocess.run(["git", "hash-object", "-w", "--stdin"], cwd=project, input=b"x\n",
                          capture_output=True, check=True).stdout.strip()
    subprocess.run([b"git", b"update-index", b"--add", b"--cacheinfo", b"100644," + blob + b",notes-\xff.txt"],
                   cwd=project, check=True)
    name = b"notes-\xff.txt".decode("utf-8", "surrogateescape")
    assert name in verify_run._change_files(project)
    subprocess.run([b"git", b"update-index", b"--skip-worktree", b"notes-\xff.txt"], cwd=project, check=True)
    assert name in tier._tracked_changes(project, "4b825dc642cb6eb9a060e54bf8d69288fbee4904", 1)  # the empty tree
    assert verify_run.run_shell("printf 'a\\377b'", tmp_path, 10)["output"] == "a" + chr(0xFFFD) + "b"


@pytest.mark.parametrize(("kind", "before", "after", "result", "counts"), [
    ("feature", "1 failed, 1 passed, 5 skipped", "1 passed, 2 skipped", "pass", {"skipped": 2}),
    ("spike", None, "1 passed, 3 xfailed", "pass", {"skipped": 3}),
    ("refactor", "2 passed, 4 skipped", "1 passed, 2 skipped", "passed_both", {"base_skipped": 4, "skipped": 2}),
    ("refactor", "2 passed, 4 skipped", "2 passed", "passed_both", {"base_skipped": 4}),
    ("refactor", "1 failed, 5 skipped", "1 passed, 2 skipped", "pass", {"skipped": 2}),
    ("refactor", "1 skipped", "1 passed, 2 skipped", "skipped", {}),
    ("feature", "1 failed", "1 passed", "pass", {}),
    ("feature", "1 failed", "custom runner reports 2 skipped", "pass", {}),
    ("feature", "1 passed", "1 passed, 2 skipped", "fail", {}),
    ("spike", None, "2 skipped", "fail", {}),
])
def test_frozen_example_records_only_skips_beside_passes(tmp_path, monkeypatch, kind, before, after, result, counts):
    ctx = SimpleNamespace(project=tmp_path, state=tmp_path / "state", local_state=tmp_path / "state")
    base = SimpleNamespace(ticket="t1", window=nullcontext)
    cases = verify_examples.tickets.ticket_dir(ctx, base.ticket) / "examples"
    cases.mkdir(parents=True)
    (cases / "accept-total.py").write_text("# run: pytest\n")
    monkeypatch.setattr(verify_examples.tickets, "judged_as", lambda *_: kind)
    monkeypatch.setattr(verify_examples.tickets, "red_at_freeze", lambda *_: {"examples/accept-total.py": "exit 1"})

    def run(path, command, project, timeout, env=None):
        summary = before if env else after
        code = int(" failed" in summary)
        return {"code": code, "result": "fail" if code else "pass", "output": f"runner-only text\n{summary} in 0.01s"}

    monkeypatch.setattr(verify_examples, "run_example", run)
    row, = verify_examples._frozen_examples(ctx, base, 60)
    assert row["result"] == ("skipped" if result == "passed_both" else result)
    assert bool(row.get("passed_both")) == (result == "passed_both")
    assert {key: row[key] for key in ("skipped", "base_skipped") if key in row} == counts
    assert "runner-only text" not in str(row)
