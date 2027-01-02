"""Real CLI handoffs keep commitments through progress and across checkouts."""
import json

import pytest

from conftest import PLUGIN, git
from test_assignment import BRIEF, SESSION, record, start
from test_improvement_proposal import body, call, history

ORIGINAL = {**BRIEF, "constraints": ["Do not publish until reviewed"]}
FIELDS = ["completed", "constraints", "decisions", "jobs", "remaining"]


def inspect(cli, project):
    code, row, _ = cli(project, "assignment", "trip", *SESSION)
    assert code == 0, row
    return row


def share(cli, project):
    code, portable, _ = cli(project, "assignment", "trip", "--export", *SESSION)
    assert code == 0, portable
    path = project / "sstack-handoffs/trip.json"
    path.parent.mkdir()
    path.write_text(json.dumps(portable))
    git(project, "add", "sstack-handoffs")
    git(project, "commit", "-qm", "docs: pass on the assignment")
    return path


def refuse(cli, project, proposed, fields):
    code, row, raw = record(cli, project, proposed)
    assert code == 1, row
    assert row["error"]["code"] == "scope_changed"
    assert ", ".join(fields) in row["error"]["message"]
    assert "--revise" in raw
    assert not any(ORIGINAL[key][0] in raw for key in FIELDS)


@pytest.mark.parametrize("clone", [False, True], ids=["local", "fresh-clone"])
def test_record_keeps_previous_commitments(cli, project, tmp_path, clone):
    start(cli, project)
    assert record(cli, project, ORIGINAL)[0] == 0
    if clone:
        share(cli, project)
        fresh = tmp_path / "fresh"
        git(project, "clone", "-q", "--no-local", str(project), str(fresh))
        git(fresh, "config", "user.email", "test@example.com")
        git(fresh, "config", "user.name", "Test")
        project = fresh
        assert inspect(cli, project)["execution"] == "unconfirmed"
        assert cli(project, "setup")[0] == 0
        code, row, _ = cli(project, "begin", "trip", *SESSION, "--ask", "Continue demand reports",
                           "--lane", "fast", "--branch", "resume-trip")
        assert code == 0, row

    before = inspect(cli, project)
    assert (before["local"] is None) == clone
    assert (before["portable"] is not None) == clone
    lost = {key: value for key, value in ORIGINAL.items() if key not in FIELDS}
    refuse(cli, project, {**lost, "remaining": []}, FIELDS)
    assert inspect(cli, project) == before


def revise(cli, project, brief):
    code, row, _ = cli(project, "assignment", "trip", "--record", "--revise", *SESSION, stdin=json.dumps(brief))
    assert code == 0 and row["recorded"], row


def test_additions_reordering_and_exact_completion_are_progress(cli, project):
    start(cli, project)
    assert record(cli, project, ORIGINAL)[0] == 0
    assert set(inspect(cli, project)["local"]) == {"schema", "ticket", "revision", "brief", "evidence"}
    for field in FIELDS:
        refuse(cli, project, {**ORIGINAL, field: ["Replacement"]}, [field])
    almost = [*ORIGINAL["completed"], "Report transfer"]
    refuse(cli, project, {**ORIGINAL, "remaining": [], "completed": almost}, ["remaining"])

    updates = {field: [*ORIGINAL[field], f"More {field}"] for field in FIELDS}
    extended = {**ORIGINAL, **updates, "questions": [], "next": "Cross-check totals"}
    assert record(cli, project, extended)[0] == 0
    reordered = {**extended, **{field: items[::-1] for field, items in updates.items()}}
    assert record(cli, project, reordered)[0] == 0
    share(cli, project)
    done = {**reordered, "remaining": [], "completed": [*reordered["completed"], *reordered["remaining"]],
            "next": "Review totals"}
    assert record(cli, project, done)[0] == 0
    view = inspect(cli, project)
    assert view["attention_fields"] == [] and not view["portable_reviewed"]
    assert view["local"]["brief"] == done
    assert not record(cli, project, done)[1]["recorded"]


