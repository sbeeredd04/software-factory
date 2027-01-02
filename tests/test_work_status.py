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


def test_progress_marks_the_brief_stale_but_keeps_the_next_check_private(cli, project):
    start(cli, project)
    assert record(cli, project)[1]["recorded"]
    ready = inspect(cli, project, "--ticket", "trip", *SESSION)
    row, = ready["runs"]
    assert row["local_brief"] == "checkout_unchecked"
    stale = {**ready, "runs": [{**row, "local_brief": "stale"}]}
    ruled_out = {"criterion": "Report transfers", "outcome": "refuted", "evidence": "Same stop code on both legs",
                 "change": "Stop codes match", "next": "Compare the service dates"}
    side = {"criterion": "Legend layout", "outcome": "deferred", "evidence": "Long labels wrap",
            "change": "Separate display issue", "next": "Measure the legend width"}
    for note in (ruled_out, side):
        assert cli(project, "progress", "trip", "--record", *SESSION, stdin=json.dumps(note))[1]["recorded"]
        assert inspect(cli, project, "--ticket", "trip", *SESSION) == stale
        view = cli(project, "assignment", "trip", *SESSION)[1]
        assert view["local_stale"] and view["run"]["progress"]["latest"]["next"] == ruled_out["next"]
        assert record(cli, project)[1]["recorded"]
        assert inspect(cli, project, "--ticket", "trip", *SESSION) == ready


def test_expired_owner_and_unknown_job(cli, project):
    start(cli, project)
    assert cli(project, "run", "job", "trip", *SESSION, "--job", "audit", "--state", "started")[0] == 0
    data = inspect(cli, project, "--ticket", "trip", "--session", "new", env=LATER)
    row, = data["runs"]
    assert row["claim"] == "expired" and row["owner"] is None
    assert row["jobs"]["started_without_exit"] == ["audit"]
    assert "recover a claim" in data["action"] and "job" in data["action"]
    assert data["selection"]["ticket"] == "trip"
    assert cli(project, "run", "claim", "trip", "--session", "new", env=LATER)[0] == 0
    assert inspect(cli, project, "--session", "new", env=LATER)["runs"][0]["owner"] == "new"


def test_missing_job_exit_keeps_the_next_step_across_release_and_reclaim(cli, project):
    start(cli, project)
    original = inspect(cli, project, *SESSION)["action"]
    assert "verify" in original
    assert cli(project, "run", "job", "trip", *SESSION, "--job", "audit", "--state", "started")[0] == 0
    assert cli(project, "run", "release", "trip", *SESSION)[0] == 0
    session = ("--session", "new")
    released = inspect(cli, project, *session)
    assert "recover a claim" in released["action"] and original not in released["action"]
    assert cli(project, "run", "claim", "trip", *session)[0] == 0
    before = snapshot(project)
    owned = inspect(cli, project, *session)
    assert original in owned["action"] and snapshot(project) == before
    for view in (released, owned):
        assert "before repeating an outstanding job" in view["action"]
        assert view["runs"][0]["jobs"] == {"started_without_exit": ["audit"], "latest_exit": None}


def test_owner_can_follow_a_replaced_answer_before_the_first_pass(cli, project):
    import shlex

    start(cli, project)
    decision = ("intent", "append", "--type", "decision", "--ticket", "trip", "--text")
    old, new = "Use the private ledger", "Use the private register"
    source = cli(project, *decision, old)[1]["id"]
    original = inspect(cli, project, *SESSION)["action"]
    assert cli(project, *decision, new, "--supersedes", source, "--pending")[0] == 0
    assert inspect(cli, project, *SESSION)["action"] == original
    assert cli(project, *decision, new, "--supersedes", source)[0] == 0
    assert cli(project, "run", "release", "trip", *SESSION)[0] == 0
    owner = ("--session", "returning owner")
    assert cli(project, "run", "claim", "trip", *owner)[0] == 0
    before = snapshot(project)
    view = inspect(cli, project, "--ticket", "trip", *owner)
    assert snapshot(project) == before
    assert all(text not in json.dumps(view) for text in (old, new, "correction_review"))
    assert "verify" in view["action"].lower() and "sstack assignment" in view["action"]
    command = shlex.split(view["action"].split("sstack ", 1)[1].split(". ", 1)[0])
    assert command == ["assignment", "trip", *owner]
    review = cli(project, *command)[1]["run"]["correction_review"]
    assert [r["text"] for r in review["rulings"]] == [f"trip: {new}"]
    assert "sstack assignment trip" not in inspect(cli, project, *SESSION)["action"]


