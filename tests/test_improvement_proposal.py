"""Only a reviewed, scoped proposal can change the project's active advice."""

import argparse
import json

import pytest

from conftest import PLUGIN, git
from factory_cli import improve, improvement_proposal as proposal, intent, runs
from factory_cli.common import Context, FactoryError
from test_improve import _verdict, alias, snapshot


@pytest.fixture
def body():
    trial = json.loads((PLUGIN / "skills/improve/references/named.json").read_text())
    trial["sources"] = ["first", "second"]
    return {"check": "test", "scope": "workflow", "reason": "Two exports lost existing columns.",
            "lesson": "Compare the old export before adding columns.", "trial": trial}


@pytest.fixture
def history(monkeypatch, project):
    records = [{"ticket": ticket, "history": [_verdict(verdict, ("test", verdict))]}
               for ticket, verdict in (("first", "fail"), ("second", "fail"), ("baseline", "pass"))]
    monkeypatch.setattr(runs, "list_runs", lambda _: records)
    return Context(project, PLUGIN), records


def call(monkeypatch, ctx, data, *, approve=None, revoke=None, session=None):
    monkeypatch.setattr(proposal, "given", lambda: data if isinstance(data, str) else json.dumps(data))
    args = argparse.Namespace(propose=approve is None and revoke is None, approve=approve, revoke=revoke,
                              if_effect=None, session=session)
    return proposal.command(args, ctx)


def test_real_preview_approval_retry_and_rollback(cli, project, tmp_path, body):
    def ok(*args):
        code, data, _ = cli(project, *args)
        assert code == 0, data

    ok("setup")
    ok("setup", "--commit")
    for ticket, verdict in (("first", "fail"), ("second", "fail"), ("baseline", "pass")):
        path = tmp_path / "results.json"
        path.write_text(json.dumps(_verdict(verdict, ("test", verdict))["detail"]["evidence"]))
        ok("run", "create", ticket, "--branch", "feat/" + ticket, "--base-sha", git(project, "rev-parse", "HEAD"))
        ok("run", "claim", ticket, "--session", "writer")
        for phase in ("plan", "build", "verify"):
            ok("run", "advance", ticket, phase, "--session", "writer")
        ok("run", "verdict", ticket, "--session", "writer", "--verdict", verdict, "--evidence-file", str(path))
        ok("run", "release", ticket, "--session", "writer")
    before = snapshot(project)
    code, preview, raw = alias(project, "improve", "--propose", stdin=json.dumps(body))
    assert code == 0 and preview["read_only"] and "private" not in raw and str(project) not in raw
    assert "high-risk plans may need fresh approval" in preview["impact"]
    assert preview["change"] == {"source": "developer", "type": "lesson", "text": "[workflow/test] " + body["lesson"]}
    assert preview["trial"]["decision"] == "review" and preview["trial"]["gain"] == 75
    assert preview["evidence"]["comparison"] == "baseline" and preview["reason"] == body["reason"]
    assert preview["rollback"] == "sstack improve --revoke " + preview["digest"] and before == snapshot(project)
    approval = ("improve", "--approve", preview["digest"])
    ctx = Context(project, PLUGIN)
    for changed in (True, False):
        code, result, _ = alias(project, *approval, stdin=json.dumps(body, sort_keys=True))
        assert code == 0 and result["changed"] is changed and result["id"] == "I1"
        assert proposal.active(ctx, "workflow") == [{"id": "I1", "check": "test", "lesson": body["lesson"]}]
        assert not proposal.active(ctx, "improve")
    assert intent.version(ctx) == 1 and "private" not in intent.log_path(ctx).read_text()
    code, begin, _ = alias(project, "begin", "third", "--session", "writer", "--ask", "Adjust the export", "--lane", "fast")
    assert code == 0 and begin["workflow_advice"] == proposal.active(ctx, "workflow"), begin
    assert alias(project, *preview["rollback"].split()[1:])[1]["revoked"] == "I1"
    assert not proposal.active(ctx, "workflow")
    assert alias(project, *approval, stdin=json.dumps(body))[1]["error"]["code"] == "stale_proposal"
    assert intent.version(ctx) == 2


