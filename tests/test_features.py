"""Feature map: factory feature add/update/show/affected/parallel and the verify leg."""

from __future__ import annotations

import json
from pathlib import Path

from conftest import git

from factory_cli import feature_select, protect
from factory_cli.common import Context


def add(cli, project: Path, fid: str, *opts: str) -> dict:
    code, data, _ = cli(project, "feature", "add", fid, "--title", fid, *opts)
    assert code == 0, data
    return data


def test_add_writes_the_map_and_show_reads_it(cli, project):
    add(cli, project, "loans", "--test", "true", "--file", "src/loans.py", "--writes", "data/loans.json")
    code, data, _ = cli(project, "feature", "show")
    assert code == 0
    assert data["features"]["loans"]["status"] == "pending"
    assert data["counts"]["pending"] == 1
    stored = json.loads((project / ".factory" / "features.json").read_text())
    assert stored["features"]["loans"]["writes"] == ["data/loans.json"]


def test_add_refuses_a_duplicate_id(cli, project):
    add(cli, project, "loans")
    code, data, _ = cli(project, "feature", "add", "loans", "--title", "again")
    assert (code, data["error"]["code"]) == (1, "exists")


def test_add_refuses_a_bad_id(cli, project):
    code, data, _ = cli(project, "feature", "add", "../x", "--title", "x")
    assert (code, data["error"]["code"]) == (1, "invalid_feature")


def test_update_moves_status_and_records_history(cli, project):
    add(cli, project, "loans")
    code, data, _ = cli(project, "feature", "update", "loans", "--status", "in_progress", "--lane", "wt-1")
    assert code == 0, data
    assert (data["feature"]["status"], data["feature"]["lane"]) == ("in_progress", "wt-1")
    assert data["feature"]["history"][-1]["to"] == "in_progress"


def test_update_refuses_a_move_the_diagram_forbids(cli, project):
    add(cli, project, "loans")
    code, data, _ = cli(project, "feature", "update", "loans", "--status", "shipped")
    assert (code, data["error"]["code"]) == (1, "invalid_transition")


def test_update_replaces_a_list_it_is_given(cli, project):
    add(cli, project, "loans", "--file", "a.py", "--file", "b.py")
    code, data, _ = cli(project, "feature", "update", "loans", "--file", "c.py")
    assert data["feature"]["files"] == ["c.py"]


def test_update_of_a_missing_feature_is_not_found(cli, project):
    code, data, _ = cli(project, "feature", "update", "ghost", "--status", "blocked")
    assert (code, data["error"]["code"]) == (1, "not_found")


def test_matching_covers_exact_directory_and_glob():
    assert feature_select.matches("src/loans.py", "src/loans.py")
    assert feature_select.matches("src/loans/fees.py", "src/loans/")
    assert feature_select.matches("src/loans/fees.py", "src/*.py")
    assert not feature_select.matches("src/loansx.py", "src/loans")


def test_affected_selects_by_file_and_by_shared_data(cli, project):
    add(cli, project, "loans", "--status", "shipped", "--test", "t-loans",
        "--file", "src/loans.py", "--writes", "data/loans.json")
    add(cli, project, "report", "--status", "shipped", "--test", "t-report",
        "--file", "src/report.py", "--reads", "data/loans.json")
    add(cli, project, "members", "--status", "shipped", "--test", "t-members", "--file", "src/members.py")
    code, data, _ = cli(project, "feature", "affected", "--file", "src/loans.py")
    assert code == 0, data
    assert (data["touched"], data["selected"]) == (["loans"], ["loans", "report"])
    assert [t["command"] for t in data["tests"]] == ["t-loans", "t-report"]


def test_affected_counts_a_changed_data_file_as_touched_data(cli, project):
    add(cli, project, "report", "--status", "verified", "--test", "t", "--reads", "data/loans.json")
    code, data, _ = cli(project, "feature", "affected", "--file", "data/loans.json")
    assert (data["data"], data["selected"]) == (["data/loans.json"], ["report"])


