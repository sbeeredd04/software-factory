"""A developer can find local work without reading private text or changing the project."""

import hashlib
import json

from conftest import git
from test_assignment import BRIEF, SESSION, record, start
from test_first_run import set_up
from test_next import LATER, _imported


def inspect(cli, project, *args, env=None):
    code, data, out = cli(project, "status", "--work", *args, env=env)
    assert code == 0, out
    return data


def snapshot(project):
    return {p.relative_to(project): hashlib.sha256(p.read_bytes()).digest()
            for p in project.rglob("*") if p.is_file()}


def test_inventory_separates_claim_from_scheduling(cli, project):
    start(cli, project)
    assert cli(project, "assignment")[1]["run"] is None
    before = snapshot(project)
    data = inspect(cli, project, *SESSION)
    assert data["goal"] is None and data["selection"]["ticket"] == "trip"
    row, = data["runs"]
    assert row["ticket"] == "trip" and row["owner"] == "owner" and row["claim"] == "owned"
    assert row["branch"] == data["branch"] == "factory/trip" and row["checkout"] == "."
    assert row["last_verdict"] is None and row["phase"] == "build"
    assert "Internal planning notes" not in json.dumps(data)
    assert inspect(cli, project)["runs"][0]["claim"] == "live"
    other = inspect(cli, project, "--ticket", "trip", "--session", "another")
    assert other["runs"][0]["claim"] == "held_elsewhere"
    assert other["selection"]["ticket"] is None and "claimed" in other["selection"]["reason"]
    assert snapshot(project) == before


def test_expired_owner_and_unknown_job(cli, project):
    start(cli, project)
    assert cli(project, "run", "job", "trip", *SESSION, "--job", "audit", "--state", "started")[0] == 0
    data = inspect(cli, project, "--ticket", "trip", "--session", "new", env=LATER)
    row, = data["runs"]
    assert row["claim"] == "expired" and row["owner"] is None
    assert row["jobs"]["started_without_exit"] == ["audit"]
    assert "job" in data["action"] and data["selection"]["ticket"] == "trip"
    assert cli(project, "run", "claim", "trip", "--session", "new", env=LATER)[0] == 0
    assert inspect(cli, project, "--session", "new", env=LATER)["runs"][0]["owner"] == "new"


def test_focus_includes_prerequisite_without_choosing_unrelated_work(cli, project):
    set_up(cli, project)
    _imported(project, "alpha")
    _imported(project, "trip", "route, missing")
    _imported(project, "route")
    assert cli(project, "focus", *SESSION, "--ticket", "trip")[0] == 0
    data = inspect(cli, project, *SESSION)
    assert data["goal"] == data["focus"] == "trip"
    assert data["selection"]["ticket"] == "route" and data["missing"] == ["missing"]
    assert data["after"]["trip"] == ["route", "missing"]
    assert "begin" in data["action"] and "Freeze" in data["action"]
    assert cli(project, "status", "--work", *SESSION, "--ticket", "alpha")[1]["error"]["code"] == "focus_conflict"
    assert cli(project, "status", "--ticket", "alpha")[0] != 0
    assert inspect(cli, project, "--ticket", "unknown")["selection"]["ticket"] is None


def test_no_setup_or_portable_brief_grants_no_action(cli, project):
    folder = project / "sstack-handoffs"
    folder.mkdir()
    (folder / "trip.json").write_text(json.dumps(dict(schema=1, ticket="trip", revision="a"*40, brief=BRIEF)))
    before = snapshot(project)
    data = inspect(cli, project, "--ticket", "trip")
    assert data["handoffs"] == ["trip"] and data["runtime"] == "not_configured"
    assert data["runs"] == [] and data["selection"]["ticket"] is None
    assert BRIEF["objective"] not in json.dumps(data) and snapshot(project) == before


def test_shared_lease_does_not_identify_this_checkout(cli, project, tmp_path):
    start(cli, project)
    assert record(cli, project)[1]["recorded"]
    other = tmp_path / "lane"
    git(project, "worktree", "add", "-q", "-b", "side", str(other), "HEAD")
    view = inspect(cli, other, "--ticket", "trip", *SESSION)
    row, = view["runs"]
    assert row["checkout"] == "../" + project.name and row["branch"] != view["branch"]
    assert "checkout" in view["action"] and BRIEF["objective"] not in json.dumps(view)