def test_improve_scope_can_promote_a_lower_ranked_eligible_check(monkeypatch, body, history):
    ctx, records = history
    for row in records:
        verdict = row["history"][0]["detail"]["verdict"]
        row["history"] = [_verdict(verdict, *((name, verdict) for name in ("a", "b", "c", "test")))]
    body["scope"] = "improve"
    assert "test" not in [item["check"] for item in improve.report(ctx, brief=True)["recommendations"]]
    first = call(monkeypatch, ctx, body)
    records.reverse()
    assert first == call(monkeypatch, ctx, body)
    call(monkeypatch, ctx, body, approve=first["digest"])
    assert proposal.active(ctx, "improve") == [{"id": "I1", "check": "test", "lesson": body["lesson"]}]
    assert not proposal.active(ctx, "workflow")
    lead = improve.report(ctx, brief=True)["recommendations"][0]
    assert lead["check"] == "test" and lead["advice"] == proposal.active(ctx, "improve")[0]
    assert "advice" not in improve.report(ctx, brief=True)["recommendations"][1]
    with pytest.raises(FactoryError, match="already active"):
        call(monkeypatch, ctx, body)
    call(monkeypatch, ctx, None, revoke=first["digest"])
    assert improve.report(ctx, brief=True)["recommendations"][0]["check"] == "a"


def test_review_predicts_which_older_investigation_returns(cli, monkeypatch, body, history):
    ctx, _ = history
    intent.append(ctx, "lesson", "[improve/test] Ordinary text.")
    for scope, text in (("improve", "First."), ("workflow", "Keep this."), ("improve", "Second.")):
        change = {**body, "scope": scope, "lesson": text}
        digest = call(monkeypatch, ctx, change)["digest"]
        call(monkeypatch, ctx, change, approve=digest)
    before = snapshot(ctx.project)
    code, data, _ = cli(ctx.project, "improve", "--review", env={"FACTORY_UNATTENDED": "1"})
    assert code == 0 and data["read_only"] and "high-risk" in data["impact"]
    assert snapshot(ctx.project) == before
    first, workflow, current = data["lessons"]
    assert not first["eligible"] and first["resurfaces"] is None
    assert workflow["eligible"] and workflow["resurfaces"] is None
    assert current["eligible"] and current["rollback"] == "sstack improve --revoke " + digest
    assert current["resurfaces"] == {"id": "I2", "check": "test", "lesson": "First."}
    assert improve.report(ctx, brief=True)["recommendations"][0]["advice"]["lesson"] == "Second."
    call(monkeypatch, ctx, None, revoke=digest)
    assert improve.report(ctx, brief=True)["recommendations"][0]["advice"] == current["resurfaces"]
    assert [r["id"] for r in proposal.review(ctx)["lessons"]] == ["I2", "I3"]


def _approve_lesson(monkeypatch, ctx, data):
    digest = call(monkeypatch, ctx, data)["digest"]
    call(monkeypatch, ctx, data, approve=digest)
    return digest


@pytest.mark.parametrize("change", ["unchanged", "note", "new_lesson"])
def test_withdrawal_effect_checks_which_lesson_returns(cli, monkeypatch, body, history, change):
    ctx, _ = history
    assert cli(ctx.project, "setup", "--portable", "--commit")[0] == 0
    for column in "ABCD":
        digest = _approve_lesson(monkeypatch, ctx, {**body, "lesson": f"Check column {column}."})
    printed = cli(ctx.project, "improve", "--review")[1]["lessons"][-1]
    assert printed["resurfaces"]["id"] == "I1"
    command = printed["guarded_rollback"].split()[1:]
    assert command == ["improve", "--revoke", digest, "--if-effect", printed["effect"]]
    if change == "note":
        intent.append(ctx, "note", "Sample files use CSV.")
    if change == "new_lesson":
        _approve_lesson(monkeypatch, ctx, {**body, "lesson": "Check column E."})
        current = proposal.review(ctx)["lessons"][3]
        assert current["resurfaces"]["id"] == "I2" and current["rollback"] == printed["rollback"]
        before = snapshot(ctx.project)
        code, data, _ = cli(ctx.project, *command)
        assert code == 1 and data["error"]["code"] == "stale_proposal"
        assert "improve --review" in data["error"]["message"] and snapshot(ctx.project) == before
        command = current["guarded_rollback"].split()[1:]
    assert cli(ctx.project, *command)[1]["revoked"] == "I4"
    code, begun, _ = cli(ctx.project, "begin", "export", "--session", "writer", "--ask", "Check headings", "--lane", "fast")
    expected = ["I2", "I3", "I5"] if change == "new_lesson" else ["I1", "I2", "I3"]
    assert code == 0 and [row["id"] for row in begun["workflow_advice"]] == expected