def test_affected_skips_features_whose_tests_are_not_expected_green(cli, project):
    add(cli, project, "wip", "--status", "pending", "--test", "t", "--file", "src/wip.py")
    code, data, _ = cli(project, "feature", "affected", "--file", "src/wip.py")
    assert (data["selected"], data["skipped"]) == ([], [{"feature": "wip", "status": "pending", "tests": 1}])


def test_affected_reads_the_diff_from_git(cli, project):
    add(cli, project, "readme", "--status", "shipped", "--test", "t", "--file", "README.md")
    (project / "README.md").write_text("changed\n")
    code, data, _ = cli(project, "feature", "affected")
    assert (data["changed"], data["selected"]) == (["README.md"], ["readme"])


def test_parallel_groups_pending_features_that_share_nothing(cli, project):
    add(cli, project, "busy", "--status", "in_progress", "--file", "src/a.py")
    add(cli, project, "p1", "--file", "src/a.py")
    add(cli, project, "p2", "--file", "src/b.py", "--writes", "db:orders")
    add(cli, project, "p3", "--file", "src/c.py", "--reads", "db:orders")
    add(cli, project, "p4", "--file", "src/d.py")
    code, data, _ = cli(project, "feature", "parallel")
    assert code == 0, data
    assert data["free"] == ["p2", "p3", "p4"]
    assert data["group"] == ["p2", "p4"]
    pairs = {(c["a"], c["b"]): c for c in data["conflicts"]}
    assert pairs[("busy", "p1")]["files"] == ["src/a.py"]
    assert pairs[("p2", "p3")]["data"] == ["db:orders"]


def test_the_guard_protects_the_map(project):
    ctx = Context(project=project, plugin_root=Path("."))
    assert protect.protected_block(ctx, project / ".factory" / "features.json")


def _verify_project(cli, project: Path, example: bool) -> None:
    (project / "value.txt").write_text("old\n")
    assert cli(project, "setup")[0] == 0
    git(project, "add", "-A")
    git(project, "commit", "-q", "-m", "setup")
    assert cli(project, "begin", "t2", "--session", "s", "--ask", "Fix it.", "--lane", "fast")[0] == 0
    if example:
        new = project / ".factory" / "tickets" / "t2" / "examples"
        new.mkdir(parents=True)
        (new / "accept-value.sh").write_text(
            "# run: sh .factory/tickets/t2/examples/accept-value.sh\ngrep -qx new value.txt\n",
        )
        (new / "NO_REJECT.md").write_text("None.\n")
        assert cli(project, "freeze", "t2")[0] == 0
    (project / "value.txt").write_text("new\n")


def _items(data: dict) -> dict[str, str]:
    return {item["check"]: item["result"] for item in data["evidence"]}


def test_verify_fails_when_a_shipped_feature_on_touched_data_breaks(cli, project):
    _verify_project(cli, project, example=True)
    add(cli, project, "old", "--status", "shipped", "--test", "grep -qx old value.txt", "--reads", "value.txt")
    code, data, _ = cli(project, "verify", "t2", "--session", "s", "--timeout", "30")
    assert code == 0, data
    assert (data["verdict"], _items(data).get("feature old")) == ("fail", "fail")


def test_verify_passes_when_the_selected_feature_tests_pass(cli, project):
    _verify_project(cli, project, example=True)
    add(cli, project, "old", "--status", "shipped", "--test", "true", "--file", "value.txt")
    code, data, _ = cli(project, "verify", "t2", "--session", "s", "--timeout", "30")
    assert (data["verdict"], _items(data).get("feature old")) == ("pass", "pass")


def test_a_passing_feature_test_is_not_discrimination(cli, project):
    _verify_project(cli, project, example=False)
    add(cli, project, "old", "--status", "shipped", "--test", "true", "--file", "value.txt")
    code, data, _ = cli(project, "verify", "t2", "--session", "s", "--timeout", "30")
    items = _items(data)
    assert (data["verdict"], items.get("feature old"), items.get("discriminate")) == ("fail", "pass", "fail")


