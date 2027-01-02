"""Principles to checks: enforced only when proven on a planted break (pending director sign-off)."""

from __future__ import annotations

from pathlib import Path

from conftest import git
from factory_cli import principle_checks
from test_land import TIMEOUT, integration, start


def principle(cli, project: Path, text: str) -> str:
    code, data, _ = cli(project, "intent", "append", "--type", "principle", "--text", text)
    assert code == 0, data
    return data["id"]


def break_patch(project: Path, tmp_path: Path, name: str, text: str) -> Path:
    """A patch that adds name with text, made with git and left out of the checkout."""
    (project / name).write_text(text, encoding="utf-8")
    git(project, "add", "-N", name)
    patch = tmp_path / f"{name}.patch"
    patch.write_text(git(project, "diff", "--", name) + "\n", encoding="utf-8")
    git(project, "rm", "-q", "--cached", name)
    (project / name).unlink()
    return patch


def ready(cli, project: Path, tmp_path: Path) -> tuple[str, Path]:
    integration(cli, project)
    pid = principle(cli, project, "Library code never prints.")
    git(project, "add", "-A")
    git(project, "commit", "-q", "-m", "principle")
    return pid, break_patch(project, tmp_path, "lib.py", "def f():\n    print('x')\n")


def test_added_lines_cover_edits_and_untracked_files(cli, project: Path):
    integration(cli, project)
    base = git(project, "rev-parse", "HEAD")
    (project / "a.txt").write_text("1\nTODO two\n", encoding="utf-8")
    (project / "new.py").write_text("ok\nTODO\n", encoding="utf-8")
    hits = principle_checks.grep(project, base, {"grep": "TODO", "scope": []})
    assert hits == ["a.txt:2", "new.py:2"]
    assert principle_checks.grep(project, base, {"grep": "TODO", "scope": ["*.py"]}) == ["new.py:2"]


def test_grep_rules_share_one_diff_until_a_command_changes_the_tree(project, monkeypatch):
    from types import SimpleNamespace
    from unittest.mock import patch

    from conftest import PLUGIN
    from factory_cli.common import Context

    checks = [{"principle": "I1", "grep": "TODO"}, {"principle": "I2", "grep": "draft"},
              {"principle": "I3", "command": "printf 'draft' > note.txt"},
              {"principle": "I4", "grep": "draft", "scope": ["*.txt"]},
              {"principle": "I5", "grep": "draft", "scope": ["*.py"]}]
    monkeypatch.setattr(principle_checks, "show", lambda ctx: {"enforced": checks, "advisory": [], "coverage_gaps": []})
    ctx, base = Context(project, PLUGIN), SimpleNamespace(sha="HEAD")
    with patch.object(principle_checks, "added_lines", wraps=principle_checks.added_lines) as read:
        rows, _, rules = principle_checks.evidence(ctx, base, 10)
        assert [r["result"] for r in rows] == ["pass", "pass", "pass", "fail", "pass"]
        assert rows[3]["detail"] == "violates at note.txt:1"
        assert rules == principle_checks.definitions(checks)
        assert read.call_count == 2
        checks[:] = checks[:2]
        assert principle_checks.evidence(ctx, base, 10)[0][-1]["result"] == "fail"
        assert read.call_count == 3


def test_a_grep_check_is_proven_on_its_break(cli, project: Path, tmp_path: Path):
    pid, patch = ready(cli, project, tmp_path)
    code, data, _ = cli(project, "principle", "prove", pid, "--grep", r"\bprint\(", "--scope", "*.py",
                        "--break", str(patch))
    assert code == 0 and data["proven"] is True, data
    assert data["broken"]["detail"] == "lib.py:2"
    shown = cli(project, "principle", "show")[1]
    assert ([c["principle"] for c in shown["enforced"]], shown["advisory"]) == ([pid], [])


def test_a_check_its_break_does_not_trip_stays_advisory(cli, project: Path, tmp_path: Path):
    pid, patch = ready(cli, project, tmp_path)
    code, data, _ = cli(project, "principle", "prove", pid, "--grep", "logging", "--break", str(patch))
    assert code == 0 and data["proven"] is False, data
    shown = cli(project, "principle", "show")[1]
    assert (shown["enforced"], shown["unproven"], shown["advisory"]) == ([], [pid], [pid])


def test_an_unknown_principle_is_refused(cli, project: Path, tmp_path: Path):
    _pid, patch = ready(cli, project, tmp_path)
    code, data, _ = cli(project, "principle", "prove", "I99", "--grep", "x", "--break", str(patch))
    assert code == 1 and data["error"]["code"] == "unknown_principle", data