def test_withdrawal_effect_requires_revoke(cli, project):
    code, data, _ = cli(project, "improve", "--review", "--if-effect", "a")
    assert code == 1 and data["error"]["code"] == "usage" and not (project / ".factory").exists()


def test_withdrawal_effect_binds_target_and_eligibility_without_a_return(cli, monkeypatch, body, history):
    ctx, _ = history
    first = _approve_lesson(monkeypatch, ctx, body)
    row, = proposal.review(ctx)["lessons"]
    assert row["eligible"] and row["resurfaces"] is None
    second = _approve_lesson(monkeypatch, ctx, {**body, "lesson": "Keep headings."})
    before = snapshot(ctx.project)
    assert cli(ctx.project, "improve", "--revoke", second, "--if-effect", row["effect"])[1]["error"]["code"] == "stale_proposal"
    assert snapshot(ctx.project) == before
    for text in ("Count columns.", "Check row order."):
        _approve_lesson(monkeypatch, ctx, {**body, "lesson": text})
    current = proposal.review(ctx)["lessons"][0]
    assert not current["eligible"] and current["resurfaces"] is None
    before = snapshot(ctx.project)
    code, data, _ = cli(ctx.project, "improve", "--revoke", first, "--if-effect", row["effect"])
    assert code == 1 and data["error"]["code"] == "stale_proposal" and snapshot(ctx.project) == before


def test_withdrawal_effect_follows_approval_identity_across_local_ids(monkeypatch, body, history):
    ctx, _ = history
    for column in "ABCD":
        _approve_lesson(monkeypatch, ctx, {**body, "lesson": f"Check column {column}."})
    original = proposal.review(ctx)["lessons"][-1]
    rows = intent.read_entries(ctx)
    for i, entry in enumerate(rows, 10):
        entry["id"] = f"I{i}"
    monkeypatch.setattr(intent, "read_entries", lambda _: rows)
    moved = proposal.review(ctx)["lessons"][-1]
    assert moved["resurfaces"]["id"] == "I10" and moved["effect"] == original["effect"]
    # Another approval can carry exactly the same text at the same local ID.
    meta = rows[0]["adaptation"]
    meta["basis"] = "e" * 64
    meta["digest"] = proposal._binding(meta, rows[0]["text"])
    changed = proposal.review(ctx)["lessons"][-1]
    assert changed["resurfaces"] == moved["resurfaces"] and changed["effect"] != moved["effect"]


def test_review_keeps_undated_approvals_without_guessing_from_run_history(monkeypatch, body, history):
    ctx, _ = history
    digest = call(monkeypatch, ctx, body)["digest"]
    call(monkeypatch, ctx, body, approve=digest)
    entry, = intent.read_entries(ctx)
    monkeypatch.setattr(runs, "list_runs", lambda _: pytest.fail("review read run history"))
    entry.pop("at")
    monkeypatch.setattr(intent, "read_entries", lambda _: [entry])
    assert proposal.review(ctx)["lessons"][0]["approved_at"] is None
    for bad in ("unknown", "2026-02-30T00:00:00Z", {}):
        entry["at"] = bad
        row, = proposal.review(ctx)["lessons"]
        assert row["approved_at"] is None and row["rollback"].endswith(digest)


def test_review_never_needs_a_run_or_a_write_mode(cli, history, monkeypatch):
    ctx, _ = history
    monkeypatch.setattr(runs, "list_runs", lambda _: pytest.fail("review read run history"))
    before = snapshot(ctx.project)
    assert proposal.review(ctx)["lessons"] == []
    for args in (("--brief",), ("--propose",), ("--revoke", "wrong"), ("--check", "x"), ("--ticket", "x")):
        assert cli(ctx.project, "improve", "--review", *args)[0] != 0
    assert snapshot(ctx.project) == before


