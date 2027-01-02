"""Only synced assignments may follow a verified local run onto a new branch."""

import pytest

from conftest import PLUGIN, git
from factory_cli import queue
from factory_cli.common import Context, FactoryError
from test_first_run import change_and_finish, repository, set_up
from test_queue import ticket


@pytest.mark.parametrize("history", ["correction", "mixed", "reverted"])
def test_corrected_assignment_after_verified_work(cli, tmp_path, history):
    project = repository(tmp_path / "p", "main")
    set_up(cli, project)
    ticket(project, "t1", "Greeting", "Say hello.")
    source = ticket(project, "t2", "Bag size", "Pack four per bag.")
    imported = project / ".factory/tickets/t2/ticket.md"
    assert cli(project, "queue", "sync")[0] == 0
    git(project, "add", "backlog", ".factory/tickets")
    git(project, "commit", "-qm", "Initial assignments")
    assert cli(project, "begin", "t1", "--session", "s", "--lane", "fast")[0] == 0
    assert change_and_finish(cli, project)["phase"] == "done"
    verified = git(project, "rev-parse", "HEAD")

    if history in {"mixed", "reverted"}:
        app = project / "app.py"
        app.write_text(app.read_text() + "\ncapacity = 100\n")
        git(project, "add", "app.py")
        if history == "reverted":
            git(project, "commit", "-qm", "Unverified change")
            git(project, "revert", "--no-edit", "HEAD")

    ticket(project, "t2", "Bag size", "Pack six per bag.")
    assert cli(project, "queue", "sync")[0] == 0
    assert cli(project, "queue", "sync")[1]["items"] == []
    assert "> Pack six per bag." in imported.read_text()
    git(project, "add", source.relative_to(project).as_posix(), imported.relative_to(project).as_posix())
    git(project, "commit", "-qm", "Correct bag size")
    head = git(project, "rev-parse", "HEAD")
    if history == "reverted":
        assert git(project, "diff", "--name-only", verified, head, "--", "app.py") == ""

    code, result, _ = cli(project, "begin", "t2", "--session", "fresh", "--lane", "fast")
    if history == "correction":
        assert code == 0, result
        assert result["base_sha"] == head
        assert git(project, "branch", "--show-current") == "factory/t2"
    else:
        assert code == 1 and result["error"]["code"] == "queue_base", result
        assert git(project, "branch", "--show-current") == "factory/t1"
        assert git(project, "branch", "--list", "factory/t2") == ""
        assert not (project / ".factory/runs/t2.json").exists()
    assert git(project, "rev-parse", "HEAD") == head
    assert "> Pack six per bag." in imported.read_text()
    assert "Pack four per bag." not in imported.read_text()


@pytest.mark.parametrize("history", ["public", "local", "staged", "mixed", "old-parent", "executable",
                                     "ignored", "after", "after-mixed", "index-only", "separate", "batch"])
