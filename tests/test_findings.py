"""Review findings block only when a fresh reviewer's command reproduces (pending director sign-off)."""

from __future__ import annotations

from pathlib import Path

import pytest

from conftest import git
from factory_cli import findings
from factory_cli.common import FactoryError
from test_land import TIMEOUT, integration, record, start

CHECK = "python3 -m pytest -q review/value.py"
VALUE_TEST = ("from pathlib import Path\n\n\ndef test_value_is_not_bad():\n"
              "    path = Path('value.txt')\n    assert not path.exists() or path.read_text() != 'bad\\n'\n")


def verified(cli, project: Path, files: dict[str, str]) -> Path:
    """A lane whose change verified to a pass (phase integrate). review/value.py holds a rule that no runner collects, so the
    suite does not see it broken."""
    integration(cli, project)
    for folder in ("review", "tests"):
        (project / folder).mkdir()
    (project / "review" / "value.py").write_text(VALUE_TEST, encoding="utf-8")
    (project / "tests" / "test_red.py").write_text("def test_red():\n    assert False\n", encoding="utf-8")
    git(project, "add", "-A")
    git(project, "commit", "-q", "-m", "value test")
    lane = start(cli, project, "t1", "test -s value.txt")
    for name, text in files.items():
        (lane / name).write_text(text, encoding="utf-8")
    code, data, _ = cli(lane, "verify", "t1", "--session", "t1", *TIMEOUT)
    assert code == 0 and data["verdict"] == "pass", data
    return lane


def add(cli, lane: Path, command: str, session: str = "reviewer") -> tuple[int, dict]:
    code, data, _ = cli(lane, "finding", "add", "t1", "--session", session, "--command", command,
                        "--claim", "value.txt must not be bad", *TIMEOUT)
    return code, data


def test_the_author_cannot_file_a_finding(cli, project: Path):
    lane = verified(cli, project, {"value.txt": "bad\n"})
    code, data = add(cli, lane, CHECK, session="t1")
    assert code == 1 and data["error"]["code"] == "not_fresh", data


def test_a_reproduced_finding_reopens_the_run_and_verify_reruns_it(cli, project: Path):
    lane = verified(cli, project, {"value.txt": "bad\n"})
    attempts = record(project, "t1")["attempts"]
    code, data = add(cli, lane, CHECK)
    assert code == 0 and (data["finding"]["status"], data["phase"]) == ("blocking", "build"), data
    assert record(project, "t1")["attempts"] == attempts
    code, data, _ = cli(lane, "verify", "t1", "--session", "t1", *TIMEOUT)
    assert code == 0 and data["verdict"] == "fail", data
    assert {e["check"]: e["result"] for e in data["evidence"]}["finding 1"] == "fail"
    (lane / "value.txt").write_text("good\n", encoding="utf-8")
    code, data, _ = cli(lane, "verify", "t1", "--session", "t1", *TIMEOUT)
    assert code == 0 and data["verdict"] == "pass", data
    assert {e["check"]: e["result"] for e in data["evidence"]}["finding 1"] == "pass"


def test_a_finding_that_does_not_reproduce_is_logged_not_blocking(cli, project: Path):
    lane = verified(cli, project, {"value.txt": "good\n"})
    code, data = add(cli, lane, CHECK)
    assert code == 0 and (data["finding"]["status"], data["phase"]) == ("unreproduced", "integrate"), data
    listed = cli(lane, "finding", "list", "t1")[1]["findings"]
    assert [f["status"] for f in listed] == ["unreproduced"]


def test_a_failure_the_base_shares_is_pre_existing(cli, project: Path):
    lane = verified(cli, project, {"value.txt": "good\n"})
    code, data = add(cli, lane, "python3 -m pytest -q tests/test_red.py")
    assert code == 0 and (data["finding"]["status"], data["phase"]) == ("pre-existing", "integrate"), data


def test_land_refuses_a_blocking_finding_newer_than_the_last_pass():
    history = [{"event": "verdict", "detail": {"verdict": "pass"}},
               {"event": "finding", "detail": {"n": 1, "status": "blocking"}}]
    with pytest.raises(FactoryError) as caught:
        findings.refuse_open({"ticket": "t1", "history": history})
    assert caught.value.code == "open_finding"
    findings.refuse_open({"ticket": "t1", "history": list(reversed(history))})


def test_a_finding_before_the_pass_is_refused(cli, project: Path):
    lane = verified(cli, project, {"value.txt": "bad\n"})
    assert add(cli, lane, CHECK)[1]["phase"] == "build"
    code, data = add(cli, lane, CHECK, session="other-reviewer")
    assert code == 1 and data["error"]["code"] == "wrong_phase", data
