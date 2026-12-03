"""Completion gate and red-first freeze (verification spec, slice 1).

The examples here are real pytest files run by the real CLI in a temp project, so these
tests start a few pytest subprocesses. No network, no model.
"""

from __future__ import annotations

import json
import shlex
import sys
from pathlib import Path

from conftest import PLUGIN

PY = shlex.quote(sys.executable)
ACCEPT = (
    f"# run: {PY} -m pytest -q .factory/tickets/T1/examples/accept-add.py\n"
    "import calc\n\n\ndef test_add():\n    assert calc.add(2, 3) == 5\n"
)
REJECT = (
    f"# run: {PY} -m pytest -q .factory/tickets/T1/examples/reject-text.py\n"
    "import pytest\nimport calc\n\n\ndef test_refuses_text():\n"
    "    with pytest.raises(TypeError):\n        calc.add('2', 3)\n"
)
GOOD = "def add(a, b):\n    if not isinstance(a, int) or not isinstance(b, int):\n        raise TypeError\n    return a + b\n"
STUB = "def add(a, b):\n    return 0\n"


def examples_dir(root: Path, ticket: str = "T1") -> Path:
    path = root / ".factory" / "tickets" / ticket / "examples"
    path.mkdir(parents=True, exist_ok=True)
    return path


def write_cases(root: Path, kind: str | None = None) -> Path:
    examples = examples_dir(root)
    (examples / "accept-add.py").write_text(ACCEPT, encoding="utf-8")
    (examples / "reject-text.py").write_text(REJECT, encoding="utf-8")
    if kind:
        (examples.parent / "ticket.md").write_text(f"---\nkind: {kind}\n---\n# T1\n", encoding="utf-8")
    return examples


def overrides(root: Path, text: str) -> None:
    path = root / ".factory" / "overrides.toml"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def run_in_build(root: Path, cli, session: str = "S1") -> None:
    assert cli(root, "run", "create", "T1", "--branch", "b", "--base-sha", "0" * 40)[0] == 0
    assert cli(root, "run", "claim", "T1", "--session", session)[0] == 0
    assert cli(root, "run", "advance", "T1", "plan", "--session", session)[0] == 0
    assert cli(root, "run", "advance", "T1", "build", "--session", session)[0] == 0


def stop_event(session: str = "S1", active: bool = False) -> str:
    return json.dumps({"session_id": session, "hook_event_name": "Stop", "stop_hook_active": active})


# ---------- red-first freeze ----------

def test_freeze_accepts_cases_that_fail_before_the_build(project, cli):
    write_cases(project)
    (project / "calc.py").write_text(STUB, encoding="utf-8")
    code, data, _ = cli(project, "freeze", "T1")
    assert code == 0, data
    assert data["red_first"]["checked"] == [{"case": ".factory/tickets/T1/examples/accept-add.py", "exit_code": 1}]
    assert (project / ".factory" / "tickets" / "T1" / "examples.lock").is_file()


def test_freeze_counts_a_missing_module_as_red(project, cli):
    write_cases(project)
    code, data, _ = cli(project, "freeze", "T1")
    assert code == 0, data
    assert data["red_first"]["checked"][0]["exit_code"] == 2


def test_freeze_refuses_an_accept_case_that_already_passes(project, cli):
    write_cases(project)
    (project / "calc.py").write_text(GOOD, encoding="utf-8")
    code, data, _ = cli(project, "freeze", "T1")
    assert code == 1
    assert data["error"]["code"] == "not_red"
    assert not (project / ".factory" / "tickets" / "T1" / "examples.lock").exists()


def test_freeze_refuses_a_case_that_cannot_run(project, cli):
    examples = examples_dir(project)
    (examples / "accept-add.py").write_text(ACCEPT.replace("accept-add.py\n", "accept-nope.py\n", 1), encoding="utf-8")
    (examples / "NO_REJECT.md").write_text("nothing to refuse\n", encoding="utf-8")
    code, data, _ = cli(project, "freeze", "T1")
    assert code == 1
    assert data["error"]["code"] == "case_error"


