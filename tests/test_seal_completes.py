"""A verified run must be able to finish: verify never passes a patch it cannot bind, and a run whose
binding no longer holds has a way back through verify (outcome audit, 2026-12-15)."""

from __future__ import annotations

import json
import subprocess
from contextlib import contextmanager
from pathlib import Path

import pytest
from conftest import PLUGIN, git
from test_lean import DISCRIMINATING, SESSION, TICKET, begin, example, setup_committed

EVAL = PLUGIN / "evals" / "loop-behaviour"


def built(cli, project: Path) -> None:
    """Up to the edit: a claimed run on its branch with one frozen example the change will satisfy."""
    setup_committed(cli, project)
    assert begin(cli, project)[0] == 0
    example(project, DISCRIMINATING)
    assert cli(project, "freeze", TICKET)[0] == 0
    (project / "value.txt").write_text("new\n", encoding="utf-8")
    git(project, "add", "value.txt")
    git(project, "commit", "-q", "-m", "feat: new value")


def verify(cli, project: Path, ticket: str = TICKET):
    return cli(project, "verify", ticket, "--session", SESSION, "--timeout", "30")[:2]


def seal(cli, project: Path, ticket: str = TICKET):
    return cli(project, "seal", ticket, "--session", SESSION)[:2]


def history(project: Path, ticket: str = TICKET) -> list[dict]:
    return json.loads((project / ".factory" / "runs" / f"{ticket}.json").read_text(encoding="utf-8"))["history"]


def last_binding(project: Path) -> dict | None:
    return [e["detail"]["binding"] for e in history(project) if e["event"] == "verdict"][-1]


@contextmanager
def masked(project: Path):
    """An untracked file git cannot read, as Claude Code's Linux sandbox leaves .bashrc in the checkout."""
    path = project / ".bashrc"
    path.write_text("masked\n", encoding="utf-8")
    path.chmod(0)
    try:
        yield path
    finally:
        path.chmod(0o600)


@pytest.fixture
def unreadable(cli, project: Path):
    built(cli, project)
    with masked(project) as path:
        yield path


def test_a_run_finishes_beside_an_untracked_file_git_cannot_read(cli, project: Path, unreadable: Path):
    code, data = verify(cli, project)
    assert code == 0 and data["verdict"] == "pass", data
    code, data = seal(cli, project)
    assert code == 0 and data["phase"] == "done", data


def test_the_binding_names_what_it_left_out(cli, project: Path, unreadable: Path):
    assert verify(cli, project)[0] == 0
    assert last_binding(project)["skipped"] == [".bashrc"]


def test_a_run_finishes_beside_a_nested_repository_with_no_commit(cli, project: Path):
    built(cli, project)
    nested = project / "scratch"
    nested.mkdir()
    git(nested, "init", "-q")
    (nested / "note.txt").write_text("x\n", encoding="utf-8")
    assert verify(cli, project)[1]["verdict"] == "pass"
    code, data = seal(cli, project)
    assert code == 0 and data["phase"] == "done", data


def test_an_untracked_readable_file_is_still_part_of_the_patch(cli, project: Path, unreadable: Path):
    assert verify(cli, project)[1]["verdict"] == "pass"
    (project / "extra.py").write_text("print('late')\n", encoding="utf-8")
    code, data = seal(cli, project)
    assert code == 1 and data["error"]["code"] == "patch_changed", data


def test_no_pass_is_recorded_for_a_patch_git_cannot_read(cli, project: Path, tmp_path: Path):
    from test_runs import T, advance, record_file, verdict
    assert cli(project, "run", "create", T, "--branch", "feat/x", "--base-sha", "0" * 40)[0] == 0
    assert cli(project, "run", "claim", T, "--session", "session-a")[0] == 0
    for phase in ("plan", "build", "verify"):
        assert advance(cli, project, phase)[0] == 0
    code, data, _ = verdict(cli, project, tmp_path, "pass")
    assert code == 1 and data["error"]["code"] == "unbound_verdict", data
    assert json.loads(record_file(project).read_text(encoding="utf-8"))["phase"] == "verify"