def test_changed_inputs_evidence_or_intent_need_new_review(monkeypatch, body, history):
    ctx, records = history
    digest = call(monkeypatch, ctx, body)["digest"]
    with pytest.raises(FactoryError, match="proposal, evidence or project changed"):
        call(monkeypatch, Context(ctx.project.parent / "other", PLUGIN), body, approve=digest)
    for changed in ({"reason": "Another reason."}, {"scope": "improve"}, {"lesson": "Other advice."},
                    {"trial": {**body["trial"], "minimum_gain": 61}}):
        with pytest.raises(FactoryError, match="proposal, evidence or project changed"):
            call(monkeypatch, ctx, {**body, **changed}, approve=digest)
    for row in records:
        row["history"][0]["detail"]["evidence"][0]["command"] = "changed"
    with pytest.raises(FactoryError, match="proposal, evidence or project changed"):
        call(monkeypatch, ctx, body, approve=digest)
    assert not ctx.state.exists()
    digest = call(monkeypatch, ctx, body)["digest"]
    intent.append(ctx, "preference", "Preserve the old format.")
    with pytest.raises(FactoryError, match="proposal, evidence or project changed"):
        call(monkeypatch, ctx, body, approve=digest)
    with pytest.raises(FactoryError, match="intent changed"):
        intent.append(ctx, "lesson", "Stale writer", expected_entries=[])
    assert intent.version(ctx) == 1


def test_bogus_or_tampered_lessons_do_not_activate(monkeypatch, body, history):
    ctx, _ = history
    text = call(monkeypatch, ctx, body)["change"]["text"]
    intent.append(ctx, "lesson", text)
    assert not proposal.active(ctx, "workflow")
    with pytest.raises(FactoryError, match="active improvement"):
        call(monkeypatch, ctx, None, revoke="I1")
    digest = call(monkeypatch, ctx, body)["digest"]
    call(monkeypatch, ctx, body, approve=digest)
    entries = intent.read_entries(ctx)
    entries[-1]["text"] += " Edited."
    monkeypatch.setattr(intent, "read_entries", lambda _: entries)
    assert not proposal.active(ctx, "workflow")


def test_trial_must_preserve_outcomes_and_hold_out_comparison(monkeypatch, body, history):
    ctx, records = history
    trial = body["trial"]
    case = trial["cases"][0]
    for invalid in ({"sources": ["first", "bogus"]}, {"minimum_gain": 1000},
                    {"cases": [{**case, "id": "baseline"}, *trial["cases"][1:]]},
                    {"cases": [{**case, "after": {**case["after"], "completed": ["new-rule"]}}, *trial["cases"][1:]]}):
        with pytest.raises(FactoryError) as err:
            call(monkeypatch, ctx, {**body, "trial": {**trial, **invalid}})
        assert err.value.code == "invalid_proposal"
    records.pop()
    with pytest.raises(FactoryError, match="comparable pass"):
        call(monkeypatch, ctx, body)
    assert not ctx.state.exists()


def test_unattended_can_preview_only(cli, monkeypatch, body, history):
    ctx, _ = history
    assert cli(ctx.project, "autopilot", "mark", env={"CLAUDE_CODE_SESSION_ID": "bot"})[0] == 0
    preview = call(monkeypatch, ctx, body, session="bot")
    before = snapshot(ctx.project)
    for mode in ({"approve": preview["digest"]}, {"revoke": "I1"}):
        with pytest.raises(FactoryError, match="attended session"):
            call(monkeypatch, ctx, body, session="bot", **mode)
    for env, session in (({"CLAUDE_CODE_SESSION_ID": "bot"}, "other"), ({"FACTORY_UNATTENDED": "1"}, "other"), ({}, "bot")):
        for mode in (("--approve", preview["digest"]), ("--revoke", "I1")):
            code, data, _ = cli(ctx.project, "improve", *mode, "--session", session, env=env, stdin=json.dumps(body))
            assert code == 1 and data["error"]["code"] == "attended_only"
    assert before == snapshot(ctx.project)


def test_ordinary_intent_cannot_revoke_an_approval(cli, monkeypatch, body, history):
    ctx, _ = history
    digest = call(monkeypatch, ctx, body)["digest"]
    call(monkeypatch, ctx, body, approve=digest)
    change = ("intent", "append", "--type", "note", "--supersedes", "I1", "--text", "Retire this")
    before = snapshot(ctx.project)
    for env in ({}, {"FACTORY_UNATTENDED": "1"}):
        code, data, _ = cli(ctx.project, *change, env=env)
        assert code == 1 and data["error"]["code"] == "protected_adaptation"
        message = data["error"]["message"]
        assert "sstack improve --review" in message and "guarded_rollback" in message
        assert digest in message and "--revoke" not in message and snapshot(ctx.project) == before
    assert cli(ctx.project, *change, "--pending")[0] == 0
    assert proposal.active(ctx, "workflow")[0]["id"] == "I1"
    assert cli(ctx.project, "improve", "--revoke", "I1")[1]["error"]["code"] == "invalid_proposal"
    assert cli(ctx.project, "improve", "--revoke", digest)[1]["revoked"] == "I1"
    assert not proposal.active(ctx, "workflow")


