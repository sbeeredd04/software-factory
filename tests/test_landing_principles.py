"""Local integration checks what would enter the branch, including unmerged prerequisites."""

import shlex
import time
from concurrent.futures import ThreadPoolExecutor

import pytest

from conftest import git
from factory_cli import principle_checks
from test_land import TIMEOUT, finish, land, results, settled, start
from test_rule_handoff import PRINT, PYTHON, prove, verified


@pytest.mark.parametrize("initial,scope", [(r"print\('x'", PYTHON), (PRINT, ("lib.py",))])
def test_land_checks_inherited_lines_and_accepts_a_repair(cli, project, tmp_path, initial, scope):
    parent, pid, patch = verified(cli, project, tmp_path, initial, scope)
    child = start(cli, project, "child", "grep -qx yes child.txt")
    git(child, "merge", "-q", "--ff-only", "factory/t1")
    prove(cli, project, pid, patch, PRINT, PYTHON)
    change = finish(cli, child, "child", {"child.txt": "yes\n"})
    assert results(change["evidence"])[f"principle {pid}"] == "pass"

    before = git(project, "rev-parse", "dev")
    code, data = land(cli, child, "child")
    assert code == 0 and not data["landed"] and data["phase"] == "build", data
    assert git(project, "rev-parse", "dev") == before and settled(project)
    assert not (project / "tool.py").exists()
    assert results(data["evidence"])[f"principle {pid}"] == "fail"
    assert f"principle {pid}" in data["next_step"] and "tool.py:2" in data["next_step"]
    assert "factory verify child" in data["next_step"]
    assert cli(parent, "run", "show", "t1")[1]["phase"] == "integrate"
    # The child may fix the inherited line without changing the parent's branch.
    (child / "tool.py").write_text("def run():\n    return 'new'\n", encoding="utf-8")
    git(child, "commit", "-qam", "fix: return the result")
    assert cli(child, "verify", "child", "--session", "child", *TIMEOUT)[1]["verdict"] == "pass"
    code, data = land(cli, child, "child")
    assert code == 0 and data["landed"] and data["phase"] == "done", data
    assert results(data["evidence"])[f"principle {pid}"] == "pass"
    assert git(project, "rev-parse", "dev") == data["merge"]
    assert "print(" not in (project / "tool.py").read_text(encoding="utf-8")
    assert "print(" in (parent / "tool.py").read_text(encoding="utf-8")


def test_integrated_lines_are_outside_the_new_merge(cli, project, tmp_path):
    parent, pid, patch = verified(cli, project, tmp_path, r"print\('x'")
    assert land(cli, parent, "t1")[1]["landed"]
    prove(cli, project, pid, patch, PRINT, PYTHON)
    lane = start(cli, project, "add", "grep -qx yes add.txt")
    finish(cli, lane, "add", {"add.txt": "yes\n"})
    code, data = land(cli, lane, "add")
    assert code == 0 and data["landed"], data
    assert results(data["evidence"])[f"principle {pid}"] == "pass"
    assert "print(" in (project / "tool.py").read_text(encoding="utf-8")


def test_only_staged_additions_count_even_under_diff_attributes(project):
    (project / ".gitattributes").write_text("*.py -diff\n", encoding="utf-8")
    git(project, "add", ".gitattributes")
    git(project, "commit", "-qm", "baseline")
    candidate = project / "change with spaces.py"
    candidate.write_text("one\nprint(2)\n", encoding="utf-8")
    (project / "data.py").write_bytes(b"print(1)\x00")
    git(project, "add", "-A")
    candidate.write_bytes(b"now different\x00")
    (project / "extra.py").write_text("print(3)\n", encoding="utf-8")
    checks = {"I1": {"grep": PRINT}, "I2": {"grep": PRINT, "scope": ["extra.py"]},
              "I3": {"command": "false"}}
    evidence = principle_checks.landing_evidence(project, "HEAD", checks)
    assert results(evidence) == {"principle I1": "fail", "principle I2": "pass"}
    assert evidence[0]["detail"] == "violates at change with spaces.py:2"


def test_landing_without_regexes_needs_no_git_reader(tmp_path):
    assert principle_checks.landing_evidence(tmp_path, "HEAD", {"I1": {"command": "false"}}) == []


def test_landing_uses_project_paths_and_ignores_deletions_and_kernel_state(project):
    root = project / "module"
    root.mkdir()
    (root / ".gitattributes").write_text("*.py -diff\n", encoding="utf-8")
    (root / "obsolete.py").write_text("print(1)\n", encoding="utf-8")
    git(project, "add", "-A")
    git(project, "commit", "-qm", "baseline")
    (root / "obsolete.py").unlink()
    (root / ".factory").mkdir()
    for folder in (root, root / ".factory", project):
        (folder / "new.py").write_text("print(1)\n", encoding="utf-8")
    (root / "image.py").write_bytes(b"\0print(1)" * 50000)
    git(project, "add", "-A")
    evidence = principle_checks.landing_evidence(root, "HEAD", {"I1": {"grep": PRINT}})
    assert evidence[0]["detail"] == "violates at new.py:1"


def test_rule_retired_during_integration_does_not_charge_a_failed_attempt(cli, project, tmp_path):
    _, pid, patch = verified(cli, project, tmp_path, r"print\('x'")
    started, resume = tmp_path / "started", tmp_path / "resume"
    check = (
        f"if test -e .git/MERGE_HEAD; then touch {shlex.quote(str(started))}; "
        f"while ! test -e {shlex.quote(str(resume))}; do sleep 0.05; done; fi\n"
        "grep -qx ready child.txt"
    )
    child = start(cli, project, "child", check)
    git(child, "merge", "-q", "--ff-only", "factory/t1")
    prove(cli, project, pid, patch, PRINT, PYTHON)
    finish(cli, child, "child", {"child.txt": "ready\n"})
    before = git(project, "rev-parse", "dev")
    with ThreadPoolExecutor(max_workers=1) as pool:
        job = pool.submit(land, cli, child, "child")
        try:
            deadline = time.monotonic() + 20
            while not started.exists() and not job.done() and time.monotonic() < deadline:
                time.sleep(0.05)
            assert started.exists()
            code, retired, _ = cli(project, "intent", "append", "--type", "note", "--supersedes", pid,
                                   "--text", "Retire the print rule.")
            assert code == 0, retired
            assert not cli(project, "principle", "show")[1]["enforced"]
        finally:
            resume.touch()
        code, response = job.result()
    assert code == 1 and response["error"]["code"] == "unbound_verdict", response
    assert git(project, "rev-parse", "dev") == before and settled(project)
    record = cli(child, "run", "show", "child")[1]
    assert (record["phase"], record["attempts"]) == ("integrate", 0)
    assert cli(child, "verify", "child", "--session", "child", *TIMEOUT)[1]["verdict"] == "pass"
    assert land(cli, child, "child")[1]["landed"]