def test_review_covers_only_acknowledged_differences_in_the_same_handoff(cli, project):
    start(cli, project)
    assert record(cli, project, ORIGINAL)[0] == 0
    path = share(cli, project)
    updated = {**ORIGINAL, "constraints": [], "jobs": [], "protected": ["Keep existing fares"]}
    refuse(cli, project, updated, ["constraints", "jobs", "protected"])
    revise(cli, project, updated)
    view = inspect(cli, project)
    assert view["scope_conflict"] and view["portable_reviewed"]
    assert view["attention_fields"] == ["constraints", "jobs", "protected"]
    assert "reviewed_portable" not in view["local"]

    # New local obligations still apply while the old portable file remains.
    progressed = {**updated, "decisions": [*updated["decisions"], "Count transfers once"],
                  "jobs": ["weekly"], "next": "Verify the weekly report"}
    assert record(cli, project, progressed)[0] == 0
    refuse(cli, project, updated, ["decisions", "jobs"])
    assert not record(cli, project, progressed)[1]["recorded"]
    code, exported, _ = cli(project, "assignment", "trip", "--export", *SESSION)
    assert code == 0 and set(exported) == {"schema", "ticket", "revision", "brief"}
    assert exported["brief"] == progressed

    # A different portable document requires a fresh comparison against both sources.
    incoming = json.loads(path.read_text())
    incoming["brief"]["remaining"].append("Reconcile fares")
    path.write_text(json.dumps(incoming))
    view = inspect(cli, project)
    assert view["local_stale"] and not view["portable_reviewed"]
    assert view["attention_fields"] == ["constraints", "jobs", "protected", "remaining"]
    refuse(cli, project, updated, ["constraints", "decisions", "jobs", "protected", "remaining"])
    assert cli(project, "assignment", "trip", "--export", *SESSION)[1]["error"]["code"] == "stale_assignment"


def test_inspection_distinguishes_missing_commitments_from_scope(cli, project):
    start(cli, project)
    assert record(cli, project, ORIGINAL)[0] == 0
    path = share(cli, project)
    incoming = json.loads(path.read_text())
    incoming["brief"]["decisions"].append("Publish weekly aggregates")
    path.write_text(json.dumps(incoming))
    view = inspect(cli, project)
    assert view["attention_fields"] == ["decisions"]
    assert not view["scope_conflict"] and not view["portable_reviewed"]
    refuse(cli, project, ORIGINAL, ["decisions"])
    assert record(cli, project, incoming["brief"])[0] == 0
    assert inspect(cli, project)["attention_fields"] == []


def test_finished_work_stays_visible_and_may_be_reopened_without_a_handoff(cli, project):
    start(cli, project)
    assert record(cli, project, ORIGINAL)[0] == 0
    done = {**ORIGINAL, "remaining": [], "completed": [*ORIGINAL["completed"], *ORIGINAL["remaining"]]}
    assert record(cli, project, done)[0] == 0
    refuse(cli, project, {**done, "completed": ORIGINAL["completed"]}, ["completed"])
    assert inspect(cli, project)["local"]["brief"] == done
    assert record(cli, project, ORIGINAL)[0] == 0
    assert inspect(cli, project)["local"]["brief"] == ORIGINAL


def test_export_rechecks_legacy_assignment_without_review_receipt(cli, project, monkeypatch):
    from factory_cli import assignment
    from factory_cli.common import Context, FactoryError

    start(cli, project)
    assert record(cli, project, ORIGINAL)[0] == 0
    share(cli, project)
    updated = {**ORIGINAL, "constraints": []}
    revise(cli, project, updated)
    original = assignment._load

    def legacy(*args, **kwargs):
        value = original(*args, **kwargs)
        if value and kwargs.get("private"):
            value.pop("reviewed_portable", None)
        return value

    monkeypatch.setattr(assignment, "_load", legacy)
    monkeypatch.setenv("FACTORY_NOW", "2026-01-01T00:00:00Z")
    with pytest.raises(FactoryError) as failure:
        assignment._record(Context(project=project, plugin_root=PLUGIN), "trip", "owner", True, False)
    assert failure.value.code == "stale_assignment"