def test_incomplete_correction_cannot_hide_the_work_summary(cli, project, monkeypatch):
    from conftest import PLUGIN
    from factory_cli import runs, work_status
    from factory_cli.common import Context

    start(cli, project)
    ctx = Context(project=project, plugin_root=PLUGIN)
    monkeypatch.setenv("FACTORY_NOW", "2026-01-01T00:00:00Z")
    load = runs.list_runs

    def incomplete(*args, **kwargs):
        records = load(*args, **kwargs)
        records[0]["history"].append({"event": "struck", "detail": {}})
        return records

    monkeypatch.setattr(runs, "list_runs", incomplete)
    view = work_status.inspect(ctx, "trip", SESSION[-1])
    assert view["selection"]["ticket"] == "trip" and "verify" in view["action"].lower()
    monkeypatch.setattr(work_status, "_blocker", lambda *args: "checkout_in_use")
    assert "Another worker holds" in work_status.inspect(ctx, "trip", SESSION[-1])["action"]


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


def test_version_mismatch_keeps_the_focused_run_and_job_without_selecting_work(cli, project):
    from test_setup import _set_version

    assert cli(project, "setup", "--portable", "--commit")[0] == 0
    for ticket in ("detour", "trip"):
        assert cli(project, "begin", ticket, *SESSION, "--ask", "Private plans", "--lane", "fast")[0] == 0
        if ticket == "detour":
            assert cli(project, "run", "release", ticket, *SESSION)[0] == 0
    assert cli(project, "run", "job", "trip", *SESSION, "--job", "audit", "--state", "started")[0] == 0
    _imported(project, "summary", "trip")
    assert cli(project, "focus", *SESSION, "--ticket", "summary")[0] == 0
    healthy = inspect(cli, project, *SESSION)
    assert healthy["selection"]["ticket"] == "trip"
    _set_version(project, "0.1.0")
    before = snapshot(project)
    data = inspect(cli, project, *SESSION)
    assert data["runtime"] == "degraded" and data["faults"] == ["version_mismatch"]
    assert data["selection"]["ticket"] is None and "sstack doctor" in data["action"]
    assert data["after"] == healthy["after"] and data["runs"] == healthy["runs"]
    row, = data["runs"]
    assert row["ticket"] == "trip" and row["owner"] == "owner" and row["jobs"]["started_without_exit"] == ["audit"]
    assert all(text not in json.dumps(data) for text in ("Private plans", "detour", "Do summary.", "sstack run list"))
    assert snapshot(project) == before


def test_version_mismatch_warns_only_when_a_queue_hold_limits_the_goal(cli, project):
    from test_queue import ticket
    from test_setup import _set_version

    assert cli(project, "setup", "--portable", "--commit")[0] == 0
    assert cli(project, "begin", "trip", *SESSION, "--ask", "Private draft", "--lane", "fast")[0] == 0
    source = ticket(project, "summary", "Print totals", "Private summary", "after: [trip]\n")
    assert cli(project, "queue", "sync")[0] == 0
    _set_version(project, "0.1.0")
    assert inspect(cli, project, "--ticket", "summary")["runs"][0]["ticket"] == "trip"
    source.write_text(source.read_text().replace("Private summary", "Private revision"))
    before = snapshot(project)
    held = inspect(cli, project, "--ticket", "summary")
    assert held["faults"] == ["version_mismatch"] and held["selection"]["ticket"] is None
    assert held["after"] == {"summary": []} and held["runs"] == []
    assert "sstack doctor" in held["action"] and "sstack run list" in held["notice"]
    assert "Private" not in json.dumps(held)
    assert "sstack run list" not in inspect(cli, project, "--ticket", "trip")["notice"]
    assert snapshot(project) == before