def test_verify_blocks_a_proven_violation_with_file_and_line(cli, project: Path, tmp_path: Path):
    pid, patch = ready(cli, project, tmp_path)
    other = principle(cli, project, "Prefer small functions.")
    git(project, "add", "-A")
    git(project, "commit", "-q", "-m", "second principle")
    assert cli(project, "principle", "prove", pid, "--grep", r"\bprint\(", "--break", str(patch))[1]["proven"]
    lane = start(cli, project, "t1", "grep -qx new value.txt")
    (lane / "value.txt").write_text("new\n", encoding="utf-8")
    (lane / "tool.py").write_text("print('hi')\n", encoding="utf-8")
    code, data, _ = cli(lane, "verify", "t1", "--session", "t1", *TIMEOUT)
    assert code == 0 and data["verdict"] == "fail", data
    found = {e["check"]: e for e in data["evidence"]}[f"principle {pid}"]
    assert (found["result"], found["detail"]) == ("fail", "violates at tool.py:1"), found
    assert data["principles"]["advisory"] == [other]
    (lane / "tool.py").write_text("VALUE = 1\n", encoding="utf-8")
    code, data, _ = cli(lane, "verify", "t1", "--session", "t1", *TIMEOUT)
    assert code == 0 and data["verdict"] == "pass", data


def test_a_command_check_must_pass_untouched_and_fail_on_its_break(cli, project: Path, tmp_path: Path):
    integration(cli, project)
    pid = principle(cli, project, "Adding numbers stays exact.")
    (project / "calc.py").write_text("def add(a, b):\n    return a + b\n", encoding="utf-8")
    (project / "test_calc.py").write_text("from calc import add\n\n\ndef test_add():\n    assert add(1, 2) == 3\n",
                                          encoding="utf-8")
    git(project, "add", "-A")
    git(project, "commit", "-q", "-m", "calc")
    (project / "calc.py").write_text("def add(a, b):\n    return a - b\n", encoding="utf-8")
    patch = tmp_path / "calc.patch"
    patch.write_text(git(project, "diff") + "\n", encoding="utf-8")
    git(project, "checkout", "--", "calc.py")
    code, data, _ = cli(project, "principle", "prove", pid, "--command", "python3 -m pytest -q test_calc.py",
                        "--break", str(patch))
    assert code == 0 and (data["untouched"]["result"], data["broken"]["result"], data["proven"]) == (
        "pass", "fail", True), data


def replace_entry(cli, project: Path, prior: str, kind: str = "principle") -> str:
    code, data, _ = cli(project, "intent", "append", "--type", kind, "--supersedes", prior,
                        "--text", f"New rule replacing {prior}")
    assert code == 0, data
    return data["id"]


def test_replacement_reports_lost_check_without_changing_verdict(cli, project: Path, tmp_path: Path):
    old, patch = ready(cli, project, tmp_path)
    assert cli(project, "principle", "prove", old, "--grep", "print", "--break", str(patch))[1]["proven"]
    new = replace_entry(cli, project, old)
    git(project, "add", "-A")
    git(project, "commit", "-qm", "replace principle")
    state = cli(project, "principle", "show")[1]
    assert state["enforced"] == [] and state["advisory"] == [new]
    gap, = state["coverage_gaps"]
    assert gap["previous"] == [old] and gap["principle"] == new
    assert f"factory principle prove {new}" in gap["action"] and "--break" in gap["action"]
    lane = start(cli, project, "t1", "grep -qx new value.txt")
    (lane / "value.txt").write_text("new\n", encoding="utf-8")
    (lane / "lib.py").write_text("print('x')\n", encoding="utf-8")
    code, data, _ = cli(lane, "verify", "t1", "--session", "t1", *TIMEOUT)
    assert code == 0 and data["verdict"] == "pass", data
    assert data["principles"]["coverage_gaps"] == [gap]
    assert old in data["brief"] and new in data["brief"] and gap["action"] in data["brief"]
    assert all(e["check"] != f"principle {old}" for e in data["evidence"])


def test_gap_follows_rewording_and_clears_after_proof(cli, project: Path, tmp_path: Path):
    old, patch = ready(cli, project, tmp_path)
    assert cli(project, "principle", "prove", old, "--grep", "print", "--break", str(patch))[1]["proven"]
    mid = replace_entry(cli, project, old)
    new = replace_entry(cli, project, mid)
    assert not cli(project, "principle", "prove", new, "--grep", "missing", "--break", str(patch))[1]["proven"]
    gap, = cli(project, "principle", "show")[1]["coverage_gaps"]
    assert (gap["previous"], gap["principle"]) == ([old], new)
    assert cli(project, "principle", "prove", new, "--grep", "print", "--break", str(patch))[1]["proven"]
    state = cli(project, "principle", "show")[1]
    assert state["coverage_gaps"] == [] and state["advisory"] == []
    assert [check["principle"] for check in state["enforced"]] == [new]


def test_retirement_and_rewording_advice_have_no_gap(cli, project: Path, tmp_path: Path):
    old, patch = ready(cli, project, tmp_path)
    assert cli(project, "principle", "prove", old, "--grep", "print", "--break", str(patch))[1]["proven"]
    replace_entry(cli, project, old, "note")
    advice = principle(cli, project, "Prefer short functions.")
    new = replace_entry(cli, project, advice)
    state = cli(project, "principle", "show")[1]
    assert state["coverage_gaps"] == [] and state["advisory"] == [new]