def test_count_duplicate_commitments_even_when_marking_complete(cli, project):
    start(cli, project)
    both = {**ORIGINAL, "remaining": ORIGINAL["remaining"] * 2}
    assert record(cli, project, both)[0] == 0
    done = {**both, "remaining": [], "completed": ORIGINAL["completed"] + ORIGINAL["remaining"]}
    refuse(cli, project, done, ["remaining"])
    assert record(cli, project, {**done, "completed": done["completed"] + ORIGINAL["remaining"]})[0] == 0


def test_workflow_approval_and_withdrawal_stale_assignment_at_same_revision(cli, monkeypatch, body, history):
    ctx, _ = history
    project = ctx.project
    start(cli, project)
    head = git(project, "rev-parse", "HEAD")
    export = ("assignment", "trip", "--export", *SESSION)
    digest = call(monkeypatch, ctx, body)["digest"]

    def refresh():
        assert record(cli, project, ORIGINAL)[1]["recorded"]
        view = inspect(cli, project)
        assert not view["local_stale"]
        code, portable, _ = cli(project, *export)
        assert code == 0 and portable == {"schema": 1, "ticket": "trip", "revision": head, "brief": ORIGINAL}
        return view

    before = refresh()
    for decision in ({"approve": digest}, {"revoke": digest}):
        assert call(monkeypatch, ctx, body, **decision)["changed"]
        assert git(project, "rev-parse", "HEAD") == head
        assert inspect(cli, project) == {**before, "local_stale": True}
        code, error, raw = cli(project, *export)
        assert code == 1 and error["error"]["code"] == "stale_assignment"
        private = (digest, before["local"]["evidence"], body["lesson"], body["reason"],
                   "Internal planning notes", "private command", "private diagnostic", str(project))
        assert not any(text in raw for text in private)
        after = refresh()
        assert after["local"]["evidence"] != before["local"]["evidence"]
        before = after


def test_live_lease_extensions_keep_the_reviewed_handoff(cli, project):
    start(cli, project)
    assert record(cli, project)[1]["recorded"]
    export = ("assignment", "trip", "--export", *SESSION)
    before = cli(project, *export)
    assert before[0] == 0
    for minute in (0, 1, 2):
        env = {"FACTORY_NOW": f"2026-01-01T00:0{minute}:00Z"}
        assert cli(project, "run", "claim", "trip", *SESSION, env=env)[0] == 0
    run = cli(project, "run", "show", "trip", env=env)[1]
    assert [e["event"] for e in run["history"][-3:]] == ["renewed"] * 3
    assert cli(project, *export, env=env) == before
    assert not inspect(cli, project)["local_stale"]
    assert not record(cli, project)[1]["recorded"]


@pytest.mark.parametrize("change", ["shorter", "expired", "release", "job"])
def test_live_extension_does_not_hide_an_earlier_change(cli, project, change):
    start(cli, project)
    assert record(cli, project)[1]["recorded"]
    claim = ("run", "claim", "trip", *SESSION)
    env = {"FACTORY_NOW": "2026-01-01T02:00:00Z"} if change == "expired" else {}
    if change == "release":
        assert cli(project, "run", "release", "trip", *SESSION)[0] == 0
    elif change == "job":
        assert cli(project, "run", "job", "trip", *SESSION, "--job", "check", "--state", "started")[0] == 0
    options = ("--lease-minutes", "1") if change == "shorter" else ()
    assert cli(project, *claim, *options, env=env)[0] == 0
    assert cli(project, *claim, env=env)[0] == 0
    code, row, _ = cli(project, "assignment", "trip", "--export", *SESSION, env=env)
    assert code == 1 and row["error"]["code"] == "stale_assignment"


