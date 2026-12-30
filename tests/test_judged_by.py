"""A run knows the examples it is judged by, and a pass is bound to them: no verify without the lock the run was frozen
with, no seal on a pass that is older than the freeze."""

from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest
from conftest import PLUGIN, git
from test_lean import DISCRIMINATING, TICKET, begin, example, setup_committed
from test_seal_completes import history, seal, verify

FOLDER = f".factory/tickets/{TICKET}"


def run(project: Path) -> dict:
    return json.loads((project / ".factory" / "runs" / f"{TICKET}.json").read_text(encoding="utf-8"))


def change(project: Path, files: dict[str, str]) -> None:
    for name, text in files.items():
        (project / name).write_text(text, encoding="utf-8")
    git(project, "add", *files)
    git(project, "commit", "-q", "-m", "the change")


def frozen(cli, project: Path) -> None:
    """A run in build whose one example wants value.txt to say new."""
    setup_committed(cli, project)
    assert begin(cli, project)[0] == 0
    example(project, DISCRIMINATING)
    assert cli(project, "freeze", TICKET)[0] == 0


@pytest.fixture
def put_away(cli, project: Path, tmp_path: Path) -> Path:
    """The frozen ticket's folder is out of the tree, as after git stash -u, and the change is one that passes without it."""
    frozen(cli, project)
    shutil.move(project / FOLDER, tmp_path / "away")
    change(project, {"README.md": "better words\n"})
    return tmp_path / "away"


def test_a_run_is_not_judged_while_its_lock_is_out_of_the_tree(cli, project: Path, put_away: Path):
    code, data = verify(cli, project)
    assert (code, data["error"]["code"]) == (1, "ticket_missing"), data
    assert FOLDER in data["error"]["message"] and "git stash list" in data["error"]["message"]


def test_the_refusal_spends_no_attempt_and_moves_no_phase(cli, project: Path, put_away: Path):
    before = run(project)
    assert verify(cli, project)[0] == 1
    assert run(project) == before


def test_with_the_lock_back_the_run_is_judged_by_its_examples(cli, project: Path, put_away: Path):
    shutil.move(put_away, project / FOLDER)
    code, data = verify(cli, project)
    assert (code, data["verdict"]) == (0, "fail"), data  # README.md alone does not make value.txt say new
    change(project, {"value.txt": "new\n"})
    assert verify(cli, project)[1]["verdict"] == "pass"
    assert seal(cli, project)[1]["phase"] == "done"


def test_other_examples_do_not_take_the_place_of_the_ones_put_away(cli, project: Path, put_away: Path):
    example(project, "# run: test -f README.txt\n")
    code, data, _ = cli(project, "freeze", TICKET)
    assert (code, data["error"]["code"]) == (1, "ticket_missing"), data
    assert not (project / FOLDER / "examples.lock").exists()


def test_another_lock_in_the_tree_is_not_the_one_the_run_is_judged_by(cli, project: Path):
    frozen(cli, project)
    lock = project / FOLDER / "examples.lock"
    lock.write_text(lock.read_text(encoding="utf-8").replace('"files": {', '"files": {"examples/more.md": "0",'), encoding="utf-8")
    code, data = verify(cli, project)
    assert (code, data["error"]["code"]) == (1, "ticket_missing") and "another one" in data["error"]["message"], data


def test_a_ticket_frozen_before_its_run_binds_the_run_from_its_start(cli, project: Path, tmp_path: Path):
    setup_committed(cli, project)
    (project / FOLDER).mkdir(parents=True)
    (project / FOLDER / "ticket.md").write_text("---\nkind: feature\n---\n\nSay new.\n\nlane: fast\n", encoding="utf-8")
    example(project, DISCRIMINATING)
    assert cli(project, "freeze", TICKET)[0] == 0
    assert begin(cli, project)[0] == 0
    shutil.move(project / FOLDER / "examples.lock", tmp_path / "lock")
    change(project, {"README.md": "better words\n"})
    assert verify(cli, project)[1]["error"]["code"] == "ticket_missing"


def test_a_lock_taken_off_binds_nothing(cli, project: Path):
    """freeze --undo says so on the run: it is judged as a ticket with no frozen examples, and its report says that."""
    frozen(cli, project)
    assert cli(project, "freeze", TICKET, "--undo")[0] == 0
    shutil.rmtree(project / FOLDER / "examples")
    change(project, {"README.md": "better words\n"})
    code, data = verify(cli, project)
    assert (code, data["verdict"]) == (0, "pass"), data
    assert [item["detail"] for item in data["evidence"] if item["check"] == "verify-lock"] == ["no examples.lock"]