def test_degraded_scope_warns_when_prerequisites_cannot_be_read(cli, project):
    from test_setup import _set_version

    assert cli(project, "setup", "--portable", "--commit")[0] == 0
    _set_version(project, "0.1.0")
    _imported(project, "summary", "private invalid text")
    for mixed in (False, True):
        if mixed:
            _imported(project, "summary", "trip")
            (project / ".factory/overrides.toml").write_text("[broken")
        before = snapshot(project)
        data = inspect(cli, project, "--ticket", "summary")
        assert data["runtime"] == "degraded" and data["selection"]["ticket"] is None
        assert ("corrupt_config" in data["faults"]) == mixed
        assert "sstack doctor" in data["action"] and "sstack run list" in data["notice"]
        assert "private invalid text" not in json.dumps(data) and snapshot(project) == before
        if mixed:
            assert data["after"] == {}


def test_unreadable_queue_keeps_the_named_run_and_setup_fault(cli, project, monkeypatch):
    from conftest import PLUGIN
    from factory_cli import next as scheduler, work_status
    from factory_cli.common import Context, FactoryError
    from test_setup import _set_version

    start(cli, project)
    _set_version(project, "0.1.0")

    def unreadable(*args, **kwargs):
        raise FactoryError("corrupt_state", "private diagnostic")

    monkeypatch.setattr(scheduler, "_scan", unreadable)
    before = snapshot(project)
    view = work_status.inspect(Context(project=project, plugin_root=PLUGIN), "trip", "owner")
    assert view["faults"] == ["version_mismatch"] and view["selection"]["ticket"] is None
    assert view["runs"][0]["ticket"] == "trip" and "sstack run list" in view["notice"]
    assert "private diagnostic" not in json.dumps(view) and snapshot(project) == before


def test_no_setup_or_portable_brief_grants_no_action(cli, project):
    folder = project / "sstack-handoffs"
    folder.mkdir()
    (folder / "trip.json").write_text(json.dumps(dict(schema=1, ticket="trip", revision="a"*40, brief=BRIEF)))
    before = snapshot(project)
    data = inspect(cli, project, "--ticket", "trip")
    assert data["handoffs"] == ["trip"] and data["runtime"] == "not_configured"
    compact = inspect(cli, project, "--handoff", "brief")
    assert compact["handoffs"] == ["trip"] and compact["runs"] == []
    assert BRIEF["objective"] not in json.dumps(compact)
    assert data["runs"] == [] and data["selection"]["ticket"] is None
    assert "sstack assignment trip" in data["notice"] and "daily" not in json.dumps(data)
    assert BRIEF["objective"] not in json.dumps(data) and snapshot(project) == before


def test_portable_jobs_prompt_review_until_local_reconciliation(cli, project):
    start(cli, project)
    original = inspect(cli, project, *SESSION)
    folder = project / "sstack-handoffs"
    folder.mkdir()
    brief = dict(BRIEF, jobs=["private-job-key"])
    handoff = dict(schema=1, ticket="trip", revision=original["revision"], brief=brief)
    path = folder / "trip.json"
    path.write_text(json.dumps(handoff))
    before = snapshot(project)
    view = inspect(cli, project, *SESSION)
    assert "sstack assignment trip" in view["notice"] and "private-job-key" not in json.dumps(view)
    assert view["action"] == original["action"] and view["selection"] == original["selection"]
    assert view["runs"] == original["runs"] and snapshot(project) == before
    assert "sstack assignment trip" not in inspect(cli, project, "--ticket", "other")["notice"]

    assert cli(project, "assignment", "trip", "--record", "--revise", *SESSION,
               stdin=json.dumps(dict(BRIEF, jobs=[])))[0] == 0
    assert inspect(cli, project, *SESSION)["notice"] == original["notice"]
    path.write_text(json.dumps(dict(handoff, brief=dict(brief, jobs=["another-key"]))))
    assert "sstack assignment trip" in inspect(cli, project, *SESSION)["notice"]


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