def test_pass_is_historical_even_when_the_head_still_matches(cli, project):
    start(cli, project)
    (project / "value.py").write_text("amount = 3\n")
    (project / "test_value.py").write_text("import value\ndef test_value(): assert value.amount == 3\n")
    git(project, "add", "value.py", "test_value.py")
    git(project, "commit", "-qm", "feat: supply amount")
    reply = cli(project, "verify", "trip", *SESSION)[1]
    assert reply["verdict"] == "pass", reply
    (project / "unverified.py").write_text("secret = 'new private material'\n")
    before = snapshot(project)
    view = inspect(cli, project, "--ticket", "trip", *SESSION)
    verdict = view["runs"][0]["last_verdict"]
    assert verdict["result"] == "pass" and verdict["head"] == view["revision"]
    assert "recheck" in view["action"].lower() and "new private material" not in json.dumps(view)
    assert snapshot(project) == before


def test_stale_brief_and_pending_question_stay_private(cli, project):
    start(cli, project)
    assert record(cli, project)[1]["recorded"]
    view = inspect(cli, project, "--ticket", "trip", *SESSION)
    assert view["runs"][0]["local_brief"] == "checkout_unchecked"
    assert cli(project, "run", "advance", "trip", "parked", *SESSION, "--question", "Private tradeoff?")[0] == 0
    assert cli(project, "run", "release", "trip", *SESSION)[0] == 0
    view = inspect(cli, project, "--ticket", "trip", *SESSION)
    row, = view["runs"]
    assert row["question_pending"] and row["local_brief"] == "stale"
    assert view["selection"]["ticket"] is None and "Wait for a decision" in view["action"]
    assert "Private tradeoff?" not in json.dumps(view) and BRIEF["next"] not in json.dumps(view)


def test_manual_check_results_have_a_bounded_vocabulary(cli, project, tmp_path):
    start(cli, project)
    assert cli(project, "run", "advance", "trip", "verify", *SESSION)[0] == 0
    file = tmp_path / "evidence.json"
    file.write_text(json.dumps([{"result": "private source"}, {"result": {}}, {"result": "fail"},
                                {"result": "inconclusive"}]))
    assert cli(project, "run", "verdict", "trip", *SESSION, "--verdict", "fail", "--evidence-file", str(file))[0] == 0
    view = inspect(cli, project, *SESSION)
    assert view["runs"][0]["last_verdict"]["checks"] == {"unknown": 2, "fail": 1, "inconclusive": 1}
    assert "private source" not in json.dumps(view)


def test_setup_review_is_separate_from_selection(cli, project):
    assert cli(project, "setup", "--portable")[0] == 0
    _imported(project, "first")
    before = snapshot(project)
    view = inspect(cli, project, "--ticket", "first", *SESSION)
    assert view["selection"]["ticket"] == "first" and view["blocker"] == "setup_uncommitted"
    assert "begin" not in view["action"] and snapshot(project) == before


def test_unattended_label_is_not_an_identity(cli, project):
    start(cli, project)
    view = inspect(cli, project, *SESSION, env={"FACTORY_UNATTENDED": "1"})
    assert view["blocker"] == "no_session" and view["runs"][0]["claim"] == "live"


def test_checkout_blocker_is_distinct_from_scope(cli, project):
    set_up(cli, project)
    assert cli(project, "begin", "trip", *SESSION, "--ask", "Internal planning notes",
               env={"CLAUDE_CODE_SESSION_ID": "one"})[0] == 0
    _imported(project, "second")
    before = snapshot(project)
    view = inspect(cli, project, "--ticket", "second", *SESSION, env={"CLAUDE_CODE_SESSION_ID": "two"})
    assert view["selection"]["ticket"] == "second" and view["runs"] == []
    assert view["blocker"] == "checkout_in_use" and "checkout" in view["action"]
    assert snapshot(project) == before