def test_new_assignment_after_verified_work(cli, tmp_path, history):
    project = repository(tmp_path / "desk", "main")
    set_up(cli, project)
    assert cli(project, "begin", "t1", "--session", "s", "--ask", "Fix greeting.", "--lane", "fast")[0] == 0
    assert change_and_finish(cli, project)["phase"] == "done"
    verified = git(project, "rev-parse", "HEAD")
    if history == "old-parent":
        git(project, "commit", "-q", "--allow-empty", "-m", "Another transaction")
    if history == "ignored":
        (project / ".git/info/exclude").write_text(".factory/tickets/bags/\n")
    if history == "separate":
        git(project, "switch", "-qc", "new-work")
    after = "after: [t1]\n" if history in ("after", "after-mixed", "separate") else ""
    ticket(project, "size", "Pack size", "Pack six units.", "id: bags\nreview: high\n" + after)
    if history == "batch":
        ticket(project, "post", "Postage", "Print the rate.", "id: rate\n")
        ticket(project, "map", "Depot map", "Draw the route.")
    assert cli(project, "queue", "sync")[0] == 0
    if history == "batch":
        git(project, "add", "-f", ".factory/tickets/rate/ticket.md")
    imported = ".factory/tickets/bags/ticket.md"
    original = (project / imported).read_bytes()
    git(project, "add", "backlog")
    if history == "public":
        git(project, "add", "-f", imported)
    if history in ("mixed", "after-mixed"):
        (project / "notes.md").write_text("Unrelated request")
        git(project, "add", "notes.md")
    if history == "executable":
        git(project, "update-index", "--chmod=+x", "backlog/size.md")
        (project / "backlog/size.md").chmod(0o755)
    git(project, "commit", "-qm", "Add the next assignment")
    head = git(project, "rev-parse", "HEAD")
    if history == "staged":
        git(project, "add", "-f", imported)
    if history == "index-only":
        app = project / "app.py"
        saved = app.read_bytes()
        app.write_bytes(saved + b"pending = True\n")
        git(project, "add", "app.py")
        app.write_bytes(saved)
        assert not git(project, "diff", "HEAD", "--", "app.py")
    index = git(project, "write-tree")
    branch = git(project, "branch", "--show-current")
    before = git(project, "status", "--porcelain", "-uall")
    if history in ("mixed", "index-only"):
        advice = cli(project, "status", "--work", "--ticket", "bags", "--session", "fresh")[1]
        assert advice["blocker"] == ("uncommitted" if history == "index-only" else "queue_base")
        assert advice["selection"]["ticket"] == "bags"
        assert "begin ID" not in advice["action"] and "app.py" not in advice["action"]
        assert git(project, "write-tree") == index
    code, result, _ = cli(project, "begin", "bags", "--session", "fresh", "--lane", "fast")
    if history in ("public", "local", "ignored", "after", "separate", "batch"):
        assert code == 0 and result["base_sha"] == head, result
        assert result["tier"] == "high" and result["phase"] == "plan" and result["approval_required"]
        assert git(project, "branch", "--show-current") == ("new-work" if history == "separate" else "factory/bags")
    else:
        assert code == 1, result
        if history == "index-only":
            assert result["error"]["code"] == "uncommitted"
        else:
            assert result["error"]["code"] == "queue_base" and verified[:12] in result["error"]["message"]
        assert not (project / ".factory/runs/bags.json").exists()
        assert not git(project, "branch", "--list", "factory/bags")
        assert git(project, "branch", "--show-current") == branch
    assert git(project, "write-tree") == index
    assert git(project, "rev-parse", "HEAD") == head
    if history == "batch":
        assert not any((project / f".factory/runs/{name}.json").exists() for name in ("rate", "map"))
    assert (project / imported).read_bytes() == original
    assert git(project, "status", "--porcelain", "-uall") == before


def test_a_direct_ask_does_not_take_another_runs_staged_edit(cli, tmp_path):
    project = repository(tmp_path / "counter", "main")
    set_up(cli, project)
    assert cli(project, "begin", "t1", "--session", "s", "--ask", "Fix greeting.", "--lane", "fast")[0] == 0
    assert change_and_finish(cli, project)["phase"] == "done"
    app = project / "app.py"
    original = app.read_bytes()
    app.write_bytes(original + b"another_change = 1\n")
    git(project, "add", "app.py")
    app.write_bytes(original)
    staged = git(project, "write-tree")
    start = ("begin", "rate", "--session", "next", "--ask", "Show the rate.")
    code, reply, _ = cli(project, *start)
    assert code == 1 and reply["error"]["code"] == "uncommitted"
    assert git(project, "write-tree") == staged and app.read_bytes() == original
    assert git(project, "branch", "--show-current") == "factory/t1"
    assert not (project / ".factory/tickets/rate").exists()
    assert not (project / ".factory/runs/rate.json").exists()
    git(project, "restore", "--staged", "app.py")
    assert cli(project, *start)[0] == 0


@pytest.mark.parametrize("case", ["held", "unsynced", "changed", "ambiguous", "dependent", "extra-edit", "missing",
                                  "executable", "mixed", "old-source", "committed-edit", "revised", "copy-only"])