def test_only_the_latest_kernel_pass_can_prompt_a_comparison_review():
    from factory_cli import work_status

    claim = {"check": "same-behaviour", "result": "skipped", "unconfirmed_examples": 2}
    cases = [{"check": f".factory/tickets/rate/examples/accept-{n}.py", "command": "check", "result": "skipped"}
             for n in (1, 2)]
    detail = {"verdict": "pass", "kernel_checks": True, "binding": {"head": "old"}, "evidence": [*cases, claim]}
    history = [{"event": "verdict", "detail": detail}]
    record = {"ticket": "rate", "history": history}
    last = work_status._last_verdict(record)
    assert last["unconfirmed_examples"] == 2 and last["checks"] == {"skipped": 3}
    row = {"ticket": "rate", "claim": "owned", "branch": "local", "checkout": ".", "phase": "integrate",
           "jobs": {"started_without_exit": []}, "last_verdict": last}
    view = {"runtime": "configured", "blocker": None, "branch": "local", "revision": "new",
            "selection": {"ticket": "rate"}, "runs": [row]}
    assert "--check" not in work_status._action(view)
    view["revision"] = "old"
    assert "2 frozen examples" in work_status._action(view)
    assert "intent show" in work_status._action(view, correction=True)
    for changes in ({"evidence": []}, {"kernel_checks": False}, {"verdict": "fail"},
                    {"evidence": [dict(claim, unconfirmed_examples=True)]}):
        history.append({"event": "verdict", "detail": {**detail, **changes}})
        assert "unconfirmed_examples" not in work_status._last_verdict(record)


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


def test_focused_views_scan_once_and_recheck_the_next_call(cli, project):
    from unittest.mock import patch

    from conftest import PLUGIN
    from factory_cli import assignment, queue_local, regress, tickets, work_status
    from factory_cli.common import Context
    from test_queue import ticket

    assert cli(project, "setup", "--portable")[0] == 0
    ticket(project, "trip", "Print totals", "Show the total.", "after: [route]\n")
    route = ticket(project, "route", "Compute route", "Find stops.")
    assert cli(project, "queue", "sync")[0] == 0
    ctx = Context(project=project, plugin_root=PLUGIN)

    def check(expected, reachable):
        for view in (assignment.blockers, work_status.inspect):
            with (patch.object(regress, "landed", wraps=regress.landed) as history,
                  patch.object(queue_local, "backend", wraps=queue_local.backend) as backlog,
                  patch.object(tickets, "meta", wraps=tickets.meta) as metadata):
                assert view(ctx, "trip", "reader")["selection"]["ticket"] == expected
                assert history.call_count == backlog.call_count == 1
                assert metadata.call_count == reachable

    check("route", 2)
    route.write_text("Changed request\n")
    check(None, 1)


def test_inventory_hashes_unchanged_intent_once_per_view(cli, project, monkeypatch):
    from pathlib import Path

    from conftest import PLUGIN
    from factory_cli import work_status
    from factory_cli.common import Context

    set_up(cli, project)
    head = git(project, "rev-parse", "HEAD")
    for name in ("trip", "route"):
        assert cli(project, "run", "create", name, "--branch", "main", "--base-sha", head)[0] == 0
        assert cli(project, "run", "claim", name, *SESSION)[0] == 0
        assert cli(project, "assignment", name, "--record", *SESSION, stdin=json.dumps(BRIEF))[0] == 0
        if name == "trip":
            assert cli(project, "run", "release", name, *SESSION)[0] == 0

    ctx = Context(project=project, plugin_root=PLUGIN)
    reads = []
    read = Path.read_bytes

    def count(path):
        if path == ctx.state / "intent" / "log.jsonl":
            reads.append(path)
        return read(path)

    monkeypatch.setattr(Path, "read_bytes", count)

    def briefs():
        return {row["ticket"]: row["local_brief"] for row in work_status.inspect(ctx, None, "owner")["runs"]}

    assert briefs() == {"trip": "stale", "route": "checkout_unchecked"}
    assert len(reads) == 1
    assert cli(project, "intent", "append", "--type", "decision", stdin="Include all transfers.")[0] == 0
    assert briefs() == {"trip": "stale", "route": "stale"}
    assert len(reads) == 2