def test_ambiguous_renewal_stays_in_the_handoff_evidence():
    from factory_cli.assignment import _reviewed_run

    start, end = "2026-01-01T01:00:00Z", "2026-01-01T02:00:00Z"
    claim = {"session": "owner", "lease_until": end}
    detail = {"session": "owner", "previous": None, "lease_only": True, "lease_from": start, "lease_to": end}
    event = {"event": "renewed", "at": "2026-01-01T00:30:00Z", "phase": "build", "detail": detail}
    run = {"claim": claim, "phase": "build", "history": [event]}
    assert _reviewed_run(run) == {**run, "claim": {**claim, "lease_until": start}, "history": []}
    legacy = {k: v for k, v in detail.items() if k not in ("lease_from", "lease_to")}
    for changed in (legacy, {**detail, "previous": "other"}, {**detail, "lease_to": start},
                    {**detail, "lease_from": "invalid"}, {**detail, "lease_from": "2026-01-01T03:00:00Z"},
                    {**detail, "session": "other"}, {**detail, "extra": "new evidence"}):
        ambiguous = {**event, "detail": changed}
        original = {**run, "history": [ambiguous]}
        assert _reviewed_run(original) == original
    assert run["history"] == [event] and claim["lease_until"] == end


def test_a_refused_save_points_to_the_omitted_task_without_printing_it(cli, project):
    start(cli, project)
    old = {**ORIGINAL, "remaining": ["Review the route", "Private adjustment", "Record transfers"]}
    assert record(cli, project, old)[0] == 0
    new = {**old, "remaining": ["Record transfers"], "completed": [*old["completed"], "Review the route"]}
    code, row, raw = record(cli, project, new)
    assert code == 1 and row["error"]["code"] == "scope_changed"
    message = row["error"]["message"]
    assert "local.brief.remaining[1]" in message and "sstack assignment trip" in message
    assert "remaining or completed" in message and "Private adjustment" not in raw
    code, saved, _ = cli(project, "assignment", "trip")
    assert code == 0 and saved["local"]["brief"] == old
    new["completed"].append(saved["local"]["brief"]["remaining"][1])
    assert record(cli, project, new)[0] == 0
    assert inspect(cli, project)["local"]["brief"] == new


def test_refusal_separates_a_local_loss_from_an_unreviewed_portable_change(cli, project):
    start(cli, project)
    assert record(cli, project, ORIGINAL)[0] == 0
    path = share(cli, project)
    local = {**ORIGINAL, "jobs": ["daily", "Private report", "daily"]}
    assert record(cli, project, local)[0] == 0
    shared = json.loads(path.read_text())
    shared["brief"]["decisions"].insert(0, "Private exception")
    path.write_text(json.dumps(shared))
    proposed = {**local, "jobs": ["Private report", "daily"]}
    before = inspect(cli, project)
    code, row, raw = record(cli, project, proposed)
    assert code == 1 and row["error"]["code"] == "scope_changed"
    message = row["error"]["message"]
    assert "local.brief.jobs[2]" in message and "portable.brief.decisions[0]" in message
    assert "Private" not in raw and "daily" not in raw and inspect(cli, project) == before
    revise(cli, project, local)
    code, row, _ = record(cli, project, proposed)
    assert code == 1 and "local.brief.jobs[2]" in row["error"]["message"]
    assert "portable" not in row["error"]["message"]


def test_scope_diagnostics_are_bounded_on_long_lists(cli, project):
    start(cli, project)
    original = {**ORIGINAL, "remaining": [f"Sensitive work {index}" for index in range(128)]}
    assert record(cli, project, original)[0] == 0
    code, row, raw = record(cli, project, {**original, "remaining": [], "objective": "Other"})
    assert code == 1 and row["error"]["code"] == "scope_changed"
    message = row["error"]["message"]
    assert "local.brief.objective" in message and "local.brief.remaining[0]" in message
    assert "more" in message and len(message) < 400 and "Sensitive" not in raw
    assert inspect(cli, project)["local"]["brief"] == original
