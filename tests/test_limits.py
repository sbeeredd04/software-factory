"""The list of limits a change adds (agents/limits.md, pending director sign-off): when verify asks for it, and how
the limits that stay reach the director."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from conftest import PLUGIN, git
from factory_cli import assume, principle_checks
from factory_cli.common import Context
from factory_cli.verify_brief import verdict_brief
from factory_cli.verify_judge import _limits
from test_assumed import ONE, assumed, body
from test_land import finish, integration, start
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


def record_limits(cli, project: Path, *texts: str, ticket: str = TICKET, session: str = SESSION) -> dict:
    listed = "".join(f"- {text}\n" for text in texts) or "none\n"
    code, data, _ = cli(project, "assume", ticket, "--session", session, "--limits", stdin=listed)
    assert code == 0, data
    return data


def test_verify_asks_for_the_list_when_the_change_adds_code(cli, project: Path):
    data = verified(cli, project, {"app.py": CODE})
    assert (data["limits"], "factory:limits" in data["brief"]) == ("advisory", True)


@pytest.mark.parametrize("name", ["web/Share.vue", "app/share.dart", "prompts/coach.md", "agent/coach.prompt",
                                  "agents/helper.md", "skills/share/SKILL.md"])
def test_code_and_prompts_can_hold_a_limit_whatever_they_are_written_in(cli, project: Path, name: str):
    assert verified(cli, project, {name: CODE})["limits"] == "advisory"


@pytest.mark.parametrize("files", [{"app.py": "x = 1\ny = 2\n"}, {"tests/test_app.py": CODE}, {"notes.md": CODE},
                                   {"web/share.spec.tsx": CODE}, {"conftest.py": CODE}, {"tests/fake.py": CODE},
                                   {"agents/support/package-lock.json": CODE}, {"skills/share/README.md": CODE}],
                         ids=["a few lines", "tests", "docs", "a spec file", "test setup", "a test helper", "data", "a readme"])
def test_verify_does_not_ask_for_a_change_too_small_to_hold_a_limit(cli, project: Path, files: dict):
    data = verified(cli, project, files)
    assert (data["limits"], "factory:limits" in data["brief"]) == ("skipped", False)


def test_a_failed_verify_does_not_ask_for_the_list(cli, project: Path):
    built(cli, project)
    (project / "value.txt").write_text("wrong\n", encoding="utf-8")
    (project / "app.py").write_text(CODE, encoding="utf-8")
    data = verify(cli, project)[1]
    assert (data["verdict"], data["limits"]) == ("fail", "skipped")


def test_a_moved_file_adds_no_limit(cli, project: Path):
    (project / "old.py").write_text(CODE, encoding="utf-8")
    git(project, "add", "old.py")
    git(project, "commit", "-q", "-m", "old")
    built(cli, project)
    git(project, "mv", "old.py", "new.py")
    git(project, "commit", "-q", "-m", "refactor: move it")
    assert verify(cli, project)[1]["limits"] == "skipped"


def test_what_another_ticket_landed_does_not_count_and_the_reader_starts_after_it(cli, project: Path):
    """The lane merged the integration branch in: its own lines start at that commit, not where the run began."""
    integration(cli, project)
    lane = start(cli, project, "t1", "grep -qx new value.txt")
    (project / "theirs.py").write_text(CODE, encoding="utf-8")
    git(project, "add", "theirs.py")
    git(project, "commit", "-q", "-m", "feat: another ticket")
    git(lane, "merge", "-q", "--no-edit", "dev")
    data = finish(cli, lane, "t1", {"value.txt": "new\n"})
    assert (data["limits"], data["limits_base"]) == ("skipped", "")
    (lane / "mine.py").write_text(CODE, encoding="utf-8")
    git(lane, "add", "mine.py")
    git(lane, "commit", "-q", "-m", "feat: more")
    data = cli(lane, "verify", "t1", "--session", "t1")[1]
    tip = git(project, "rev-parse", "dev")
    assert (data["limits"], data["limits_base"], tip[:12] in data["brief"]) == ("advisory", tip, True)


def test_a_project_with_only_main_counts_its_own_lines_too(cli, project: Path):
    """No dev branch: what main brought in since the run began is still another ticket's."""
    built(cli, project)
    own = git(project, "branch", "--show-current")
    git(project, "switch", "-q", "main")
    (project / "theirs.py").write_text(CODE, encoding="utf-8")
    git(project, "add", "theirs.py")
    git(project, "commit", "-q", "-m", "feat: another ticket")
    git(project, "switch", "-q", own)
    git(project, "merge", "-q", "--no-edit", "main")
    assert verify(cli, project)[1]["limits"] == "skipped"