def test_refuse_an_unconfirmed_sibling(project, cli, case):
    if case in ("old-source", "revised", "copy-only"):
        if case == "old-source":
            ticket(project, "post", "Postage", "Old rate.")
        else:
            ticket(project, "bags", "Bag capacity", "Pack six items per bag." if case == "copy-only" else "Old size.")
        git(project, "add", "backlog")
        git(project, "commit", "-qm", "Original request")
    base = git(project, "rev-parse", "HEAD")
    ticket(project, "bags", "Bag capacity", "Pack six items per bag.")
    fields = {"held": "labels: [decision]\n", "dependent": "after: [bags]\n"}
    source = ticket(project, "post", "Postage", "Print the rate.", fields.get(case, ""))
    assert cli(project, "queue", "sync")[0] == 0
    copy = project / ".factory/tickets/post/ticket.md"
    if case == "copy-only":
        git(project, "add", "-f", ".factory/tickets/bags/ticket.md")
    elif case == "unsynced":
        ticket(project, "other", "Map", "Print a map.")
    elif case == "changed":
        source.write_text(source.read_text() + "Use a different rate.\n")
    elif case == "ambiguous":
        ticket(project, "other", "Map", "Print a map.", "id: post\n")
    elif case in ("extra-edit", "committed-edit"):
        original = copy.read_bytes()
        copy.write_bytes(original + b"\n## Local notes\nA separate request.\n")
        git(project, "add", "-f", ".factory/tickets/post/ticket.md")
    elif case == "missing":
        copy.unlink()
    elif case == "executable":
        source.chmod(0o755)
    elif case == "mixed":
        (project / "hours.md").write_text("Closed on Sunday.\n")
        git(project, "add", "hours.md")
    git(project, "add", "backlog")
    git(project, "commit", "-qm", "New assignments")
    if case == "committed-edit":
        copy.write_bytes(original)
    head = git(project, "rev-parse", "HEAD")
    with pytest.raises(FactoryError) as exc:
        queue.corrected_base(Context(project, PLUGIN), "bags", base, head)
    assert exc.value.code == "queue_base" and base[:12] in exc.value.message