def test_inventory_uses_one_scan_for_the_selection_and_rows(cli, project, monkeypatch):
    from unittest.mock import patch
    from conftest import PLUGIN
    from factory_cli import fuel, runs, work_status
    from factory_cli.common import Context

    assert cli(project, "setup", "--portable")[0] == 0
    ctx = Context(project=project, plugin_root=PLUGIN)
    head = git(project, "rev-parse", "HEAD")

    def view():
        with patch.object(runs, "list_runs", wraps=runs.list_runs) as history:
            snapshot = work_status.inspect(ctx, None, "reader")
            assert history.call_count == 1
            return snapshot

    assert view()["runs"] == []
    assert cli(project, "run", "create", "trip", "--branch", "main", "--base-sha", head)[0] == 0
    latest = view()
    assert latest["selection"]["ticket"] == latest["runs"][0]["ticket"] == "trip"

    monkeypatch.setattr(fuel, "binds", lambda ctx, host=None: True)
    monkeypatch.setattr(fuel, "day_over", lambda ctx: True)
    limited = view()
    assert limited["selection"]["ticket"] is None
    assert limited["runs"] == latest["runs"]


def test_work_summary_keeps_the_selected_phase_until_the_next_read(cli, project, monkeypatch):
    from conftest import PLUGIN
    from factory_cli import runs, work_status
    from factory_cli.common import Context

    start(cli, project)
    ctx = Context(project, PLUGIN)
    original = runs.list_runs

    def park_after_read(context):
        records = original(context)
        monkeypatch.setattr(runs, "list_runs", original)
        assert cli(project, "run", "advance", "trip", "parked", *SESSION, "--question", "Which stop?")[0] == 0
        return records

    monkeypatch.setattr(runs, "list_runs", park_after_read)
    first = work_status.inspect(ctx, None, SESSION[-1])
    assert first["selection"]["ticket"] == "trip" and first["runs"][0]["phase"] == "build"
    later = work_status.inspect(ctx, None, SESSION[-1])
    assert later["selection"]["ticket"] is None and later["runs"][0]["question_pending"]


def test_session_inventory_points_to_live_work_without_inheriting_it(project, cli):
    start(cli, project)
    assert cli(project, "focus", "--ticket", "trip", *SESSION)[0] == 0
    before = snapshot(project)
    plain = cli(project, "assignment")[1]
    code, listing, raw = cli(project, "assignment", *SESSION)
    assert code == 0 and listing["available"] == [] and listing["run"] is None
    assert listing["focus"] == listing["selection"]["ticket"] == "trip"
    assert listing["execution"] == "unconfirmed"
    assert "Internal planning notes" not in raw and "owner" not in raw
    lookup = "sstack status --work --session S"
    assert lookup in listing["notice"] and lookup not in plain["notice"]
    _, *args = lookup.split()
    args[-1] = SESSION[-1]
    code, work, _ = cli(project, *args)
    assert code == 0
    assert work["focus"] == work["selection"]["ticket"] == "trip"
    assert work["runs"][0]["claim"] == "owned"
    assert "Internal planning notes" not in json.dumps(work)
    assert lookup not in cli(project, "assignment", "trip", *SESSION)[1]["notice"]
    assert snapshot(project) == before


def test_first_start_only_checks_committed_code_for_code_edits(cli, project, monkeypatch):
    from conftest import PLUGIN
    from factory_cli import setup_commit, work_status
    from factory_cli.common import Context
    from test_queue import ticket

    ticket(project, "trip", "Print totals", "Show the total.")
    git(project, "add", "backlog")
    git(project, "commit", "-qm", "Add a request")
    assert cli(project, "setup", "--portable", "--commit")[0] == 0
    assert cli(project, "queue", "sync")[0] == 0
    monkeypatch.delenv("FACTORY_UNATTENDED", raising=False)
    monkeypatch.delenv("CLAUDE_CODE_SESSION_ID", raising=False)
    ctx = Context(project, PLUGIN)
    calls = []
    run = setup_commit._git

    def trace(ctx, *args, **env):
        calls.append(args)
        return run(ctx, *args, **env)

    monkeypatch.setattr(setup_commit, "_git", trace)

    def check(blocker, trees, heads):
        calls.clear()
        view = work_status.inspect(ctx, "trip", "reader")
        assert view["selection"]["ticket"] == "trip"
        assert view["blocker"] == blocker
        assert sum(args[0] == "ls-tree" for args in calls) == trees
        assert calls.count(("rev-parse", "--verify", "--quiet", "HEAD")) == heads

    check(None, 0, 1)
    (project / "notes.md").write_text("More detail")
    check(None, 0, 2)
    (project / "trip.py").write_text("count = 0\n")
    check("no_commit", 1, 1)
    git(project, "add", "trip.py")
    git(project, "commit", "-qm", "Add first source file")
    (project / "trip.py").write_text("count = 1\n")
    check(None, 1, 2)