def test_freeze_skips_red_first_for_refactors(project, cli):
    write_cases(project, kind="refactor")
    (project / "calc.py").write_text(GOOD, encoding="utf-8")
    code, data, _ = cli(project, "freeze", "T1")
    assert code == 0, data
    assert data["red_first"]["skipped"].startswith("refactor")


def test_freeze_red_first_can_be_turned_off(project, cli):
    write_cases(project)
    (project / "calc.py").write_text(GOOD, encoding="utf-8")
    overrides(project, "[freeze]\nred_first = false\n")
    code, data, _ = cli(project, "freeze", "T1")
    assert code == 0, data
    assert data["red_first"]["skipped"] == "freeze.red_first is false"


def test_freeze_lists_non_pytest_cases_as_unchecked(project, cli):
    examples = examples_dir(project)
    (examples / "accept-basic.md").write_text("given a, expect b\n", encoding="utf-8")
    (examples / "NO_REJECT.md").write_text("nothing to refuse\n", encoding="utf-8")
    code, data, _ = cli(project, "freeze", "T1")
    assert code == 0
    assert data["red_first"]["unchecked"] == [".factory/tickets/T1/examples/accept-basic.md"]


# ---------- factory gate ID ----------

def frozen_project(project, cli) -> None:
    write_cases(project)
    (project / "calc.py").write_text(STUB, encoding="utf-8")
    assert cli(project, "freeze", "T1")[0] == 0


def results(data: dict) -> dict[str, str]:
    return {item["check"].rsplit("/", 1)[-1]: item["result"] for item in data["items"]}


def test_gate_fails_before_the_build_and_passes_after(project, cli):
    frozen_project(project, cli)
    code, data, _ = cli(project, "gate", "T1")
    assert code == 0 and data["ok"] is False
    assert results(data)["accept-add.py"] == "fail"
    (project / "calc.py").write_text(GOOD, encoding="utf-8")
    code, data, _ = cli(project, "gate", "T1")
    assert data["ok"] is True, data
    assert results(data) == {"verify-lock": "pass", "accept-add.py": "pass", "reject-text.py": "pass",
                             "test": "skipped", "lint": "skipped", "types": "skipped"}


def test_gate_fails_when_examples_changed_after_freeze(project, cli):
    frozen_project(project, cli)
    (project / "calc.py").write_text(GOOD, encoding="utf-8")
    path = examples_dir(project) / "accept-add.py"
    path.write_text(path.read_text(encoding="utf-8") + "\n", encoding="utf-8")
    _, data, _ = cli(project, "gate", "T1")
    assert data["ok"] is False and "verify-lock" in data["failing"]


def test_gate_runs_configured_checks_including_types(project, cli):
    frozen_project(project, cli)
    (project / "calc.py").write_text(GOOD, encoding="utf-8")
    ok_cmd = f"{PY} -c pass"
    bad_cmd = f"{PY} -c \"raise SystemExit(3)\""
    overrides(project, f"[checks]\ntest = [{json.dumps(ok_cmd)}]\nlint = []\ntypes = [{json.dumps(bad_cmd)}]\n")
    _, data, _ = cli(project, "gate", "T1")
    assert data["ok"] is False
    assert data["failing"] == ["types"]
    assert results(data)["test"] == "pass"


def test_gate_refuses_a_check_that_needs_a_shell(project, cli):
    frozen_project(project, cli)
    (project / "calc.py").write_text(GOOD, encoding="utf-8")
    overrides(project, '[checks]\ntest = ["true && true"]\n')
    _, data, _ = cli(project, "gate", "T1")
    assert data["ok"] is False and results(data)["test"] == "error"