@pytest.mark.parametrize("mixed", [False, True])
def test_named_goal_prefers_a_ready_sibling_only_after_a_mixed_assignment(cli, tmp_path, mixed):
    from test_work_status import snapshot

    project = repository(tmp_path / "desk", "main")
    set_up(cli, project)
    ticket(project, "map", "Map", "Draw a private route.")
    ticket(project, "trip", "Trip", "Print departure details.", "after: [fare, map]\n")
    ticket(project, "solo", "Price", "Show the price.", "after: [fare]\n")
    ticket(project, "whole", "Journey", "Make the itinerary.", "after: [late]\n")
    ticket(project, "copy", "Copies", "Print the duplicate route.", "after: [fare, map]\n")
    ticket(project, "elsewhere", "Other", "Unrelated work.")
    git(project, "add", "backlog")
    git(project, "commit", "-qm", "Record the travel requests")
    assert cli(project, "queue", "sync")[0] == 0
    assert cli(project, "begin", "t1", "--session", "s", "--ask", "Fix greeting.", "--lane", "fast")[0] == 0
    assert change_and_finish(cli, project)["phase"] == "done"
    verified = git(project, "rev-parse", "HEAD")
    if mixed:
        git(project, "switch", "-qc", "print/proof")
        with (project / ".factory/overrides.toml").open("a") as f:
            f.write("\n# Separate checkout settings\n")
        git(project, "commit", "-qam", "Record the checkout settings")
        git(project, "switch", "-q", "factory/t1")
        ticket(project, "reverse", "Return", "Show the route back.", "after: [elsewhere, fare]\n")
    ticket(project, "rate", "Fare", "Calculate a private rate.", "id: fare\n")
    if mixed:
        ticket(project, "new", "Tickets", "Issue tickets.", "id: late\nafter: [fare, map]\n")
    assert cli(project, "queue", "sync")[0] == 0
    git(project, "add", "backlog")
    if mixed:
        (project / "hours.md").write_text("Private hours")
        git(project, "add", "hours.md", ".factory/tickets/copy/ticket.md")
    git(project, "commit", "-qm", "Add fare request")
    original = git(project, "rev-parse", "HEAD")
    if mixed:
        code, refusal, _ = cli(project, "begin", "fare", "--session", "day")
        assert code == 1 and refusal["error"]["code"] == "queue_base"
    choice_id = "map" if mixed else "fare"
    before = snapshot(project)
    for session in ("day", "night"):
        args = ("--ticket", "trip", "--session", session)
        choice = cli(project, "next", *args)[1]
        view = cli(project, "status", "--work", *args)[1]
        assert choice["ticket"] == view["selection"]["ticket"] == choice_id
        assert all(text not in str([choice, view]) for text in ("private rate", "private route", "Private hours", "elsewhere"))
    if mixed:
        # Leaving this commit would remove a goal, its connecting request or its tracked ticket.
        for goal in ("late", "whole", "copy"):
            assert cli(project, "next", "--ticket", goal)[1]["ticket"] == "fare"
            assert cli(project, "status", "--work", "--ticket", goal)[1]["selection"]["ticket"] == "fare"
    assert cli(project, "next", "--ticket", "fare")[1]["ticket"] == "fare"
    assert cli(project, "next", "--ticket", "solo")[1]["ticket"] == "fare"
    assert cli(project, "next")[1]["ticket"] == "elsewhere"
    assert snapshot(project) == before
    if mixed:
        # An index-only edit blocks both starts. Keep the original choice until it is resolved.
        app = project / "app.py"
        original_app = app.read_bytes()
        app.write_bytes(original_app + b"pending = 1\n")
        git(project, "add", "app.py")
        app.write_bytes(original_app)
        staged = snapshot(project)
        assert cli(project, "next", "--ticket", "trip")[1]["ticket"] == "fare"
        assert snapshot(project) == staged
        git(project, "restore", "--staged", "app.py")
        assert cli(project, "next", "--ticket", "trip")[1]["ticket"] == choice_id
        # A saved destination changes the suggested sibling but must not strand an unfinished parent.
        code, refused, _ = cli(project, "begin", "fare", "--branch", "print/proof", "--lane", "high", "--session", "day")
        assert code == 1 and refused["error"]["code"] == "base_config_changed"
        before = snapshot(project)
        for goal in ("late", "whole", "copy"):
            choice = cli(project, "next", "--ticket", goal)[1]
            assert choice["ticket"] == "fare" and choice["checkout_blocker"] == "invalid_branch"
        view = cli(project, "status", "--work", "--ticket", "reverse")[1]
        assert view["blocker"] == "queue_base" and "reverse" in view["action"]
        assert cli(project, "next", "--ticket", "trip")[1]["ticket"] == "map"
        assert cli(project, "next")[1]["ticket"] == "elsewhere"
        assert snapshot(project) == before
    code, start, _ = cli(project, "begin", choice_id, "--session", "night")
    assert code == 0 and start["base_sha"] == (verified if mixed else original)
    assert git(project, "rev-parse", "factory/t1") == original
    assert not (project / "hours.md").exists()