def test_return_to_a_pass_recovers_private_test_names_without_verifying_again(cli, project):
    from test_change_runner import begun
    from test_lean import DISCRIMINATING, example

    begun(project, {"value.txt": "old\n", "probe.py": "pass\n"}, "python3 probe.py")
    example(project, DISCRIMINATING)
    assert cli(project, "freeze", "t1")[0] == 0
    (project / "value.txt").write_text("new\n")
    paths = ["test_first.py", "test_private.py"]
    for name in paths:
        (project / name).write_text("raise AssertionError('not in wrapper')\n")
    result = cli(project, "verify", "t1", "--session", "s")[1]
    assert result["verdict"] == "pass" and result["unconfirmed_change_tests"] == paths
    (project / paths[0]).unlink()
    before = snapshot(project)
    view = inspect(cli, project, "--ticket", "t1", "--session", "s")
    assert view["runs"][0]["last_verdict"]["unconfirmed_change_tests"] == 2
    assert "last pass" in view["action"].lower() and "Recheck" in view["action"]
    assert "sstack run show t1 --check change-test" in view["action"]
    assert not any(token in json.dumps(view) for token in [*paths, "probe.py", "not in wrapper"])
    private = cli(project, "run", "show", "t1", "--check", "change-test")[1]["events"][-1]
    assert private["unconfirmed_change_tests"] == paths
    assert paths[0] not in cli(project, "run", "show", "t1", "--check", "test")[2]
    assert snapshot(project) == before


def test_changed_test_lookup_yields_to_live_obligations():
    from factory_cli import work_status

    last = {"head": "a", "unconfirmed_change_tests": 1, "unconfirmed_examples": 2}
    row = {"ticket": "rate", "claim": "owned", "branch": "local", "checkout": ".", "phase": "integrate",
           "jobs": {"started_without_exit": []}, "last_verdict": last}
    view = {"runtime": "configured", "blocker": None, "branch": "local", "revision": "a",
            "selection": {"ticket": "rate"}, "runs": [row]}
    action = work_status._action(view)
    assert "1 changed test file" in action and "2 frozen examples" in action and "Recheck" in action
    assert "change-test" not in work_status._action(view, correction=True)
    assert "change-test" not in work_status._action({**view, "revision": "b"})
    row["jobs"]["started_without_exit"] = ["build"]
    assert action in work_status._action(view)
    assert "intent show" in work_status._action(view, correction=True)
    for hold in ({"claim": "live"}, {"checkout": "../elsewhere"},
                 {"phase": "build"}, {"last_verdict": {"head": "a", "checks": {"skipped": 1}}}):
        assert "change-test" not in work_status._action({**view, "runs": [{**row, **hold}]})


def test_failed_check_lookup_survives_a_successful_job(cli, project):
    from test_change_runner import begun
    from test_lean import DISCRIMINATING, example

    command = "grep -qx 5 private-rate.txt"
    begun(project, {"value.txt": "old\n", "private-rate.txt": "5\n"}, command)
    example(project, DISCRIMINATING)
    assert cli(project, "freeze", "t1")[0] == 0
    (project / "value.txt").write_text("new\n")
    (project / "private-rate.txt").write_text("6\n")
    session = ("--session", "s")
    assert cli(project, "verify", "t1", *session, "--whole-suite")[1]["verdict"] == "fail"
    job = ("run", "job", "t1", *session, "--job", "label", "--state")
    assert cli(project, *job, "started")[0] == 0
    pending = inspect(cli, project, *session)
    assert cli(project, *job, "finished", "--exit-code", "0")[0] == 0
    before = snapshot(project)
    view = inspect(cli, project, *session)
    action = view["action"]
    assert "sstack run show t1 --check test" in action and "private-rate" not in json.dumps(view)
    assert pending["action"].startswith("Check for a result") and pending["action"].endswith(action)
    assert view["runs"][0]["jobs"]["latest_exit"]["exit_code"] == 0
    saved = cli(project, "run", "show", "t1", "--check", "test")[1]["events"][-1]
    assert saved["results"] == [{"command": command, "result": "fail"}]
    assert snapshot(project) == before