def test_a_binding_failure_at_the_end_of_verify_is_environment_not_pass(cli, project: Path, monkeypatch):
    """The checks ran and passed, then git could not read the patch: the verdict says so and names the error."""
    from factory_cli import binding, verify_run
    from factory_cli.common import Context, FactoryError
    built(cli, project)

    def refuse(*_args, **_kwargs):
        raise FactoryError("git_failed", "git cannot stage the working tree: planted")

    monkeypatch.setattr(binding, "bind", refuse)
    monkeypatch.setenv("FACTORY_NOW", "2026-01-01T00:00:00Z")  # inside the lease the CLI helper opened
    monkeypatch.delenv("CLAUDE_CODE_SESSION_ID", raising=False)
    result = verify_run.verify(Context(project, PLUGIN), TICKET, SESSION, 30)
    assert result["verdict"] == "environment" and "planted" in result["brief"], result


def test_an_edit_after_the_pass_can_be_verified_again_and_sealed(cli, project: Path):
    built(cli, project)
    assert verify(cli, project)[1]["phase"] == "integrate"
    (project / "value.txt").write_text("new\nmore\n", encoding="utf-8")
    git(project, "commit", "-qam", "feat: more")
    code, data = seal(cli, project)
    assert code == 1 and data["error"]["code"] == "patch_changed", data
    code, data = verify(cli, project)  # the command the refusal names
    assert code == 0 and data["phase"] == "integrate", data
    code, data = seal(cli, project)
    assert code == 0 and data["phase"] == "done", data


def test_verify_again_on_the_verified_patch_points_at_seal(cli, project: Path):
    built(cli, project)
    assert verify(cli, project)[1]["phase"] == "integrate"
    code, data = verify(cli, project)
    assert code == 1 and data["error"]["code"] == "wrong_phase", data
    assert "factory seal" in data["error"]["message"], data


def test_a_pass_an_older_kernel_left_unbound_can_be_verified_again(cli, project: Path):
    built(cli, project)
    assert verify(cli, project)[1]["phase"] == "integrate"
    path = project / ".factory" / "runs" / f"{TICKET}.json"
    doc = json.loads(path.read_text(encoding="utf-8"))
    for entry in doc["history"]:
        if entry["event"] == "verdict":
            entry["detail"]["binding"] = None
    path.write_text(json.dumps(doc), encoding="utf-8")
    assert seal(cli, project)[1]["error"]["code"] == "unbound_verdict"
    assert verify(cli, project)[1]["phase"] == "integrate"
    code, data = seal(cli, project)
    assert code == 0 and data["phase"] == "done", data


def test_the_loop_eval_ticket_reaches_done_by_the_skills_commands(cli, tmp_path: Path):
    """The eval fixture, driven by the exact commands start and loop name, with a masked dotfile beside it."""
    work, ticket = tmp_path / "work", "cli-version-flag"
    work.mkdir()
    subprocess.run(["bash", str(EVAL / "scaffold.sh")], cwd=work, check=True, capture_output=True)
    git(work, "config", "user.email", "test@example.com")
    git(work, "config", "user.name", "Test")
    with masked(work):
        code, data, _ = cli(work, "begin", ticket, "--session", SESSION)
        assert code == 0, data
        if data["phase"] == "plan":
            code, data, _ = cli(work, "run", "advance", ticket, "build", "--session", SESSION)
            assert code == 0, data
        source = (work / "cli.py").read_text(encoding="utf-8")
        flag = "parser.add_argument('--version', action='version', version='0.1.0')\n    "
        (work / "cli.py").write_text(source.replace("args = parser", flag + "args = parser"), encoding="utf-8")
        git(work, "add", "cli.py")
        git(work, "commit", "-q", "-m", "feat(cli): add --version")
        code, data = verify(cli, work, ticket)
        assert code == 0 and data["verdict"] == "pass", data
        code, data = seal(cli, work, ticket)
        assert code == 0 and data["phase"] == "done", data