def test_sibling_selection_shares_one_inventory_but_sees_a_new_claim(cli, tmp_path, monkeypatch):
    from factory_cli import runs, work_status

    project = repository(tmp_path / "desk", "main")
    set_up(cli, project)
    ticket(project, "map", "Map", "Draw the route.")
    ticket(project, "trip", "Trip", "Print the journey.", "after: [fare, map]\n")
    git(project, "add", "backlog")
    git(project, "commit", "-qm", "Record the journey")
    assert cli(project, "queue", "sync")[0] == 0
    assert cli(project, "begin", "t1", "--session", "s", "--ask", "Fix greeting.", "--lane", "fast")[0] == 0
    assert change_and_finish(cli, project)["phase"] == "done"
    ticket(project, "fare", "Fare", "Show the price.")
    assert cli(project, "queue", "sync")[0] == 0
    (project / "hours.md").write_text("Opening hours")
    git(project, "add", "backlog", "hours.md")
    git(project, "commit", "-qm", "Add fares and hours")
    head = git(project, "rev-parse", "HEAD")
    ctx = Context(project, PLUGIN)
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", "reader")
    monkeypatch.setenv("FACTORY_NOW", "2026-01-01T00:01:00Z")
    original = runs.list_runs
    scans = []

    def claim_after_scan(context):
        records = original(context)
        scans.append(len(records))
        if len(scans) == 1:
            env = {"CLAUDE_CODE_SESSION_ID": "other", "FACTORY_NOW": "2026-01-01T00:01:00Z"}
            assert cli(project, "run", "create", "track", "--branch", "factory/t1", "--base-sha", head, env=env)[0] == 0
            assert cli(project, "run", "claim", "track", "--session", "other", env=env)[0] == 0
        return records

    monkeypatch.setattr(runs, "list_runs", claim_after_scan)
    first = work_status.inspect(ctx, "trip", "reader")
    later = work_status.inspect(ctx, "trip", "reader")
    assert first["selection"]["ticket"] == "map" and later["selection"]["ticket"] == "fare"
    assert first["blocker"] == later["blocker"] == "checkout_in_use"
    assert scans == [1, 2]


def _check_returning_advice(cli, project, expected):
    from test_work_status import snapshot

    args = ("--ticket", "map", "--session", "returning")
    before = snapshot(project)
    choice = cli(project, "next", *args)[1]
    summary = cli(project, "status", "--work", *args)[1]
    handoff = cli(project, "assignment", "map", "--session", "returning")[1]
    assert snapshot(project) == before
    assert summary["blocker"] == ("base_config_changed" if expected else None)
    for pick in (choice, summary["selection"], handoff["dependencies"]["selection"]):
        assert pick["ticket"] == "map"
        if expected:
            assert expected in pick["reason"] and expected in summary["action"]
            assert "begin map" not in pick["reason"] and "begin ID" not in summary["action"]
            assert "policy.toml" not in pick["reason"] and "status_writeback" not in summary["action"]
        else:
            assert not pick.get("checkout_blocker")