def test_a_run_from_before_the_notes_is_judged_as_it_was(cli, project: Path, put_away: Path):
    path = project / ".factory" / "runs" / f"{TICKET}.json"
    old = run(project)
    old["history"] = [entry for entry in old["history"] if entry["event"] != "frozen"]
    path.write_text(json.dumps(old), encoding="utf-8")
    assert verify(cli, project)[1]["verdict"] == "pass"


def passed_unfrozen(cli, project: Path) -> None:
    """A pass with no frozen example, then the examples are written and frozen."""
    setup_committed(cli, project)
    assert begin(cli, project)[0] == 0
    change(project, {"README.md": "better words\n"})
    assert verify(cli, project)[1]["verdict"] == "pass"
    example(project, DISCRIMINATING)
    code, data, _ = cli(project, "freeze", TICKET)
    assert code == 0, data


def test_a_pass_older_than_the_freeze_is_not_sealed(cli, project: Path):
    passed_unfrozen(cli, project)
    code, data = seal(cli, project)
    assert (code, data["error"]["code"]) == (1, "unbound_verdict"), data
    assert f"factory verify {TICKET}" in data["error"]["message"]
    assert run(project)["phase"] == "integrate"


def test_the_verify_after_the_freeze_runs_the_examples_on_the_change(cli, project: Path):
    passed_unfrozen(cli, project)
    code, data = verify(cli, project)
    assert (code, data["verdict"], data["phase"]) == (0, "fail", "build"), data
    change(project, {"value.txt": "new\n"})
    assert verify(cli, project)[1]["verdict"] == "pass"
    assert seal(cli, project)[1]["phase"] == "done"


def test_a_lock_that_cannot_be_read_refuses_before_the_pass_goes(cli, project: Path):
    """A refusal changes nothing: verify reads the lock before it takes a verified run back to build."""
    frozen(cli, project)
    change(project, {"value.txt": "new\n"})
    assert verify(cli, project)[1]["verdict"] == "pass"
    (project / "value.txt").write_text("new\nmore\n", encoding="utf-8")  # the pass no longer covers the patch
    path = project / ".factory" / "runs" / f"{TICKET}.json"
    old = run(project)
    old["history"] = [entry for entry in old["history"] if entry["event"] != "frozen"]  # a run from before the notes
    path.write_text(json.dumps(old), encoding="utf-8")
    (project / FOLDER / "examples.lock").write_text('{"schema": 1}', encoding="utf-8")
    code, data = verify(cli, project)
    assert (code, data["error"]["code"]) == (1, "corrupt_json"), data
    assert run(project) == old


def test_a_pass_is_bound_to_the_lock_it_was_judged_by(cli, project: Path):
    frozen(cli, project)
    change(project, {"value.txt": "new\n"})
    assert verify(cli, project)[1]["verdict"] == "pass"
    bound = [entry["detail"]["binding"] for entry in history(project) if entry["event"] == "verdict"][-1]
    noted = [entry["detail"]["lock"] for entry in history(project) if entry["event"] == "frozen"]
    assert noted == [bound["lock"]] and len(bound["lock"]) == 64


def test_an_absent_lock_note_does_not_reject_a_pass_with_current_checks():
    """binding.check asks about the lock only where the pass names one."""
    from factory_cli import binding
    from factory_cli.common import Context
    record = {"ticket": "t", "history": [
        {"event": "verdict", "detail": {"verdict": "pass", "binding": {"patch_id": "p", "diff_sha256": "d"}}},
        {"event": "frozen", "detail": {"lock": "x"}}]}
    assert binding.judged_by(record) == "x"
    from factory_cli.common import FactoryError

    ctx = Context(PLUGIN, PLUGIN)
    with pytest.raises(FactoryError, match="project or feature checks") as stale:
        binding.check(ctx, {**record, "base_sha": "0" * 40})
    assert stale.value.code == "unbound_verdict"
    record["history"][0]["detail"]["binding"]["checks"] = binding.check_inputs(ctx, [])
    with pytest.raises(FactoryError) as refused:
        binding.check(ctx, {**record, "base_sha": "0" * 40})
    assert refused.value.code == "git_failed"