def test_verify_without_a_map_has_no_feature_evidence(cli, project):
    _verify_project(cli, project, example=True)
    code, data, _ = cli(project, "verify", "t2", "--session", "s", "--timeout", "30")
    assert data["verdict"] == "pass"
    assert not [c for c in _items(data) if c.startswith("feature ")]


def test_affected_links_a_data_directory_to_a_file_inside_it(cli, project):
    add(cli, project, "store", "--status", "shipped", "--test", "t", "--file", "src/store.py", "--writes", "data/")
    add(cli, project, "report", "--status", "shipped", "--test", "t", "--reads", "data/loans.json")
    code, data, _ = cli(project, "feature", "affected", "--file", "src/store.py")
    assert data["selected"] == ["report", "store"]


def test_affected_sees_the_old_path_of_a_moved_file(cli, project):
    add(cli, project, "readme", "--status", "shipped", "--test", "t", "--file", "README.md")
    git(project, "mv", "README.md", "DOCS.md")
    code, data, _ = cli(project, "feature", "affected")
    assert "README.md" in data["changed"] and data["selected"] == ["readme"]


def test_verify_lists_a_selected_feature_it_does_not_run(cli, project):
    _verify_project(cli, project, example=True)
    add(cli, project, "wip", "--status", "in_progress", "--test", "false", "--file", "value.txt")
    add(cli, project, "bare", "--status", "shipped", "--file", "value.txt")
    code, data, _ = cli(project, "verify", "t2", "--session", "s", "--timeout", "30")
    items = _items(data)
    assert (data["verdict"], items.get("feature wip"), items.get("feature bare")) == ("pass", "skipped", "skipped")


def test_a_feature_test_red_on_the_base_too_is_inconclusive(cli, project):
    _verify_project(cli, project, example=True)
    add(cli, project, "old", "--status", "shipped", "--test", "false", "--file", "value.txt")
    code, data, _ = cli(project, "verify", "t2", "--session", "s", "--timeout", "30")
    assert _items(data).get("feature old") == "inconclusive"
    assert data["verdict"] == "pass"


def test_a_red_feature_test_reruns_on_the_fair_base_with_ignored_files(cli, project):
    """The base rerun runs in the project's own checkout, so an ignored dependency is there."""
    (project / ".gitignore").write_text("dep.txt\n")
    (project / "dep.txt").write_text("installed\n")
    _verify_project(cli, project, example=True)
    add(cli, project, "old", "--status", "shipped", "--test", "test -f dep.txt && grep -qx old value.txt",
        "--file", "value.txt")
    code, data, _ = cli(project, "verify", "t2", "--session", "s", "--timeout", "30")
    item = next(i for i in data["evidence"] if i["check"] == "feature old")
    assert (item["result"], item["detail"].startswith("passes on the base")) == ("fail", True)
    assert (project / "value.txt").read_text() == "new\n"
    assert len(git(project, "worktree", "list", "--porcelain").split("\n\n")) == 1  # no base worktree


def test_show_many_is_one_fresh_read_with_no_unrequested_entries(cli, project):
    for name in ("loans", "items", "members"):
        add(cli, project, name)
    path = project / ".factory" / "features.json"
    before = path.read_bytes()
    code, data, _ = cli(project, "feature", "show", "items", "loans", "items")
    assert code == 0 and set(data) == {"features"}
    assert set(data["features"]) == {"items", "loans"}
    for key, item in data["features"].items():
        assert {"id": key, **item} == cli(project, "feature", "show", key)[1]["feature"]
    assert path.read_bytes() == before
    for missing in ("unknown", "../parent"):
        code, error, _ = cli(project, "feature", "show", "items", missing)
        assert code and "error" in error and "features" not in error
    assert cli(project, "feature", "update", "items", "--title", "Revised")[0] == 0
    current = cli(project, "feature", "show", "items", "loans")[1]["features"]
    assert current["items"]["title"] == "Revised"


def test_show_many_loads_exactly_once(monkeypatch):
    from factory_cli import features

    reads = []
    monkeypatch.setattr(features, "load", lambda ctx: reads.append(ctx) or {"left": {}, "right": {}})
    assert features.show(None, "left", "right")["features"] == {"left": {}, "right": {}}
    assert reads == [None]