def test_host_mark_alone_guards_approval_and_revocation(cli, project):
    assert cli(project, "autopilot", "mark", env={"CLAUDE_CODE_SESSION_ID": "bot"})[0] == 0

    def guarded(command, host="bot"):
        event = {"tool_name": "Bash", "session_id": host, "tool_input": {"command": command}}
        code, data, _ = cli(project, "guard", stdin=json.dumps(event))
        assert code == 0
        return data and data["hookSpecificOutput"]["permissionDecision"] == "deny"

    assert guarded("factory improve --approve DIGEST --session other")
    assert guarded("sstack improve --revoke=I1")
    assert guarded("python3 plugins/factory/bin/sstack --project . improve --approve=DIGEST")
    assert not guarded("printf '%s' improve --revoke")
    assert not guarded("factory improve --propose")
    assert not guarded("sstack improve --brief")
    assert not guarded("factory improve --approve DIGEST", host="attended")


@pytest.mark.parametrize("args", [("--a", "DIGEST"), ("--rev", "I1"),
                                  ("--revoke", "I1", "--session", "bot", "--session", "other"),
                                  ("--revoke", "one", "--if-effect", "a", "--if-effect", "b"),
                                  ("--revoke", "one", "--if-effect", ""),
                                  ("--approve", "one", "--approve", "two")])
def test_decision_flags_must_be_unambiguous(cli, project, args):
    code, data, _ = cli(project, "improve", *args)
    assert code == 2 and data["error"]["code"] == "usage"


@pytest.mark.parametrize("bad", ["{}", "{", '{"scope":"improve","scope":"workflow"}', {"lesson": "one\ntwo"},
                                 {"scope": "settings"}, {"patch": "change files"}, {"reason": " "}])
def test_input_restricted_to_a_single_advisory_change(monkeypatch, history, body, bad):
    ctx, _ = history
    with pytest.raises(FactoryError):
        call(monkeypatch, ctx, bad if isinstance(bad, str) else {**body, **bad})
    assert not ctx.state.exists()


def test_carried_identical_lessons_revoke_only_the_reviewed_digest(monkeypatch, body, history):
    ctx, _ = history
    git(ctx.project, "switch", "-qc", "other")
    monkeypatch.setenv("FACTORY_NOW", "2026-02-01T09:00:00Z")
    first = call(monkeypatch, ctx, body)["digest"]
    call(monkeypatch, ctx, body, approve=first)
    git(ctx.project, "add", ".factory/intent")
    git(ctx.project, "commit", "-qm", "Store the other branch's approval")
    git(ctx.project, "switch", "-q", "main")
    monkeypatch.setenv("FACTORY_NOW", "2026-02-02T09:00:00Z")
    second = {**body, "reason": "A second review of the same lesson."}
    digest = call(monkeypatch, ctx, second)["digest"]
    assert digest != first
    assert call(monkeypatch, ctx, second, approve=digest)["id"] == "I1"
    monkeypatch.setenv("FACTORY_NOW", "2026-02-03T09:00:00Z")
    with intent.carried(ctx, "other"):
        git(ctx.project, "switch", "-q", "other")
    entries = intent.read_entries(ctx)
    assert [(e["id"], e["adaptation"]["digest"]) for e in entries] == [("I1", first), ("I2", digest)]
    assert [(row["id"], row["approved_at"]) for row in proposal.review(ctx)["lessons"]] == [
        ("I1", "2026-02-01T09:00:00Z"), ("I2", "2026-02-02T09:00:00Z")]
    with pytest.raises(FactoryError, match="approval " + digest):
        intent.append(ctx, "note", "Retire", supersedes=["I2"], expected_entries=entries)
    with pytest.raises(FactoryError, match="digest"):
        intent.append(ctx, "note", "Wrong ID", supersedes=["I1"], expected_entries=entries, revokes=digest)
    assert call(monkeypatch, ctx, None, revoke=digest)["revoked"] == "I2"
    log = intent.read_entries(ctx)
    assert log[-1]["revokes"] == digest and log[-1]["supersedes"] == ["I2"]
    assert [e["id"] for e in proposal.active(ctx, "workflow")] == ["I1"]


