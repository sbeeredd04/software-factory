"""The text a sealed run gives the director (say.py): what was checked, what was not, one numbered list, where the work is."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from conftest import PLUGIN, git, run_cli
from factory_cli import say
from factory_cli.common import Context
from test_first_run import APP, TEST, begin, repository, set_up
from test_land import finish, integration, start
from test_overturned import write
from test_quick_suite import seconds

CHECKED = "Checked: a test fails without the change and passes with it; the whole test suite passes."
EDIT = ". To change an item, give its number and the replacement."
BYE = {"app.py": APP + "\n\ndef part(name):\n    return 'bye ' + name\n",
       "test_bye.py": "from app import part\n\n\ndef test_part():\n    assert part('a') == 'bye a'\n"}
HELLO = {"app.py": APP.replace("hi ", "hello "), "test_app.py": TEST % "hello"}


@pytest.fixture
def desk(cli, tmp_path: Path) -> Path:
    """A project set up as factory:setup does it, with a run open on it."""
    project = repository(tmp_path / "p", "main")
    set_up(cli, project)
    assert begin(cli, project)[0] == 0
    return project


def sealed(cli, project: Path, files: dict[str, str], *choices: str) -> dict:
    """The report of a run that made this change and these choices."""
    write(project, files)
    code, data = cli(project, "verify", "t1", "--session", "s")[:2]
    assert (code, data["verdict"]) == (0, "pass"), data["brief"]
    if choices:
        code, data, _ = run_cli(project, "assume", "t1", "--session", "s", stdin="".join(f"- {choice}\n" for choice in choices))
        assert code == 0, data
    code, data = cli(project, "seal", "t1", "--session", "s")[:2]
    assert code == 0, data
    return data["report"]


def test_the_text_is_ready_to_be_said(cli, desk: Path):
    said = sealed(cli, desk, BYE, "Assumed (product call): the greeting has no comma, because the old one had none", "guests are greeted too")["say"]
    assert said.split("\n") == [
        CHECKED, "Assumptions (1–2)" + EDIT, "1. the greeting has no comma, because the old one had none", "2. guests are greeted too",
        "The work is on branch factory/t1, not merged into main."]


def test_a_run_that_decided_nothing_alone_has_no_list(cli, desk: Path):
    assert sealed(cli, desk, BYE)["say"].split("\n") == [CHECKED, "The work is on branch factory/t1, not merged into main."]


def test_an_earlier_test_that_no_longer_holds_is_called_one(cli, desk: Path):
    assert sealed(cli, desk, HELLO)["say"].split("\n")[1:3] == [
        "Earlier tests overturned (1)" + EDIT, "1. the earlier test test_greet no longer holds (test_app.py)"]


def test_an_earlier_test_of_a_runner_that_names_none_reads_as_one_sentence(cli, tmp_path: Path):
    """The line said 'the earlier test an earlier test no longer holds': each line is a whole sentence where it is made."""
    project = repository(tmp_path / "p", "main")
    write(project, {"app.txt": "old\n", "web/a.test.js": "grep -qx old app.txt\n"})
    for command in (["setup"], ["config", "set-checks", "--test", "sh web/a.test.js"], ["setup", "--commit"]):
        assert cli(project, *command)[0] == 0
    assert begin(cli, project)[0] == 0
    said = sealed(cli, project, {"app.txt": "new\n", "web/a.test.js": "grep -qx new app.txt\n"})["say"]
    assert said.split("\n")[1:3] == ["Earlier tests overturned (1)" + EDIT, "1. an earlier test no longer holds (web/a.test.js)"]


def test_what_did_not_run_is_named(cli, tmp_path: Path):
    project = repository(tmp_path / "p", "main")
    write(project, {"test_slow.py": "import time\n\n\ndef test_slow():\n    time.sleep(30)\n"})
    set_up(cli, project)
    seconds(project, 2)
    git(project, "commit", "-qam", "chore: a short limit")
    assert begin(cli, project)[0] == 0
    assert sealed(cli, project, BYE)["say"].split("\n")[:2] == [
        "Checked: a test fails without the change and passes with it; the tests related to it pass.",
        "Not checked: the whole test suite, which does not end within 2 s."]


def test_a_change_without_a_test_says_so(cli, desk: Path):
    assert "No test covers it: only documentation changed (README.md)." in sealed(cli, desk, {"README.md": "Says hi.\n"})["say"]


def test_a_pull_request_opens_with_the_same_and_ends_with_the_trailers(cli, desk: Path, tmp_path: Path):
    git(tmp_path, "init", "-q", "--bare", str(tmp_path / "origin.git"))
    git(desk, "remote", "add", "origin", str(tmp_path / "origin.git"))
    body = sealed(cli, desk, BYE, "ask @someone about #12")["body"].split("\n")
    assert body[:3] == ["Assumed, instead of asking:", "", "1. ask @&#8203;someone about #&#8203;12"]
    assert CHECKED in body and body[-2].startswith("Factory-Verify: pass ") and body[-1] == "Factory-Feature: none"


def test_a_struck_line_keeps_its_number_and_reports_the_decision_at_the_time(cli, desk: Path, tmp_path: Path):
    git(tmp_path, "init", "-q", "--bare", str(tmp_path / "origin.git"))
    git(desk, "remote", "add", "origin", str(tmp_path / "origin.git"))
    sealed(cli, desk, BYE, "guests are greeted too", "the greeting has no comma")
    strike = cli(desk, "strike", "t1", "1", "--session", "s", stdin="Guests get no greeting\n")[1]
    assert cli(desk, "verify", "t1", "--session", "s")[1]["verdict"] == "pass"
    later = "Greet returning guests privately"
    assert cli(desk, "intent", "append", "--type", "decision", "--text", later, "--supersedes", strike["entry"])[0] == 0
    assert cli(desk, "seal", "t1", "--session", "s")[1]["error"]["code"] == "struck_line"
    assert cli(desk, "verify", "t1", "--session", "s")[1]["verdict"] == "pass"
    report = cli(desk, "seal", "t1", "--session", "s")[1]["report"]
    original = "1. guests are greeted too (struck in favor of “Guests get no greeting” at the time)"
    assert report["body"].splitlines()[2:4] == [original, "2. the greeting has no comma"]
    for field in ("summary", "say", "body"):
        assert original in report[field] and later not in report[field]


def passed(desk: Path, *items: dict) -> dict:
    """A run whose last verdict saw these items."""
    return {"ticket": "t1", "history": [{"event": "verdict", "detail": {"verdict": "pass", "evidence": list(items)}}]}


def test_the_whole_suite_passes_only_when_every_test_command_ran_whole_and_passed(cli, desk: Path):
    """One green command of two is named; the other, which did not end, is named as not checked."""
    quick, slow = "python3 -m pytest -q unit", "python3 -m pytest -q e2e"
    assert cli(desk, "config", "set-checks", "--test", quick, "--test", slow)[0] == 0
    ctx = Context(project=desk, plugin_root=PLUGIN)
    late = {"check": "suite", "command": slow, "result": "skipped", "detail": "does not end within 3 s, so only the tests related to the change ran"}
    green = {"check": "suite", "command": quick, "result": "pass", "detail": ""}
    assert say.checked(ctx, passed(desk, green, late)) == ([f"{quick} passes"], [f"{slow}, which does not end within 3 s"])
    assert say.checked(ctx, passed(desk, green, {**green, "check": "test", "command": slow}))[0] == ["the whole test suite passes"]


def test_a_verdict_recorded_by_hand_without_results_still_seals(cli, desk: Path, tmp_path: Path):
    """factory run verdict takes items that lack a key. They say nothing, and seal must not end in a KeyError over them."""
    write(desk, BYE)
    assert cli(desk, "run", "advance", "t1", "verify", "--session", "s")[0] == 0
    evidence = tmp_path / "evidence.json"
    evidence.write_text('["a note"]', encoding="utf-8")
    verdict = ("run", "verdict", "t1", "--verdict", "pass", "--session", "s", "--evidence-file", str(evidence))
    assert cli(desk, *verdict)[1]["error"]["code"] == "invalid_evidence"
    evidence.write_text('[{"check": "test"}, {"detail": "looked at it"}]', encoding="utf-8")
    assert cli(desk, *verdict)[1]["phase"] == "integrate"
    code, data, _ = cli(desk, "seal", "t1", "--session", "s")
    assert code == 0 and data["report"]["say"] == "The work is on branch factory/t1, not merged into main.", data


def test_the_run_keeps_the_report_without_the_texts_made_from_it(cli, desk: Path):
    sealed(cli, desk, BYE)
    history = json.loads((desk / ".factory/runs/t1.json").read_text(encoding="utf-8"))["history"]
    kept = next(entry["detail"] for entry in history if entry["event"] == "report")
    assert "summary" in kept and not {"say", "body"} & set(kept)


def test_a_lane_that_landed_says_where(cli, project: Path):
    integration(cli, project)
    lane = start(cli, project, "t1", "grep -qx new value.txt")
    finish(cli, lane, "t1", {"value.txt": "new\n"})
    assert cli(lane, "seal", "t1", "--session", "t1")[1]["report"]["say"].split("\n")[-1] == "Merged into dev."


@pytest.mark.parametrize("choice", [False, True])
def test_recorded_limits_do_not_imply_the_worker_decided_them(cli, desk: Path, choice):
    write(desk, BYE)
    assert cli(desk, "verify", "t1", "--session", "s")[1]["verdict"] == "pass"
    args = ("assume", "t1", "--session", "s")
    if choice:
        assert cli(desk, *args, stdin="use an informal tone")[0] == 0
    limits = ["The owner requires a short greeting", "Only returning guests get a farewell"]
    assert cli(desk, *args, "--limits", stdin="\n".join(limits))[0] == 0
    report = cli(desk, "seal", "t1", "--session", "s")[1]["report"]["say"].splitlines()
    heading = "Assumptions (1) · Limits (2–3)" if choice else "Limits (1–2)"
    assert report[1] == heading + ". To change an item, give its number and the replacement."
    start = 2 + int(choice)
    assert report[start:start+2] == [f"{n}. {line}" for n, line in enumerate(limits, 1+int(choice))]


def test_the_session_keeps_numbers_when_grouping_choices_across_a_limit(monkeypatch):
    from factory_cli import say

    monkeypatch.setattr(say, "_checks", lambda *_: [])
    record = {"numbered_from": 0, "history": [
        {"event": "assumption", "detail": {"text": "Red"}},
        {"event": "limits", "detail": {"limits": ["Single order"]}},
        {"event": "assumption", "detail": {"text": "Large"}},
    ]}
    assert say.text(None, record, "").splitlines()[1:] == [
        "- **1.** Red", "- **3.** Large", "- **2.** Single order",
    ]


def test_handoff_names_empty_feature_checks_without_publishing_the_command(project):
    ctx = Context(project=project, plugin_root=PLUGIN)
    check = {"check": "feature print", "command": "private runner", "result": "skipped", "detail": "3 skipped"}
    record = passed(project, check, {**check, "check": "feature archive", "detail": "no test ran"},
                    {**check, "check": "feature draft", "command": "", "detail": "no tests in the map"},
                    {**check, "check": "feature live", "result": "pass"})
    for report in (say.text(ctx, record, ""), say.body(ctx, record, [])):
        assert "Not checked: feature tests skipped or absent for archive, print." in report
        assert "private runner" not in report and "draft" not in report and "live" not in report


def test_handoff_distinguishes_a_passing_command_from_a_skipped_sibling(project):
    from factory_cli import regress

    ctx = Context(project=project, plugin_root=PLUGIN)
    check = {"check": "regress sailing/examples/accept-last.sh", "command": "private runner", "result": "skipped", "detail": "1 skipped"}
    record = passed(project, check, {**check, "check": "regress sailing/examples/accept-first.sh", "result": "pass"},
                    {**check, "check": "regress rules/examples/accept-old.sh", "command": "", "detail": "retired: I4 holds instead"},
                    {**check, "check": "regress prose/examples/accept-tip.md", "command": "", "detail": "no runnable command"},
                    {**check, "check": "regress later", "command": "", "detail": "landed after this checkout was cut; land runs it"},
                    {**check, "check": "regress pending/examples/accept-plan.sh", "detail": regress.UNBUILT})
    assert say.checked(ctx, record) == (["1 earlier example command passed"],
                                        ["earlier examples skipped or empty for sailing/examples/accept-last.sh"])
    for report in (say.text(ctx, record, ""), say.body(ctx, record, [])):
        assert "Not checked: earlier examples skipped or empty for sailing/examples/accept-last.sh." in report
        assert "still hold" not in report and "private runner" not in report


def test_handoff_counts_earlier_commands_without_guessing_which_tests_ran(project):
    ctx = Context(project=project, plugin_root=PLUGIN)
    check = {"check": "regress ferry/examples/accept-am.sh", "command": "private runner", "result": "pass", "detail": "OK (skipped=1)"}
    record = passed(project, check, {**check, "check": "regress ferry/examples/accept-pm.sh", "detail": "OK"})
    assert say.checked(ctx, record) == (["2 earlier example commands passed"], [])


def test_handoff_bounds_empty_earlier_examples_and_keeps_runner_output_private(project):
    ctx = Context(project=project, plugin_root=PLUGIN)
    check = {"command": "private runner", "result": "skipped", "detail": "no test ran"}
    record = passed(project, *({**check, "check": f"regress r/examples/accept-{n}.py"} for n in "dcba"),
                    {**check, "check": "regress r/examples/accept-e.py", "result": "error", "detail": "private output"})
    assert say.checked(ctx, record) == ([], ["earlier examples skipped or empty for r/examples/accept-a.py, "
                                            "r/examples/accept-b.py, r/examples/accept-c.py and 1 more"])


def test_handoff_keeps_unusual_earlier_example_paths_in_the_evidence(project):
    ctx = Context(project=project, plugin_root=PLUGIN)
    check = {"check": "regress a/examples/accept-@reader.sh", "command": "private runner", "result": "skipped", "detail": "1 skipped"}
    assert say.checked(ctx, passed(project, check)) == ([], ["earlier examples skipped or empty for (see evidence)"])


def test_an_uncertain_preservation_report_keeps_the_original_number_and_private_evidence(project):
    from factory_cli import assume

    ctx = Context(project=project, plugin_root=PLUGIN)
    claim = {"check": "same-behaviour", "command": "", "result": "skipped", "detail": "private first comparison"}
    record = {**passed(project, claim), "numbered_from": 0}
    current = {**claim, "unconfirmed_examples": 2}
    record["history"].extend(passed(project, current)["history"])
    line, = assume.lines(record)
    assert line["n"] == 1 and line["text"] == claim["detail"]
    for report in (say.text(ctx, record, ""), say.body(ctx, record, [])):
        assert "2 frozen examples" in report and "private" not in report
    record["history"].extend(passed(project, {**current, "detail": "private second comparison"})["history"])
    assert assume.lines(record)[0]["n"] == 2


def test_skips_qualify_the_numbered_preservation_claim_through_a_correction(project):
    from factory_cli import assume

    ctx = Context(project=project, plugin_root=PLUGIN)
    example = {"check": ".factory/tickets/t1/examples/accept-private.py", "command": "private runner",
               "result": "skipped", "passed_both": True, "skipped": 2, "base_skipped": 1, "detail": "private output"}
    claim = {"check": "same-behaviour", "command": "", "result": "skipped", "detail": "private comparison"}
    record = {**passed(project, claim), "numbered_from": 0}
    current = {**claim, "example_skips": 2, "base_example_skips": 1}
    record["history"].extend(passed(project, example, current)["history"])
    expected = "1. preservation uncertain. Frozen examples skipped 2 tests on the change and 1 test on the base"
    for report in (assume.sentence(record), say.text(ctx, record, ""), say.body(ctx, record, [])):
        assert expected in report and "private" not in report
    record["history"].append({"event": "struck", "detail": {"text": claim["detail"], "instead": "Check both cases"}})
    record["history"].extend(passed(project, example, {**current, "unconfirmed_examples": 1})["history"])
    line, = assume.lines(record)
    assert line["n"] == 1 and line["text"] == claim["detail"]
    for report in (assume.sentence(record), say.text(ctx, record, ""), say.body(ctx, record, [])):
        assert "1 frozen example lacked a passing test summary" in report
        assert "skipped 2 tests on the change and 1 test on the base" in report
        assert "struck in favor of “Check both cases”" in report and "private" not in report
    record["history"].extend(passed(project, claim)["history"])
    assert "preservation uncertain" not in assume.sentence(record)


@pytest.mark.parametrize("bad", [True, 0, -1, 2.5, None, "private", []])
def test_example_skips_only_uses_positive_integer_counts(bad):
    from factory_cli import assume

    assert assume.example_skips({"example_skips": bad, "base_example_skips": bad}) == ""
    assert assume.example_skips({"example_skips": 1, "base_example_skips": bad}) == "frozen examples skipped 1 test on the change"
    assert assume.example_skips({"example_skips": bad, "base_example_skips": 3}) == "frozen examples skipped 3 tests on the base"


def test_a_preservation_check_with_skips_cannot_take_credit_for_a_separate_fix(project):
    ctx = Context(project=project, plugin_root=PLUGIN)
    frozen = {"check": ".factory/tickets/t1/examples/accept-a.py", "result": "skipped", "passed_both": True,
              "command": "private comparison", "skipped": 2, "base_skipped": 1}
    changed = {"check": "change-test", "command": "private change", "result": "pass", "skipped": 1}
    record = passed(project, frozen, changed)
    record["history"][0]["detail"]["kernel_checks"] = True
    for text in (say.text(ctx, record, ""), say.body(ctx, record, [])):
        assert "a frozen command fails" not in text and "a test fails" not in text
        assert "frozen examples skipped 2 tests on the change and 1 test on the base" in text
        assert "1 test of this change, which was skipped" in text
        assert "private" not in text
