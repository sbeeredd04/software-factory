"""A new session sees at most three still-active workflow lessons, alongside its principles."""

from conftest import git
from factory_cli import begin, improvement_proposal, intent
from test_improvement_proposal import body, call, history  # shared proposal and synthetic verdict fixtures
from test_lanes import add_lane


def test_start_keeps_recent_workflow_lessons_and_withdraws_revoked_advice(monkeypatch, body, history):
    ctx, _ = history
    intent.append(ctx, "principle", "Keep receipts readable.")
    assert begin._guidance(ctx) == {"principles": 1}
    for index in range(5):
        data = {**body, "lesson": f"Check field {index}.", "scope": "improve" if index == 4 else "workflow"}
        preview = call(monkeypatch, ctx, data)
        call(monkeypatch, ctx, data, approve=preview["digest"])
    result = begin._guidance(ctx)
    assert result["principles"] == 1
    assert [lesson["id"] for lesson in result["workflow_advice"]] == ["I3", "I4", "I5"]
    rows = improvement_proposal.review(ctx)["lessons"]
    assert [row["id"] for row in rows if row["eligible"]] == ["I3", "I4", "I5", "I6"]
    assert [row["resurfaces"] and row["resurfaces"]["id"] for row in rows] == [None, "I2", "I2", "I2", None]
    target = next(e for e in intent.read_entries(ctx) if e["id"] == "I4")
    call(monkeypatch, ctx, None, revoke=target["adaptation"]["digest"])
    after = begin._guidance(ctx)["workflow_advice"]
    assert [lesson["id"] for lesson in after] == ["I2", "I3", "I5"]
    assert rows[2]["resurfaces"] == after[0]


def test_lane_reads_live_intent_after_workflow_withdrawal(cli, monkeypatch, body, history):
    ctx, _ = history
    assert cli(ctx.project, "setup", "--portable", "--commit")[0] == 0
    digest = call(monkeypatch, ctx, body)["digest"]
    call(monkeypatch, ctx, body, approve=digest)
    git(ctx.project, "add", ".factory/intent")
    git(ctx.project, "commit", "-qm", "Keep the original export advice")
    lane = add_lane(ctx.project, "review", "factory/labels")
    page = lane / ".factory/intent/INTENT.md"
    assert body["lesson"] in page.read_text()
    assert cli(lane, "improve", "--review")[1]["lessons"][0]["eligible"]

    assert cli(ctx.project, "improve", "--revoke", digest)[1]["revoked"] == "I1"
    code, start, _ = cli(lane, "begin", "labels", "--session", "next", "--lane", "fast", "--ask", "Update labels")
    assert code == 0 and "workflow_advice" not in start
    assert cli(lane, "improve", "--review")[1]["lessons"] == []
    assert cli(lane, "intent", "show")[1]["active"][0]["revokes"] == digest
    assert body["lesson"] in page.read_text()  # The lane still has the earlier commit.
    line = cli(lane, "status", "--hook", stdin="{}")[1]["hookSpecificOutput"]["additionalContext"]
    assert "factory intent show" in line and "INTENT.md" not in line


def _save_intent(ctx):
    git(ctx.project, "add", ".factory/intent")
    git(ctx.project, "commit", "-qm", "Keep local review")


def test_resume_keeps_a_committed_local_approval_and_its_withdrawal(cli, monkeypatch, body, history):
    ctx, _ = history
    project = ctx.project
    assert cli(project, "setup", "--portable", "--commit")[0] == 0
    git(project, "branch", "factory/older")
    digest = call(monkeypatch, ctx, body)["digest"]
    call(monkeypatch, ctx, body, approve=digest)
    _save_intent(ctx)
    with intent.carried(ctx, "factory/older"):
        git(project, "switch", "-q", "factory/older")
    assert begin._guidance(ctx).get("workflow_advice") == [{"id": "I1", "check": "test", "lesson": body["lesson"]}]
    _save_intent(ctx)
    git(project, "switch", "-q", "main")
    call(monkeypatch, ctx, None, revoke=digest)
    _save_intent(ctx)
    with intent.carried(ctx, "factory/older"):
        git(project, "switch", "-q", "factory/older")
    assert "workflow_advice" not in begin._guidance(ctx)
    assert improvement_proposal.review(ctx)["lessons"] == []
    assert cli(project, "intent", "show")[1]["active"][0]["revokes"] == digest
    assert body["lesson"] not in intent.render_path(ctx).read_text()