def test_gate_unchecked_cases_report_or_block(project, cli):
    examples = examples_dir(project)
    (examples / "accept-basic.md").write_text("given a, expect b\n", encoding="utf-8")
    (examples / "NO_REJECT.md").write_text("nothing to refuse\n", encoding="utf-8")
    assert cli(project, "freeze", "T1")[0] == 0
    _, data, _ = cli(project, "gate", "T1")
    assert data["ok"] is True and data["unchecked"] == [".factory/tickets/T1/examples/accept-basic.md"]
    overrides(project, '[gate]\nunchecked_cases = "block"\n')
    _, data, _ = cli(project, "gate", "T1")
    assert data["ok"] is False


def test_gate_needs_a_ticket_without_hook(project, cli):
    code, data, _ = cli(project, "gate")
    assert code == 1 and data["error"]["code"] == "usage"


# ---------- factory gate --hook (Stop) ----------

def test_hook_is_silent_without_factory_state(project, cli):
    code, data, raw = cli(project, "gate", "--hook", stdin=stop_event())
    assert (code, raw) == (0, "")


def test_hook_is_silent_on_bad_input(project, cli):
    code, _, raw = cli(project, "gate", "--hook", stdin="not json")
    assert (code, raw) == (0, "")


def test_hook_blocks_a_claimed_run_that_fails(project, cli):
    frozen_project(project, cli)
    run_in_build(project, cli)
    code, data, _ = cli(project, "gate", "--hook", stdin=stop_event())
    assert code == 0 and data["decision"] == "block"
    assert "accept-add.py" in data["reason"]
    _, record, _ = cli(project, "run", "show", "T1")
    assert record["history"][-1]["event"] == "gate"
    assert record["history"][-1]["detail"]["blocked"] is True


def test_hook_ignores_other_sessions(project, cli):
    frozen_project(project, cli)
    run_in_build(project, cli)
    code, _, raw = cli(project, "gate", "--hook", stdin=stop_event("someone-else"))
    assert (code, raw) == (0, "")


def test_hook_is_silent_once_the_checks_pass(project, cli):
    frozen_project(project, cli)
    run_in_build(project, cli)
    (project / "calc.py").write_text(GOOD, encoding="utf-8")
    code, _, raw = cli(project, "gate", "--hook", stdin=stop_event())
    assert (code, raw) == (0, "")


def test_hook_does_not_block_before_build(project, cli):
    frozen_project(project, cli)
    cli(project, "run", "create", "T1", "--branch", "b", "--base-sha", "0" * 40)
    cli(project, "run", "claim", "T1", "--session", "S1")
    cli(project, "run", "advance", "T1", "plan", "--session", "S1")
    code, _, raw = cli(project, "gate", "--hook", stdin=stop_event())
    assert (code, raw) == (0, "")


def test_hook_lets_the_session_end_after_max_blocks(project, cli):
    frozen_project(project, cli)
    run_in_build(project, cli)
    overrides(project, "[gate]\nmax_blocks = 2\n")
    for _ in range(2):
        _, data, _ = cli(project, "gate", "--hook", stdin=stop_event(active=True))
        assert data["decision"] == "block"
    _, data, _ = cli(project, "gate", "--hook", stdin=stop_event(active=True))
    assert "decision" not in data and "not done" in data["systemMessage"]
    _, record, _ = cli(project, "run", "show", "T1")
    assert record["history"][-1]["detail"]["released"] is True
    assert record["phase"] == "build"


def test_hook_is_silent_on_old_python(project, cli):
    code, _, raw = cli(project, "gate", "--hook", stdin=stop_event(), env={"FACTORY_FAKE_PYTHON": "3.10"})
    assert (code, raw) == (0, "")


def test_hooks_json_wires_the_stop_gate():
    hooks = json.loads((PLUGIN / "hooks" / "hooks.json").read_text(encoding="utf-8"))["hooks"]
    commands = [hook["command"] for entry in hooks["Stop"] for hook in entry["hooks"]]
    assert commands == ['"${CLAUDE_PLUGIN_ROOT}/bin/factory" gate --hook']