def test_a_change_git_cannot_show_asks_for_the_list_and_never_stops_verify(project: Path):
    assert _limits(Context(project=project, plugin_root=PLUGIN), {"base_sha": "0" * 40}) == ("advisory", "0" * 40)


def test_no_error_while_the_limits_are_counted_costs_the_verdict(project: Path, monkeypatch: pytest.MonkeyPatch):
    """The verdict is on the run by then: a crash would lose the answer, and verify may not run again."""
    monkeypatch.setattr(principle_checks, "added_lines", lambda *_, **__: next(iter(())))
    assert _limits(Context(project=project, plugin_root=PLUGIN), {"base_sha": "0" * 40})[0] == "advisory"


def test_verify_answers_when_a_new_file_has_a_space_in_its_name(cli, project: Path):
    data = verified(cli, project, {"release notes.md": "n\n"})
    assert (data["verdict"], data["phase"], data["limits"]) == ("pass", "integrate", "skipped")


def test_verify_answers_when_the_project_names_a_converter_that_fails(cli, project: Path):
    git(project, "config", "diff.broken.textconv", "false")
    data = verified(cli, project, {".gitattributes": "*.py diff=broken\n", "app.py": CODE})
    assert (data["verdict"], data["limits"]) == ("pass", "advisory")


def test_the_brief_puts_the_reviewer_before_the_list_and_both_before_seal():
    """factory review runs what was proven on the base for a moment, so nobody may read the change beside it."""
    brief = verdict_brief("t1", "s", "pass", INTEGRATE, [], "advisory", "advisory", "f" * 40)
    order = [brief.index(name) for name in ("factory:reviewer", "then one fresh factory:limits", "factory seal t1 --session s.")]
    assert order == sorted(order)
    for skill in ("start", "loop"):
        text = " ".join((PLUGIN / "skills" / skill / "SKILL.md").read_text(encoding="utf-8").split())
        assert "factory:limits` beside" not in text and "After the review" in text


def test_the_brief_names_where_the_change_starts_and_the_command_that_records_the_list():
    brief = verdict_brief("t1", "s", "pass", INTEGRATE, [], "skipped", "advisory", "f" * 40)
    assert f"base {'f' * 12}" in brief and "factory assume t1 --session s --limits <<'LIMITS'" in brief


def test_a_new_list_replaces_the_one_before_it(cli, project: Path):
    built(cli, project)
    assert verify(cli, project)[0] == 0
    record_limits(cli, project, CAP, "only the owner shares (share.py)")
    assert record_limits(cli, project, CAP)["limits"] == [CAP]
    assert record_limits(cli, project)["limits"] == []
    report = seal(cli, project)[1]["report"]
    assert "Limits added" not in report["summary"] and report["limits"] == []


def test_a_list_from_before_the_last_verify_is_not_reported_and_is_asked_for_again(cli, project: Path):
    """The limit may be gone: the change was edited and verified again after the list was made."""
    assert verified(cli, project, {"app.py": CODE})["limits"] == "advisory"
    record_limits(cli, project, CAP)
    git(project, "rm", "-q", "app.py")
    git(project, "commit", "-q", "-m", "fix: take the cap out")
    data = verify(cli, project)[1]
    assert (data["verdict"], data["limits"], "factory:limits" in data["brief"]) == ("pass", "advisory", True)
    report = seal(cli, project)[1]["report"]
    assert CAP not in report["summary"] and report["limits"] == []


def test_seal_says_when_a_list_was_asked_for_and_nobody_made_it(cli, project: Path):
    """Nothing found and nobody looked must not read the same."""
    verified(cli, project, {"app.py": CODE})
    report = seal(cli, project)[1]["report"]
    assert "Limits added: not listed." in report["summary"] and report["limits_missing"] is True


def test_a_struck_limit_cannot_hide_a_missing_fresh_list(cli, project: Path):
    verified(cli, project, {"app.py": CODE})
    record_limits(cli, project, CAP)
    rule = "No cap on sharing"
    assert cli(project, "strike", TICKET, "1", "--session", SESSION, stdin=rule)[0] == 0
    assert verify(cli, project)[1]["limits"] == "advisory"
    code, data = seal(cli, project)
    assert code == 0 and data["phase"] == "done", data
    report = data["report"]
    assert report["limits_missing"] and "Limits added: not listed." in report["summary"]
    assert f"1. {CAP} (struck in favor of “{rule}” at the time)" in report["summary"]