def test_committed_withdrawal_on_a_ticket_does_not_restore_old_advice(cli, monkeypatch, body, history):
    ctx, _ = history
    project = ctx.project
    assert cli(project, "setup", "--portable", "--commit")[0] == 0
    digest = call(monkeypatch, ctx, body)["digest"]
    call(monkeypatch, ctx, body, approve=digest)
    _save_intent(ctx)
    git(project, "switch", "-qc", "factory/bill")
    intent.append(ctx, "decision", "Keep the due date.")
    _save_intent(ctx)
    git(project, "switch", "-q", "main")
    call(monkeypatch, ctx, None, revoke=digest)
    intent.append(ctx, "decision", "Change the billing period.")
    _save_intent(ctx)
    with intent.carried(ctx, "factory/bill"):
        git(project, "switch", "-q", "factory/bill")
    assert "workflow_advice" not in begin._guidance(ctx)
    active, _ = intent.current(intent.read_entries(ctx))
    assert [e["text"] for e in active if e["type"] == "decision"] == ["Keep the due date."]
    assert active[-1]["revokes"] == digest and active[-1]["supersedes"] == ["I1"]
    assert active[-1]["id"] == "I3"


def test_actual_switch_preserves_the_last_local_review(cli, monkeypatch, body, history):
    ctx, _ = history
    project = ctx.project
    assert cli(project, "setup", "--portable", "--commit")[0] == 0
    digest = call(monkeypatch, ctx, body)["digest"]
    call(monkeypatch, ctx, body, approve=digest)
    _save_intent(ctx)
    git(project, "branch", "earlier")
    call(monkeypatch, ctx, None, revoke=digest)
    intent.append(ctx, "note", "Summarize the meeting.", supersedes=["I2"])
    _save_intent(ctx)
    begin._switch(ctx, "earlier")
    assert improvement_proposal.review(ctx)["lessons"] == []
    assert intent.read_entries(ctx)[-1]["revokes"] == digest


def test_local_proof_does_not_authorize_retiring_a_rule(monkeypatch, body, history):
    import json

    ctx, _ = history
    intent.append(ctx, "principle", "Keep receipts readable.")
    before = intent.log_path(ctx).read_text()
    call(monkeypatch, ctx, body, approve=call(monkeypatch, ctx, body)["digest"])
    lesson = intent.read_entries(ctx)[1]
    changed = before + json.dumps({**lesson, "supersedes": ["I1"]}) + "\n"
    result = intent._transfer(intent.log_path(ctx), changed, changed, before, [intent._review_key(lesson)])
    assert result == before


def test_linked_checkout_withdrawal_uses_the_shared_history(cli, body, history, monkeypatch):
    ctx, _ = history
    assert cli(ctx.project, "setup", "--portable", "--commit")[0] == 0
    digest = call(monkeypatch, ctx, body)["digest"]
    call(monkeypatch, ctx, body, approve=digest)
    _save_intent(ctx)
    lane = add_lane(ctx.project, "return", "factory/return")
    code, result, _ = cli(lane, "improve", "--revoke", digest)
    assert code == 0 and result["revoked"] == "I1"
    assert improvement_proposal.review(ctx)["lessons"] == []


def test_intermediate_copy_cannot_displace_the_destination_investigation(cli, monkeypatch, body, history):
    ctx, _ = history
    assert cli(ctx.project, "setup", "--portable", "--commit")[0] == 0
    git(ctx.project, "branch", "middle")
    git(ctx.project, "branch", "parallel")
    for branch in ("main", "parallel"):
        git(ctx.project, "switch", "-q", branch)
        data = {**body, "lesson": f"Inspect {branch} first.", "scope": "improve"}
        call(monkeypatch, ctx, data, approve=call(monkeypatch, ctx, data)["digest"])
        _save_intent(ctx)
    git(ctx.project, "switch", "-q", "main")
    begin._switch(ctx, "middle")
    assert improvement_proposal.active(ctx, "improve")[0]["lesson"] == "Inspect main first."
    begin._switch(ctx, "parallel")
    assert improvement_proposal.active(ctx, "improve")[-1]["lesson"] == "Inspect parallel first."