def test_withdrawal_crosses_a_branch_missing_its_target(monkeypatch, body, history):
    ctx, _ = history
    digest = call(monkeypatch, ctx, body)["digest"]
    call(monkeypatch, ctx, body, approve=digest)
    call(monkeypatch, ctx, None, revoke=digest)
    renewed = call(monkeypatch, ctx, body)["digest"]
    call(monkeypatch, ctx, body, approve=renewed)
    old, revoked, new = intent.read_entries(ctx)
    middle = [{**new, "id": "I1"}, {"id": "I2", "text": old["text"]}]
    carried, = intent._moved([old], [old, revoked], middle)
    assert carried["revokes"] == digest and carried["supersedes"] == [] and "replaces" not in carried
    assert proposal._withdrawals([*middle, carried]) == {digest}
    assert intent._moved([], [old], [*middle, carried]) == []
    target = [*middle, {**old, "id": "I3"}]
    found, = intent._moved(middle, [*middle, carried], target)
    assert proposal._withdrawals([*target, found]) == {digest}
    assert found["supersedes"] == ["I3"]
    assert [e["id"] for e in intent.current([*target, found])[0]] == ["I1", "I2", "I4"]


def test_ordinary_replacement_never_matches_approved_words(monkeypatch, body, history):
    ctx, _ = history
    digest = call(monkeypatch, ctx, body)["digest"]
    call(monkeypatch, ctx, body, approve=digest)
    approved, = intent.read_entries(ctx)
    ordinary = {"id": "I1", "text": approved["text"]}
    replacement = {"id": "I2", "text": "Changed", "supersedes": ["I1"]}
    note, = intent._moved([ordinary], [ordinary, replacement], [approved])
    assert not note["supersedes"]
    carried, = intent._moved([approved], [approved, note], [ordinary])
    assert carried["supersedes"] == ["I1"]
    assert intent._moved([], [ordinary], [approved])[0]["id"] == "I2"


@pytest.mark.skipif(intent.fcntl is None, reason="requires POSIX file locking")
def test_adaptation_decisions_wait_for_the_merge_lock(monkeypatch, body, history):
    ctx, _ = history
    digest = call(monkeypatch, ctx, body)["digest"]
    with intent.rule_lock(ctx), pytest.raises(FactoryError) as refused:
        call(monkeypatch, ctx, body, approve=digest)
    assert refused.value.code == "principles_busy" and intent.version(ctx) == 0
    call(monkeypatch, ctx, body, approve=digest)
    with intent.rule_lock(ctx), pytest.raises(FactoryError) as refused:
        call(monkeypatch, ctx, None, revoke=digest)
    assert refused.value.code == "principles_busy" and intent.version(ctx) == 1


@pytest.mark.parametrize("bad", [{"adaptation": None}, {"adaptation": {}}, {"adaptation": {"digest": []}}, {"revokes": []}])
def test_malformed_identity_refused_before_carry_or_append(monkeypatch, history, bad):
    ctx, _ = history
    git(ctx.project, "branch", "other")
    before = snapshot(ctx.project)
    row = json.dumps({"id": "I1", "text": "Lesson", **bad})
    monkeypatch.setattr(intent, "_committed", lambda ctx, ref="HEAD": "" if ref == "HEAD" else row)
    with pytest.raises(FactoryError) as refused, intent.carried(ctx, "other"):
        pytest.fail("Switch attempted with malformed approval identity")
    assert refused.value.code == "corrupt_json" and snapshot(ctx.project) == before
    with pytest.raises(FactoryError) as refused:
        intent._moved([], [json.loads(row)], [])
    assert refused.value.code == "corrupt_json"


def _incident(ticket, result, commands):
    event = _verdict(result, ("lint", result))
    event["detail"]["evidence"].extend(
        {"check": "test", "command": cmd, "result": result} for cmd in commands
    )
    return {"ticket": ticket, "history": [event]}