@pytest.mark.parametrize("listed", [(), (CAP,)], ids=["none found", "one kept"])
def test_a_list_that_was_made_is_not_called_missing(cli, project: Path, listed: tuple):
    verified(cli, project, {"app.py": CODE})
    record_limits(cli, project, *listed)
    report = seal(cli, project)[1]["report"]
    assert "not listed" not in report["summary"] and report["limits_missing"] is False


def test_a_pull_request_says_that_the_list_is_missing():
    asked = {"history": [{"event": "verdict", "detail": {"verdict": "pass"}}, {"event": "limits_due", "detail": {}}]}
    assert assume.paragraphs(asked) == ["Limits this change adds: not listed. Verify asked for the list and none was recorded.", ""]


def test_another_verify_after_an_empty_list_asks_for_none(cli, project: Path):
    built(cli, project)
    assert verify(cli, project)[1]["limits"] == "skipped"
    record_limits(cli, project)
    (project / "notes.md").write_text("n\n", encoding="utf-8")
    git(project, "add", "notes.md")
    git(project, "commit", "-q", "-m", "docs: note")
    assert verify(cli, project)[1]["limits"] == "skipped"


def test_a_list_is_taken_as_it_is_written(cli, project: Path):
    """The reader's words come from the change, so nothing in them may run or be lost."""
    built(cli, project)
    odd = 'refuses "$(touch pwned)" and `id`, it\'s a cap (a b.py)'
    assert record_limits(cli, project, odd, odd, CAP)["limits"] == [odd, CAP]


def test_a_forgotten_list_is_not_an_empty_one(cli, project: Path):
    built(cli, project)
    record_limits(cli, project, CAP)
    code, data, _ = cli(project, "assume", TICKET, "--session", SESSION, "--limits", stdin="\n")
    assert (code, data["error"]["code"]) == (1, "empty_list")
    [run] = assumed(cli, project)[1]["runs"]
    assert [entry["text"] for entry in run["limits"]] == [CAP]


def test_the_guard_lets_the_list_through_whatever_its_lines_say(cli, project: Path):
    built(cli, project)
    for line in ("- git push --force is refused (guard.py)", "- rm -rf / is refused, the user can't override it (guard.py)"):
        for command in (f"factory assume {TICKET} --session {SESSION} --limits <<'LIMITS'\n{line}\nLIMITS",
                        f"factory assume {TICKET} --session {SESSION} <<'TEXT'\n{line}\nTEXT"):
            event = {"hook_event_name": "PreToolUse", "tool_name": "Bash", "tool_input": {"command": command}, "cwd": str(project)}
            assert cli(project, "guard", stdin=json.dumps(event))[2].strip() == "", line


def test_a_limit_that_stays_is_in_the_summary_beside_the_assumptions(cli, project: Path):
    built(cli, project)
    assert cli(project, "assume", TICKET, "--session", SESSION, "--text", ONE)[0] == 0
    assert verify(cli, project)[0] == 0
    record_limits(cli, project, CAP)
    report = seal(cli, project)[1]["report"]
    assert f"Assumed: 1. {ONE}. Limits added: 2. {CAP}." in report["summary"]
    assert (report["assumptions"], report["limits"]) == ([ONE], [CAP])


def test_a_pull_request_lists_limits_under_their_own_heading(cli, project: Path, tmp_path: Path):
    lane, env = remote_lane(cli, project, tmp_path, GREEN)
    record_limits(cli, lane, CAP, ticket="t1", session="t1")
    data = remote_land(cli, lane, env)[1]
    assert body(tmp_path).splitlines() == [
        "Limits this change adds:", "", f"1. {CAP}", "",
        "The director changes one by striking its number, in a review or in a session.", "",
        "Checked: a test fails without the change and passes with it.", "", *data["trailers"]]


def test_assumed_lists_limits_apart(cli, project: Path):
    built(cli, project)
    record_limits(cli, project, CAP)
    [run] = assumed(cli, project)[1]["runs"]
    assert (run["assumptions"], [entry["text"] for entry in run["limits"]]) == ([], [CAP])


def test_the_agent_shows_the_fields_it_must_return():
    text = (PLUGIN / "agents" / "limits.md").read_text(encoding="utf-8")
    [entry] = json.loads(next(line for line in text.splitlines() if line.startswith('{"limits"')))["limits"]
    assert set(entry) == {"file", "line", "rule", "ruling", "verdict", "instead", "strike"}