def test_switch_protects_staged_intent_after_an_unrelated_review(cli, monkeypatch, body, history):
    import pytest
    from factory_cli.common import FactoryError

    ctx, _ = history
    assert cli(ctx.project, "setup", "--portable", "--commit")[0] == 0
    git(ctx.project, "branch", "other")
    call(monkeypatch, ctx, body, approve=call(monkeypatch, ctx, body)["digest"])
    _save_intent(ctx)
    git(ctx.project, "switch", "-q", "other")
    draft = ctx.state / "intent" / "draft.txt"
    draft.write_text("Keep this staged.")
    git(ctx.project, "add", ".factory/intent/draft.txt")
    draft.write_text("Different draft")
    with pytest.raises(FactoryError, match="staged intent"):
        begin._switch(ctx, "main")
    assert git(ctx.project, "show", ":.factory/intent/draft.txt") == "Keep this staged."
    assert draft.read_text() == "Different draft"


def test_receipt_write_failure_does_not_lose_an_approved_lesson(cli, monkeypatch, body, history):
    import pytest

    ctx, _ = history
    assert cli(ctx.project, "setup", "--portable", "--commit")[0] == 0
    git(ctx.project, "branch", "older")
    digest = call(monkeypatch, ctx, body)["digest"]
    call(monkeypatch, ctx, body, approve=digest)
    _save_intent(ctx)
    before = intent.read_entries(ctx)

    def unavailable(*args):
        raise OSError("Storage unavailable")

    with monkeypatch.context() as patch, pytest.raises(OSError):
        patch.setattr(intent, "write_json", unavailable)
        call(patch, ctx, None, revoke=digest)
    assert intent.read_entries(ctx) == before
    begin._switch(ctx, "older")
    assert begin._guidance(ctx)["workflow_advice"][0]["lesson"] == body["lesson"]


def test_stale_source_cannot_introduce_a_locally_withdrawn_lesson(cli, monkeypatch, body, history):
    ctx, _ = history
    assert cli(ctx.project, "setup", "--portable", "--commit")[0] == 0
    git(ctx.project, "branch", "clean")
    digest = call(monkeypatch, ctx, body)["digest"]
    call(monkeypatch, ctx, body, approve=digest)
    _save_intent(ctx)
    git(ctx.project, "branch", "stale")
    call(monkeypatch, ctx, None, revoke=digest)
    _save_intent(ctx)
    git(ctx.project, "switch", "-q", "stale")
    begin._switch(ctx, "clean")
    assert improvement_proposal.review(ctx)["lessons"] == []


def test_clean_review_switch_leaves_ticket_files_staged(cli, monkeypatch, body, history):
    ctx, _ = history
    assert cli(ctx.project, "setup", "--portable", "--commit")[0] == 0
    path = ctx.project / "item.md"
    path.write_text("---\nstatus: open\n---\nOriginal\n")
    git(ctx.project, "add", "item.md")
    git(ctx.project, "commit", "-qm", "Add work item")
    git(ctx.project, "branch", "prior")
    call(monkeypatch, ctx, body, approve=call(monkeypatch, ctx, body)["digest"])
    _save_intent(ctx)
    path.write_text("Independent staged draft")
    git(ctx.project, "add", "item.md")
    path.write_text("---\nstatus: done\n---\nOriginal\n")
    monkeypatch.setattr(begin.status_line, "marked", lambda *args: {"item.md": "done"})
    begin._switch(ctx, "prior")
    assert git(ctx.project, "show", ":item.md") == "Independent staged draft"
    assert begin._guidance(ctx)["workflow_advice"][0]["lesson"] == body["lesson"]