def test_investigation_priority_matches_the_focused_commands(monkeypatch, body, history):
    ctx, records = history
    old = ["internal-a", "internal-b"]
    records[:] = [_incident(t, result, old) for t, result in
                  (("first", "fail"), ("second", "fail"), ("baseline", "pass"))]
    data = {**body, "scope": "improve"}
    preview = call(monkeypatch, ctx, data)
    digest = preview["digest"]
    call(monkeypatch, ctx, data, approve=digest)
    assert "internal-" not in json.dumps(preview) + intent.log_path(ctx).read_text()

    def leads(**kwargs):
        return improve.report(ctx, brief=True, **kwargs)["recommendations"]

    for commands, matches in ((["internal-b", "internal-a"], True), (["internal-z"], False),
                              (old[:1], False), (old + ["internal-c"], False), ([""], False)):
        records[3:] = [_incident(t, result, commands) for t, result in
                       (("a-fault", "fail"), ("a-peer", "fail"), ("a-pass", "pass"))]
        for result in (leads(ticket="a-fault"), leads()):
            assert result[0]["check"] == ("test" if matches else "lint")
            assert ("advice" in next(row for row in result if row["check"] == "test")) is matches
            assert "internal-" not in json.dumps(result)
        assert ("advice" in leads(ticket="a-fault", check="test")[0]) is matches
        hint = improve.on_failure(ctx, "a-fault", records[3]["history"][0]["detail"]["evidence"])
        assert hint["check"] == ("test" if matches else "lint")
        assert leads(ticket="first")[0]["advice"]["lesson"] == body["lesson"]
    call(monkeypatch, ctx, None, revoke=digest)
    assert leads(ticket="first")[0]["check"] == "lint"


def test_mixed_pair_cannot_lend_its_approved_command_to_another_failure(monkeypatch, body, history):
    ctx, records = history
    data = {**body, "scope": "improve"}
    digest = call(monkeypatch, ctx, data)["digest"]
    call(monkeypatch, ctx, data, approve=digest)
    records.extend([_incident("new", "fail", ["other"]), _incident("both", "pass", ["private command", "other"])])
    lead, = improve.report(ctx, brief=True, ticket="new", check="test")["recommendations"]
    assert lead["evidence"]["examples"] == ["new", "first"]
    assert lead["evidence"]["comparison"] == "both"
    assert "advice" not in lead


def test_review_does_not_offer_unbound_investigation_priority(monkeypatch, body, history):
    ctx, _ = history
    basis = "a" * 64
    text = "[improve/test] Legacy advice"
    old = proposal._digest([basis, "improve", "test", text])
    legacy = {"basis": basis, "scope": "improve", "check": "test", "digest": old}
    intent.append(ctx, "lesson", text, adaptation=legacy)
    row, = proposal.review(ctx)["lessons"]
    assert not row["eligible"] and row["rollback"].endswith(old)
    assert "advice" not in improve.report(ctx, brief=True)["recommendations"][0]
    data = {**body, "scope": "improve"}
    digest = call(monkeypatch, ctx, data)["digest"]
    call(monkeypatch, ctx, data, approve=digest)
    assert proposal.review(ctx)["lessons"][-1]["resurfaces"] is None
    call(monkeypatch, ctx, None, revoke=digest)
    assert not proposal.review(ctx)["lessons"][0]["eligible"]
    assert call(monkeypatch, ctx, None, revoke=old)["revoked"] == "I1"


def test_priority_does_not_fall_back_until_the_newer_lesson_is_withdrawn(monkeypatch, body, history):
    ctx, records = history
    for cmd in ("left", "right"):
        records[:] = [_incident(t, v, [cmd]) for t, v in (("first", "fail"), ("second", "fail"), ("baseline", "pass"))]
        data = {**body, "scope": "improve", "lesson": f"Inspect {cmd}."}
        digest = call(monkeypatch, ctx, data)["digest"]
        call(monkeypatch, ctx, data, approve=digest)
    records[:] = [_incident(t, v, ["left"]) for t, v in (("one", "fail"), ("two", "fail"), ("three", "pass"))]
    assert improve.report(ctx, brief=True)["recommendations"][0]["check"] == "lint"
    call(monkeypatch, ctx, None, revoke=digest)
    assert improve.report(ctx, brief=True)["recommendations"][0]["advice"]["lesson"] == "Inspect left."


def test_command_binding_is_part_of_the_reviewed_change(monkeypatch, body, history):
    ctx, _ = history
    data = {**body, "scope": "improve"}
    digest = call(monkeypatch, ctx, data)["digest"]
    call(monkeypatch, ctx, data, approve=digest)
    entries = intent.read_entries(ctx)
    meta = entries[0]["adaptation"]
    monkeypatch.setattr(intent, "read_entries", lambda _: entries)
    for altered in ("c" * 64, [], None):
        meta["command_set"] = altered
        assert not proposal.active(ctx, "improve")
    del meta["command_set"]
    assert not proposal.active(ctx, "improve")