def test_failed_check_lookup_keeps_unknown_and_mixed_labels_private():
    from factory_cli import work_status

    row = {"ticket": "rate", "phase": "build", "claim": "owned", "checkout": ".", "branch": "local"}
    view = {"runtime": "configured", "blocker": None, "branch": "local", "revision": "a",
            "selection": {"ticket": "rate"}, "runs": [row]}

    def saved(*labels, kernel=True):
        detail = {"kernel_checks": kernel, "verdict": "fail", "binding": {"head": "a"},
                  "evidence": [{"result": "fail", "check": name} for name in labels]}
        row["last_verdict"] = work_status._last_verdict({"history": [{"event": "verdict", "detail": detail}]})
        assert "private check" not in json.dumps(row)
        return work_status._action(view)

    for action in (saved("test", "lint"), saved("test", "private check"), saved({}), saved("test", kernel=False)):
        assert "sstack run show rate" in action and "--check" not in action
    assert "--check lint" in saved("lint", "lint")
    assert "run show" not in work_status._action(view, correction=True)
    for hold in ({"branch": "other"}, {"runtime": "degraded"}, {"blocker": "checkout_in_use"}):
        assert "run show" not in work_status._action({**view, **hold})
    row["claim"] = "released"
    assert "run show" not in work_status._action(view)


def test_portable_questions_are_private_and_scoped_to_the_returning_work(cli, project):
    folder = project / "sstack-handoffs"
    folder.mkdir()
    question = dict(BRIEF, jobs=[], questions=["Private open question?"])
    shared = dict(schema=1, ticket="trip", revision="a" * 40, brief=question)
    path = folder / "trip.json"
    path.write_text(json.dumps(shared))
    (folder / "broken.json").write_text(json.dumps(dict(shared, ticket="broken", brief={"jobs": ["secret"]})))
    before = snapshot(project)
    fresh = inspect(cli, project, "--handoff", "brief")
    assert "portable.brief.questions" in fresh["notice"] and "sstack assignment trip" in fresh["notice"]
    assert "portable.brief.jobs" not in fresh["notice"] and "Private open" not in json.dumps(fresh)
    assert fresh["invalid_handoffs"] == ["broken"] and fresh["runs"] == [] and snapshot(project) == before
    assert "portable.brief" not in inspect(cli, project, "--ticket", "other")["notice"]

    start(cli, project)
    current = inspect(cli, project, *SESSION)
    assert "portable.brief.questions" in current["notice"] and not current["runs"][0]["question_pending"]
    assert record(cli, project, dict(question, questions=[]))[0] == 0
    assert "portable.brief" not in inspect(cli, project, *SESSION)["notice"]
    path.write_text(json.dumps(dict(shared, brief=dict(question, questions=["Another question?"]))))
    assert "portable.brief.questions" in inspect(cli, project, *SESSION)["notice"]


def test_multiple_portable_questions_do_not_choose_work(cli, project):
    folder = project / "sstack-handoffs"
    folder.mkdir()
    for name in ("one", "two"):
        handoff = dict(schema=1, ticket=name, revision="a" * 40, brief=BRIEF)
        (folder / (name + ".json")).write_text(json.dumps(handoff))
    view = inspect(cli, project)
    assert view["selection"]["ticket"] is None and view["notice"].count("sstack assignment") == 1
    assert all("assignment " + name not in view["notice"] for name in ("one", "two"))
    scoped = inspect(cli, project, "--ticket", "one")
    assert "portable.brief.jobs" in scoped["notice"] and "portable.brief.questions" in scoped["notice"]
    assert "assignment one" in scoped["notice"] and "assignment two" not in scoped["notice"]