def test_failed_withdrawal_append_retains_the_prior_receipt(cli, monkeypatch, body, history):
    import pytest

    ctx, _ = history
    assert cli(ctx.project, "setup", "--portable", "--commit")[0] == 0
    git(ctx.project, "branch", "older")
    digest = call(monkeypatch, ctx, body)["digest"]
    call(monkeypatch, ctx, body, approve=digest)
    _save_intent(ctx)

    def unavailable(*args):
        raise OSError("Log unavailable")

    with monkeypatch.context() as patch, pytest.raises(OSError):
        patch.setattr(intent, "_behind", unavailable)
        call(patch, ctx, None, revoke=digest)
    begin._switch(ctx, "older")
    assert begin._guidance(ctx)["workflow_advice"][0]["lesson"] == body["lesson"]


def test_recovery_reuses_the_review_witnessed_before_checkout(cli, monkeypatch, body, history):
    import pytest

    ctx, _ = history
    assert cli(ctx.project, "setup", "--portable", "--commit")[0] == 0
    git(ctx.project, "branch", "older")
    digest = call(monkeypatch, ctx, body)["digest"]
    call(monkeypatch, ctx, body, approve=digest)
    _save_intent(ctx)

    def interrupted(*args):
        raise OSError("Interrupted before publication")

    with monkeypatch.context() as patch, pytest.raises(OSError):
        patch.setattr(intent, "_finish", interrupted)
        begin._switch(ctx, "older")
    assert git(ctx.project, "branch", "--show-current") == "older"
    monkeypatch.setattr(intent, "_witnessed", interrupted)
    intent.recover_switch(ctx)
    assert begin._guidance(ctx)["workflow_advice"][0]["lesson"] == body["lesson"]
    assert intent.render_path(ctx).read_text() == intent.render(ctx)


def test_a_withdrawal_retires_every_local_copy_of_the_approved_digest(cli, monkeypatch, body, history):
    ctx, _ = history
    assert cli(ctx.project, "setup", "--portable", "--commit")[0] == 0
    git(ctx.project, "branch", "clean")
    git(ctx.project, "branch", "parallel")
    digest = call(monkeypatch, ctx, body)["digest"]
    for day, branch in enumerate(("main", "parallel"), 1):
        git(ctx.project, "switch", "-q", branch)
        monkeypatch.setenv("FACTORY_NOW", f"2026-02-0{day}T09:00:00Z")
        call(monkeypatch, ctx, body, approve=digest)
        _save_intent(ctx)
    call(monkeypatch, ctx, None, revoke=digest)
    _save_intent(ctx)
    git(ctx.project, "switch", "-q", "main")
    begin._switch(ctx, "clean")
    assert "workflow_advice" not in begin._guidance(ctx)


def test_withdrawals_on_parallel_branches_keep_both_receipts(cli, monkeypatch, body, history):
    ctx, _ = history
    assert cli(ctx.project, "setup", "--portable", "--commit")[0] == 0
    digest = call(monkeypatch, ctx, body)["digest"]
    call(monkeypatch, ctx, body, approve=digest)
    _save_intent(ctx)
    git(ctx.project, "branch", "parallel")
    git(ctx.project, "branch", "stale")
    for day, branch in enumerate(("main", "parallel"), 1):
        git(ctx.project, "switch", "-q", branch)
        monkeypatch.setenv("FACTORY_NOW", f"2026-02-0{day}T09:00:00Z")
        call(monkeypatch, ctx, None, revoke=digest)
        _save_intent(ctx)
    git(ctx.project, "switch", "-q", "main")
    begin._switch(ctx, "stale")
    assert "workflow_advice" not in begin._guidance(ctx)


def test_begin_context_keeps_current_pending_and_configured_checks_together(cli, project):
    from test_queue_revision import ok

    def issue(*args):
        return ok(project, cli, *args)

    issue("setup", "--portable", "--commit")
    issue("config", "set-checks", "--test", "python3 -m unittest discover")
    issue("intent", "append", "--type", "decision", "--text", "Sort by code.")
    issue("intent", "append", "--type", "decision", "--text", "Sort by label.", "--supersedes", "I1")
    issue("intent", "append", "--type", "spec", "--pending", "--text", "Use the label on receipts too.")
    git(project, "add", ".factory")
    git(project, "commit", "-qm", "Set the project rules")
    start = issue("begin", "labels", "--session", "reader", "--ask", "Fix the order of labels.", "--context")
    assert start["context"] == {"intent": issue("intent", "show"), "tests": issue("config", "get", "checks.test")["value"]}
    assert [e["id"] for e in start["context"]["intent"]["active"]] == ["I2"]
    assert [e["id"] for e in start["context"]["intent"]["pending"]] == ["I3"]
    assert start["context"]["tests"] == ["python3 -m unittest discover"]
    assert "context" not in issue("begin", "labels", "--session", "reader")
    issue("intent", "append", "--type", "decision", "--text", "Public copy. " * 400)
    again = issue("begin", "labels", "--session", "reader", "--context")
    assert "intent" not in again["context"]
    assert again["context"]["tests"] == start["context"]["tests"]