def test_investigation_scope_survives_return_to_an_older_branch(cli, monkeypatch, body, history):
    ctx, records = history
    assert cli(ctx.project, "setup", "--portable", "--commit")[0] == 0
    git(ctx.project, "branch", "prior")
    data = {**body, "scope": "improve"}
    digest = call(monkeypatch, ctx, data)["digest"]
    call(monkeypatch, ctx, data, approve=digest)
    git(ctx.project, "add", ".factory/intent")
    git(ctx.project, "commit", "-qm", "Keep the reviewed investigation")
    with intent.carried(ctx, "prior"):
        git(ctx.project, "switch", "-q", "prior")
    assert improve.report(ctx, brief=True)["recommendations"][0]["advice"]["lesson"] == body["lesson"]
    records[:] = [_incident(t, v, ["other"]) for t, v in (("one", "fail"), ("two", "fail"), ("three", "pass"))]
    assert improve.report(ctx, brief=True)["recommendations"][0]["check"] == "lint"
    assert call(monkeypatch, ctx, None, revoke=digest)["revoked"] == "I1"


def test_local_target_withdrew_an_older_approval(monkeypatch, body, history, tmp_path):
    ctx, _ = history
    old = call(monkeypatch, ctx, body)["digest"]
    call(monkeypatch, ctx, body, approve=old)
    git(ctx.project, "add", ".factory/intent")
    git(ctx.project, "commit", "-qm", "Record lesson")
    git(ctx.project, "branch", "older")
    call(monkeypatch, ctx, None, revoke=old)
    intent.append(ctx, "note", "Private target detail")
    git(ctx.project, "commit", "-qam", "Withdraw lesson")

    clone = tmp_path / "copy"
    git(tmp_path, "clone", "--quiet", "--no-hardlinks", str(ctx.project), str(clone))
    git(clone, "switch", "-q", "older")
    other = Context(clone, PLUGIN)
    initial = snapshot(clone)
    local = proposal.active(other, "workflow")
    result = proposal.review(other)
    row, = result["lessons"]
    assert result["read_only"] and row["eligible"] and row["rollback"].endswith(old)
    assert "withdrawal" in row["notice"] and "Private target" not in str(result)
    assert snapshot(clone) == initial and local == proposal.active(other, "workflow")

    git(clone, "branch", "dev", "HEAD")
    assert "notice" not in proposal.review(other)["lessons"][0]


def test_only_consistent_approval_links_warn(monkeypatch, body, history):
    ctx, _ = history
    digest = call(monkeypatch, ctx, body)["digest"]
    call(monkeypatch, ctx, body, approve=digest)
    call(monkeypatch, ctx, None, revoke=digest)
    old, note = intent.read_entries(ctx)
    assert proposal._withdrawals([old, note]) == {digest}
    assert not proposal._withdrawals([{**old, "text": old["text"] + "!"}, {**note, "supersedes": []}])
    for fields in [{"status": "pending"}, {"source": "event"}, {"type": "preference"},
                   {"text": "An unrelated note"}, {"supersedes": []},
                   {"supersedes": ["I9"]}, {"supersedes": ["I1", "I1"]},
                   {"supersedes": ["I1", "I7"]}, {"revokes": "a" * 64}]:
        assert not proposal._withdrawals([old, {**note, **fields}]), fields


def test_target_failure_keeps_local_review_available(monkeypatch, body, history):
    ctx, _ = history

    def unexpected(*args):
        pytest.fail("no active approval to compare")

    monkeypatch.setattr(proposal, "local_branch_file", unexpected)
    assert proposal.review(ctx)["lessons"] == []
    digest = call(monkeypatch, ctx, body)["digest"]
    call(monkeypatch, ctx, body, approve=digest)
    tip = git(ctx.project, "rev-parse", "HEAD")
    entry = json.dumps(intent.read_entries(ctx)[0])
    for result in [None, (tip, entry.replace("I1", "")), (tip, "bad"), (tip, entry + "\n" + entry),
                   (tip, '{"id":"I1","id":"I2","text":"X"}')]:
        monkeypatch.setattr(proposal, "local_branch_file", lambda *args: result)
        row, = proposal.review(ctx)["lessons"]
        assert row["eligible"] and row["lesson"] == body["lesson"] and "notice" not in row
