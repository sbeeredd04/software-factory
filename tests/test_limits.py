"""The list of limits a change adds (agents/limits.md, pending director sign-off): when verify asks for it, and how
the limits that stay reach the director."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from conftest import PLUGIN, git
from factory_cli.verify_brief import verdict_brief
from test_assumed import ONE, assumed, body
from test_land_remote import GREEN, remote_land, remote_lane
from test_lean import SESSION, TICKET
from test_seal_completes import built, seal, verify

CODE = "".join(f"x{n} = {n}\n" for n in range(6))
CAP = "at most five people per share (share.py)"
INTEGRATE = {"phase": "integrate", "tier": "medium", "attempts": 0, "budget": {"max_attempts": 3}}


def verified(cli, project: Path, files: dict[str, str]) -> dict:
    """A built run whose change also holds these files, verified."""
    built(cli, project)
    for name, text in files.items():
        (project / name).parent.mkdir(parents=True, exist_ok=True)
        (project / name).write_text(text, encoding="utf-8")
    git(project, "add", "-A", *files)
    git(project, "commit", "-q", "-m", "feat: more")
    code, data = verify(cli, project)
    assert code == 0, data
    return data


def record_limit(cli, project: Path, text: str, ticket: str = TICKET, session: str = SESSION) -> dict:
    code, data, _ = cli(project, "assume", ticket, "--session", session, "--limit", "--text", text)
    assert code == 0, data
    return data


def test_verify_asks_for_the_list_when_the_change_adds_code(cli, project: Path):
    data = verified(cli, project, {"app.py": CODE})
    assert (data["limits"], "factory:limits" in data["brief"]) == ("advisory", True)


@pytest.mark.parametrize("files", [{"app.py": "x = 1\ny = 2\n"}, {"tests/test_app.py": CODE}, {"notes.md": CODE}],
                         ids=["a few lines", "tests", "docs"])
def test_verify_does_not_ask_for_a_change_too_small_to_hold_a_limit(cli, project: Path, files: dict):
    data = verified(cli, project, files)
    assert (data["limits"], "factory:limits" in data["brief"]) == ("skipped", False)


def test_a_failed_verify_does_not_ask_for_the_list(cli, project: Path):
    built(cli, project)
    (project / "value.txt").write_text("wrong\n", encoding="utf-8")
    (project / "app.py").write_text(CODE, encoding="utf-8")
    data = verify(cli, project)[1]
    assert (data["verdict"], data["limits"]) == ("fail", "skipped")


def test_the_brief_names_both_readers_before_seal():
    brief = verdict_brief("t1", "s", "pass", INTEGRATE, [], "advisory", "advisory")
    order = [brief.index(name) for name in ("factory:reviewer", "factory:limits", "factory seal t1 --session s.")]
    assert order == sorted(order)


def test_the_brief_names_the_command_that_records_a_limit():
    brief = verdict_brief("t1", "s", "pass", INTEGRATE, [], "skipped", "advisory")
    assert "factory assume t1 --session s --limit --text" in brief


def test_the_brief_asks_for_no_second_list_after_limits_were_only_taken_out():
    brief = verdict_brief("t1", "s", "pass", INTEGRATE, [], "skipped", "advisory")
    guide = (PLUGIN / "skills" / "loop" / "references" / "verify.md").read_text(encoding="utf-8")
    assert "unless you only took limits out since its last list" in brief
    assert "only took limits out needs no second list" in guide


def test_a_limit_that_stays_is_in_the_summary_beside_the_assumptions(cli, project: Path):
    built(cli, project)
    assert cli(project, "assume", TICKET, "--session", SESSION, "--text", ONE)[0] == 0
    record_limit(cli, project, CAP)
    assert verify(cli, project)[0] == 0
    report = seal(cli, project)[1]["report"]
    assert f"Assumed: {ONE}. Limits added: {CAP}." in report["summary"]
    assert (report["assumptions"], report["limits"]) == ([ONE], [CAP])


def test_a_pull_request_lists_limits_under_their_own_heading(cli, project: Path, tmp_path: Path):
    lane, env = remote_lane(cli, project, tmp_path, GREEN)
    record_limit(cli, lane, CAP, "t1", "t1")
    data = remote_land(cli, lane, env)[1]
    assert body(tmp_path).splitlines() == ["Limits this change adds:", "", f"- {CAP}", "", *data["trailers"]]


def test_assumed_lists_limits_apart(cli, project: Path):
    built(cli, project)
    record_limit(cli, project, CAP)
    [run] = assumed(cli, project)[1]["runs"]
    assert (run["assumptions"], [entry["text"] for entry in run["limits"]]) == ([], [CAP])


def test_the_agent_shows_the_fields_it_must_return():
    text = (PLUGIN / "agents" / "limits.md").read_text(encoding="utf-8")
    [entry] = json.loads(next(line for line in text.splitlines() if line.startswith('{"limits"')))["limits"]
    assert set(entry) == {"file", "line", "rule", "ruling", "verdict", "instead", "strike"}