def test_begin_context_distinguishes_no_decisions_from_unavailable_intent(cli, project):
    from test_queue_revision import ok

    ok(project, cli, "setup", "--portable", "--commit")
    start = ok(project, cli, "begin", "export", "--session", "reader", "--ask", "Add a ledger export.", "--context")
    assert start["phase"] == "plan"
    assert start["context"]["intent"] == {"version": 0, "active": [], "pending": []}
    assert start["context"]["tests"] == ok(project, cli, "config", "get", "checks.test")["value"]


def test_an_incomplete_context_leaves_the_original_lookups_available(monkeypatch, project):
    from conftest import PLUGIN
    from factory_cli.common import Context, FactoryError

    ctx = Context(project, PLUGIN)

    def unavailable(_):
        raise FactoryError("read_failed", "No snapshot")

    monkeypatch.setattr(intent, "current_view", unavailable)
    assert begin._guidance(ctx, {"checks": {"test": ["a" * 2500]}})["context"] == {}
    assert begin._guidance(ctx, {"checks": {"test": ["run"]}})["context"] == {"tests": ["run"]}
    monkeypatch.setattr(begin.config, "unknown_keys", unavailable)
    assert begin._guidance(ctx, {"checks": {"test": ["run"]}})["context"] == {}


def test_resume_context_keeps_job_results_and_outstanding_work(cli, project):
    from test_first_run import set_up

    set_up(cli, project)

    def run(*args):
        code, data, out = cli(project, *args, "--session", "owner")
        assert code == 0, out
        return data

    first = run("begin", "totals", "--ask", "Compute totals.", "--lane", "fast", "--context")
    assert "jobs" not in first["context"]
    for name, exit_code in (("collect", 7), ("validate", 0), ("export", None)):
        args = ("run", "job", "totals", "--job", name, "--state")
        run(*args, "started")
        if exit_code is not None:
            run(*args, "failed" if exit_code else "finished", "--exit-code", str(exit_code))
    run("run", "release", "totals")
    assert "context" not in run("begin", "totals")
    resumed = run("begin", "totals", "--context")
    assert resumed["phase"] == first["phase"]
    note = resumed["context"]["jobs"]
    assert "export" in note and "unknown" in note
    assert "collect (exit 7)" in note and "validate finished (exit 0)" in note


def test_begin_context_points_to_unreviewed_handoff_privately(cli, project):
    import json
    from test_assignment import BRIEF, SESSION, record
    from test_first_run import set_up

    set_up(cli, project)
    folder = project / "sstack-handoffs"
    folder.mkdir()
    path = folder / "trip.json"
    shared = dict(schema=1, ticket="trip", revision="a" * 40, brief=BRIEF)
    path.write_text(json.dumps(shared))
    args = ("begin", "trip", *SESSION)
    code, result, _ = cli(project, *args, "--context", "--lane", "fast", "--ask", "Check a booking")
    assert code == 0 and result["created_run"] and not result["approval_required"], result
    notice = result["context"]["handoff"]
    assert "portable.brief.questions" in notice and "portable.brief.jobs" in notice and "sstack assignment trip" in notice
    assert "daily" not in json.dumps(result) and "Publish monthly?" not in json.dumps(result)
    assert "context" not in cli(project, *args)[1]
    assert cli(project, *args, "--context")[1]["context"]["handoff"] == notice
    assert record(cli, project)[0] == 0
    assert "handoff" not in cli(project, *args, "--context")[1]["context"]
    path.write_text(json.dumps(dict(shared, brief=dict(BRIEF, questions=["New question?"]))))
    assert cli(project, *args, "--context")[1]["context"]["handoff"] == notice