@pytest.mark.parametrize("change", ["queue", "grants", "revoked", "removed", "linked"])
def test_named_goal_keeps_queue_and_grants_on_its_branch(cli, tmp_path, change):
    from test_work_status import snapshot

    directory = change == "queue"
    project = repository(tmp_path / "desk", "main")
    set_up(cli, project)
    ticket(project, "map", "Map", "Draw the route.")
    ticket(project, "trip", "Trip", "Show the itinerary.", "after: [fare, map]\n")
    requests = project / ("requests" if directory else "backlog")
    if directory:
        (project / "backlog").rename(requests)
    grants = project / ".factory/authority.toml"
    if change == "linked":
        grants.symlink_to("../policy.toml")
    if change in ("revoked", "removed", "linked"):
        grants.write_text("[authority]\nstatus_writeback = true\n")
        git(project, "add", "-f", ".factory/authority.toml")
        if change == "linked":
            git(project, "add", "policy.toml")
    git(project, "add", requests.name)
    git(project, "commit", "-qm", "Record proposed requests")
    assert cli(project, "begin", "t1", "--session", "s", "--ask", "Fix greeting.", "--lane", "fast")[0] == 0
    assert change_and_finish(cli, project)["phase"] == "done"

    # The operator changed the project configuration after the previous run was sealed.
    source = ticket(project, "fare", "Fare", "Calculate the price.")
    if directory:
        overrides = project / ".factory/overrides.toml"
        overrides.write_text(overrides.read_text() + '\n[queue]\ndir = "requests"\n')
        source.rename(requests / "fare.md")
        git(project, "add", ".factory/overrides.toml")
    elif change == "removed":
        git(project, "rm", "-q", ".factory/authority.toml")
    else:
        grants.write_text("[authority]\nstatus_writeback = false\n")
        git(project, "add", "-f", ".factory/authority.toml")
        if change == "linked":
            git(project, "add", "policy.toml")
    git(project, "add", requests.name)
    git(project, "commit", "-qm", "Enable travel requests and add fares")
    assert cli(project, "queue", "sync")[0] == 0
    assert cli(project, "begin", "fare", "--session", "day")[1]["error"]["code"] == "queue_base"
    args = ("--ticket", "trip", "--session", "night")
    assert cli(project, "next", *args)[1]["ticket"] == "fare"
    assert cli(project, "status", "--work", *args)[1]["selection"]["ticket"] == "fare"
    assert git(project, "branch", "--show-current") == "factory/t1"

    # Starting the sibling by ID must not move first and discover a different queue or grant later.
    before = snapshot(project)
    code, response, _ = cli(project, "begin", "map", "--session", "night")
    assert code == 1 and response["error"]["code"] == "base_config_changed", response
    _check_returning_advice(cli, project, "overrides.toml" if directory else "authority.toml")
    message = response["error"]["message"]
    assert ("overrides.toml" if directory else "authority.toml") in message
    assert "status_writeback" not in message and "Draw the route" not in message
    if change == "revoked":
        old = git(project, "rev-parse", "HEAD^")
        code, response, _ = cli(project, "begin", "map", "--session", "night", "--branch", "older", "--base-sha", old)
        assert code == 1 and response["error"]["code"] == "base_config_changed"
    assert snapshot(project) == before

    # Once this local base is reviewed, an explicit start preserves the current request and grant.
    head = git(project, "rev-parse", "HEAD")
    code, started, _ = cli(project, "begin", "map", "--session", "night", "--branch", "dispatch", "--base-sha", head)
    assert code == 0 and started["base_sha"] == head and started["branch"] == "dispatch"
    assert git(project, "rev-parse", "factory/t1") == head


@pytest.mark.parametrize("linked", [False, True])
def test_released_run_cannot_restore_an_older_grant_on_resume(cli, project, linked):
    from test_work_status import snapshot

    assert cli(project, "setup", "--portable", "--commit")[0] == 0
    grants = project / ".factory/authority.toml"
    if linked:
        grants.symlink_to("../policy.toml")
    grants.write_text("[authority]\nstatus_writeback = true\n")
    git(project, "add", "-f", ".factory/authority.toml")
    if linked:
        git(project, "add", "policy.toml")
    git(project, "commit", "-qm", "Record initial decision")
    assert cli(project, "begin", "map", "--session", "day", "--ask", "Draw the route.")[0] == 0
    assert cli(project, "run", "release", "map", "--session", "day")[0] == 0
    git(project, "switch", "-q", "main")
    grants.write_text("[authority]\nstatus_writeback = false\n")
    git(project, "commit", "-qam", "Revoke write-back")
    # A same-name tag at the current policy must not obscure the older branch tip.
    git(project, "tag", "factory/map")
    start = ("begin", "map", "--session", "night")
    before = snapshot(project)
    for flags in ((), ("--branch", "factory/map")):
        code, response, _ = cli(project, *start, *flags)
        assert code == 1 and response["error"]["code"] == "base_config_changed"
        assert "policy.toml" not in response["error"]["message"]
        assert snapshot(project) == before

    _check_returning_advice(cli, project, "authority.toml")
    # The operator brings the same decision onto a distinct commit of the run branch.
    git(project, "switch", "-q", "factory/map")
    git(project, "restore", "--source=main", "--", "policy.toml" if linked else ".factory/authority.toml")
    git(project, "commit", "-qam", "Keep the current decision")
    git(project, "switch", "-q", "main")
    _check_returning_advice(cli, project, None)
    code, resumed, _ = cli(project, *start)
    assert code == 0 and resumed["branch"] == "factory/map" and not resumed["created_run"]
    assert "false" in grants.read_text()
