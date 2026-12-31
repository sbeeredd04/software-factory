"""Synchronization needs evidence of a move, independent of feature verification."""
import json

import pytest

from conftest import PLUGIN, git
from factory_cli import feature_select, feature_sync, features
from factory_cli.common import Context, FactoryError, state_home
from test_features import _verify_project, add


def fixture(root, files=("./old.py",), extra=None):
    (root / "old.py").write_text("print(1)\n")
    git(root, "add", ".")
    git(root, "commit", "-qm", "source")
    ctx = Context(root, root)
    features.add(ctx, "send", {"files": list(files), "title": "Send", "tests": ["false"], "status": "shipped",
                               "writes": ["receipt"], **(extra or {})})
    return ctx


@pytest.mark.parametrize("kind", ["working", "staged", "committed"])
def test_exact_move_dry_run_projection_and_single_atomic_apply(project, kind):
    ctx = fixture(project)
    base = git(project, "rev-parse", "HEAD")
    features.add(ctx, "review", {"title": "Review", "reads": ["receipt"], "tests": ["false"], "status": "verified"})
    doc = json.loads(features.map_path(ctx).read_text())
    doc["owner"] = "unknown to the kernel"
    doc["features"]["send"]["notes"] = {"intent": 123}
    features.map_path(ctx).write_text(json.dumps(doc))
    before = features.map_path(ctx).read_bytes()
    (project / "old.py").rename(project / "new name.py")
    if kind != "working":
        git(project, "add", "-u")
        git(project, "add", "new name.py")
    if kind == "committed":
        git(project, "commit", "-qm", "move")
    report = feature_sync.sync(ctx, base)
    assert report["moves"] == [{"from": "old.py", "to": "new name.py", "features": ["send"]}]
    assert not report["applied"] and not report["changed"] and not report["review"]
    current = features.load(ctx)
    projected, _ = feature_sync.projected(ctx, base, current, feature_select.changed_files(project, base))
    for path in ["new name.py", "old.py"]:
        assert feature_select.select(projected, [path])["selected"] == ["review", "send"]
    assert current["send"]["files"] == ["./old.py"]
    assert features.map_path(ctx).read_bytes() == before
    assert feature_sync.sync(ctx, base, apply=True)["changed"]
    after = json.loads(features.map_path(ctx).read_text())
    doc["features"]["send"]["files"] = ["new name.py"]
    doc["features"]["send"]["updated"] = after["features"]["send"]["updated"]
    assert doc == after
    assert not feature_sync.sync(ctx, base, apply=True)["changed"]


@pytest.mark.parametrize("case", ["edited", "copy", "duplicate_base", "changed_mode", "empty", "glob",
                                   "directory", "test_command", "data", "conflict", "symlink", "pattern_name"])
def test_unproven_moves_preserve_original_map(project, case):
    if case == "duplicate_base":
        (project / "other.py").write_text("print(1)\n")
    extra = {"test_command": {"tests": ["python old.py"]}, "data": {"reads": ["old.py"]}}
    patterns = {"glob": ["*.py"], "directory": ["old.py/"]}
    ctx = fixture(project, patterns.get(case, ["old.py"]), extra.get(case))
    if case == "empty":
        (project / "old.py").write_text("")
        git(project, "commit", "-qam", "empty")
    if case == "conflict":
        features.add(ctx, "owner", {"title": "Other", "files": ["new.py"]})
    dest = project / ("new[0].py" if case == "pattern_name" else "new.py")
    (project / "old.py").rename(dest)
    if case == "edited":
        dest.write_text("print(2)\n")
    if case == "copy":
        (project / "copy.py").write_bytes(dest.read_bytes())
    if case == "changed_mode":
        dest.chmod(0o755)
    if case == "symlink":
        out = project.parent / "outside"
        dest.rename(out)
        dest.symlink_to(out)
    before = features.map_path(ctx).read_bytes()
    report = feature_sync.sync(ctx, "HEAD", apply=True)
    assert not report["moves"] and not report["changed"] and report["review"]
    assert features.map_path(ctx).read_bytes() == before


def test_recompute_after_preview_without_overwriting_a_manual_edit(project):
    ctx = fixture(project)
    (project / "old.py").rename(project / "new.py")
    assert feature_sync.sync(ctx, "HEAD")["moves"]
    features.update(ctx, "send", {"files": ["manual.py"]})
    assert not feature_sync.sync(ctx, "HEAD", apply=True)["changed"]
    assert features.load(ctx)["send"]["files"] == ["manual.py"]


def test_missing_added_and_modified_are_visible_even_without_a_move(project):
    ctx = fixture(project)
    (project / "old.py").unlink()
    (project / "README.md").write_text("modified")
    (project / "fresh.py").write_text("new")
    report = feature_sync.sync(ctx, "HEAD")
    assert {item["path"] for item in report["review"]} == {"old.py", "README.md", "fresh.py"}


def test_failed_write_is_atomic(project, monkeypatch):
    ctx = fixture(project)
    (project / "old.py").rename(project / "new.py")
    old = features.map_path(ctx).read_bytes()
    monkeypatch.setenv("FACTORY_FAULT", "enospc:features.json")
    with pytest.raises(OSError):
        feature_sync.sync(ctx, "HEAD", apply=True)
    assert features.map_path(ctx).read_bytes() == old


def test_blocked_state_never_redirects_writes(project):
    ctx = fixture(project)
    (project / "old.py").rename(project / "new.py")
    outside = project.parent / "outside"
    ctx.state.rename(outside)
    ctx.state.symlink_to(outside)
    with pytest.raises(FactoryError):
        feature_sync.sync(ctx, "HEAD", apply=True)
    assert json.loads((outside / "features.json").read_text())["features"]["send"]["files"] == ["./old.py"]


def test_stale_declarations_and_unowned_additions_are_reviewable(project):
    ctx = fixture(project, ["stale.py", "old.py"])
    (project / "new.py").write_text("print(1)\n")
    (project / "old.py").write_text("print(2)\n")
    report = feature_sync.sync(ctx, "HEAD")
    assert not report["moves"]
    assert {r["path"]: r["reason"] for r in report["review"]} == {
        "stale.py": "missing", "new.py": "added", "old.py": "changed"
    }


def test_automatic_projection_skips_tree_scan_for_ordinary_edits(project, monkeypatch):
    ctx = fixture(project)
    (project / "old.py").write_text("print(2)\n")
    monkeypatch.setattr(feature_sync.fair_base, "_git", lambda *args: pytest.fail("unnecessary Git query"))
    feats = features.load(ctx)
    projected, report = feature_sync.projected(ctx, "HEAD", feats, ["old.py"])
    assert projected == feats
    assert report["review"] == [{"path": "old.py", "reason": "changed"}]


def test_manual_edit_during_sync_is_preserved(project, monkeypatch):
    ctx = fixture(project)
    (project / "old.py").rename(project / "new.py")
    path = features.map_path(ctx)
    original = feature_sync._moves

    def edit(*args):
        doc = json.loads(path.read_bytes())
        doc["custom"] = "saved during sync"
        path.write_text(json.dumps(doc))
        return original(*args)

    monkeypatch.setattr(feature_sync, "_moves", edit)
    with pytest.raises(FactoryError, match="changed during sync"):
        feature_sync.sync(ctx, "HEAD", apply=True)
    assert json.loads(path.read_bytes())["custom"] == "saved during sync"
    assert features.load(ctx)["send"]["files"] == ["./old.py"]


def test_lane_may_preview_but_not_replace_shared_mapping(project):
    ctx = fixture(project)
    lane = Context(project / "lane", ctx.plugin_root, home=project)
    lane.project.mkdir()
    assert not feature_sync.sync(lane, "HEAD")["applied"]
    with pytest.raises(FactoryError, match="checkout owning the map"):
        feature_sync.sync(lane, "HEAD", apply=True)


def test_only_git_deletions_can_prove_moves(project, monkeypatch):
    ctx = fixture(project)
    (project / "old.py").rename(project / "new.py")
    monkeypatch.setattr(feature_select, "changed_files", lambda *_: ["new.py"])
    report = feature_sync.sync(ctx, "HEAD", apply=True)
    assert not report["moves"]
    assert {item["path"] for item in report["review"]} == {"old.py", "new.py"}
    assert features.load(ctx)["send"]["files"] == ["./old.py"]


def test_nested_sources_shared_across_features_move_together(project):
    ctx = fixture(project)
    features.add(ctx, "second", {"title": "Another", "files": ["old.py"]})
    (project / "src").mkdir()
    (project / "old.py").rename(project / "src/new.py")
    report = feature_sync.sync(ctx, "HEAD", apply=True)
    assert report["moves"] == [{"from": "old.py", "to": "src/new.py", "features": ["second", "send"]}]
    assert all(entry["files"] == ["src/new.py"] for entry in features.load(ctx).values())


def test_unsafe_paths_and_linked_directories_never_become_owners(project):
    ctx = fixture(project)
    (project / "old.py").unlink()
    outside = project.parent / "outside"
    outside.mkdir()
    (outside / "candidate.py").write_text("print(1)\n")
    (project / "redirect").symlink_to(outside)
    paths = ["old.py", "../outside/candidate.py", "redirect/candidate.py", str(outside / "candidate.py")]
    _, report = feature_sync.projected(ctx, "HEAD", features.load(ctx), paths)
    assert not report["moves"]
    assert {item["path"] for item in report["review"]} == set(paths)


def test_cli_sync_and_affected_cover_both_paths_without_inventing_a_check(project, cli):
    ctx = fixture(project)
    base = git(project, "rev-parse", "HEAD")
    (project / "old.py").rename(project / "new.py")
    original = features.map_path(ctx).read_bytes()
    code, preview, _ = cli(project, "feature", "sync", "--base", base)
    assert code == 0 and not preview["applied"] and not preview["changed"]
    code, actual, _ = cli(project, "feature", "affected", "--base", base)
    assert code == 0 and actual["changed"] == ["new.py", "old.py"]
    assert actual["moves"] == preview["moves"] == [{"from": "old.py", "to": "new.py", "features": ["send"]}]
    assert actual["unmatched"] == [] and "_sync_map" not in actual
    assert actual["tests"] == feature_select.select(features.load(ctx), actual["changed"])["tests"]
    code, hypothetical, _ = cli(project, "feature", "affected", "--file", "new.py")
    assert code == 0 and hypothetical["unmatched"] == ["new.py"]
    assert features.map_path(ctx).read_bytes() == original
    code, applied, _ = cli(project, "feature", "sync", "--base", base, "--apply")
    assert code == 0 and applied["applied"] and applied["changed"]
    assert features.load(ctx)["send"]["files"] == ["new.py"]


@pytest.mark.parametrize("options", [[], ["--apply"]])
def test_cli_no_map_is_a_no_op(project, cli, options):
    code, result, _ = cli(project, "feature", "sync", "--base", "HEAD", *options)
    assert code == 0 and result["reason"] == "no_map"
    assert not result["moves"] and not result["changed"] and not result["review"]
    assert not (project / ".factory" / "features.json").exists()
    assert not (project / ".factory" / "cache" / "features.lock").exists()


def _prepared(project, *, committed=True):
    fixture(project, extra={"tests": ["test -s new.py"]})
    ctx = Context(project, PLUGIN)
    base = git(project, "rev-parse", "HEAD")
    (project / "old.py").rename(project / "new.py")
    (ctx.state / "overrides.toml").write_text("[features]\nsync_moves = true\n")
    if committed:
        git(project, "add", "--", "old.py", "new.py")
        git(project, "commit", "-qm", "move")
    paths = feature_select.changed_files(project, base)
    selected = feature_select.select_change(ctx, base, features.load(ctx), paths)
    assert len(selected["moves"]) == 1
    return ctx, selected, base


@pytest.mark.parametrize("case,reason", [
    ("edited", "moves_changed"), ("relocated", "moves_changed"), ("declarations", "map_changed"),
    ("lane", "lane"), ("different_checks", "checks_changed"), ("off_at_start", "disabled"),
    ("off_at_end", "disabled"), ("string", "disabled"), ("fault", "sync_error")
])
def test_automatic_sync_can_only_apply_the_verified_selection(project, monkeypatch, case, reason):
    ctx, selected, base = _prepared(project)
    if case == "edited":
        (project / "new.py").write_text("changed\n")
    elif case == "relocated":
        (project / "new.py").rename(project / "not_verified.py")
    elif case == "declarations":
        features.update(ctx, "send", {"title": "Human edit"})
    elif case == "lane":
        ctx = Context(project / "lane", PLUGIN, home=project)
    elif case == "different_checks":
        selected["tests"] = []
    elif case == "off_at_end":
        (ctx.state / "overrides.toml").unlink()
    elif case == "string":
        (ctx.state / "overrides.toml").write_text('[features]\nsync_moves = "true"\n')
    elif case == "fault":
        monkeypatch.setenv("FACTORY_FAULT", "enospc:features.json")
    before = features.map_path(ctx).read_bytes()
    result = feature_sync.after_pass(ctx, base, selected, enabled=case != "off_at_start")
    assert result == {"applied": 0, "pending": 1, "why": reason}
    assert features.map_path(ctx).read_bytes() == before


def test_automatic_sync_rejects_additional_exact_moves_since_projection(project):
    (project / "extra.py").write_text("print(123)\n")
    fixture(project, files=["old.py", "extra.py"])
    ctx = Context(project, PLUGIN)
    (ctx.state / "overrides.toml").write_text("[features]\nsync_moves = true\n")
    (project / "old.py").rename(project / "new.py")
    paths = feature_select.changed_files(project, "HEAD")
    selected = feature_select.select_change(ctx, "HEAD", features.load(ctx), paths)
    (project / "extra.py").rename(project / "later.py")
    assert len(feature_sync.sync(ctx, "HEAD")["moves"]) == 2
    assert feature_sync.after_pass(ctx, "HEAD", selected, enabled=True) == {
        "applied": 0, "pending": 1, "why": "moves_changed"
    }
    assert features.load(ctx)["send"]["files"] == ["old.py", "extra.py"]


@pytest.mark.parametrize("enabled,passing,committed", [
    (True, True, True), (False, True, True), (True, False, True), (True, True, False)
])
def test_kernel_verify_auto_sync_requires_an_opt_in_and_a_pass(project, cli, enabled, passing, committed):
    ctx = Context(project, PLUGIN)
    if enabled:
        ctx.state.mkdir()
        (ctx.state / "overrides.toml").write_text("[features]\nsync_moves = true\n")
    _verify_project(cli, project, example=True)
    command = "test -s moved.md" if passing else "test ! -s moved.md"
    add(cli, project, "docs", "--status", "shipped", "--file", "README.md", "--test", command)
    (project / "README.md").rename(project / "moved.md")
    if committed:
        git(project, "add", "--", "README.md", "moved.md")
        git(project, "commit", "-qm", "move")
    code, data, _ = cli(project, "verify", "t2", "--session", "s")
    assert code == 0 and data["verdict"] == ("pass" if passing else "fail"), data
    summary = data["feature_checks"]
    assert summary["moves"] == 1
    if enabled and passing and committed:
        assert summary["sync"] == {"applied": 1, "pending": 0}
        assert features.load(ctx)["docs"]["files"] == ["moved.md"]
    else:
        assert features.load(ctx)["docs"]["files"] == ["README.md"]
        if passing:
            assert summary["sync"] == {"applied": 0, "pending": 1, "why": "uncommitted" if enabled else "disabled"}
        else:
            assert "sync" not in summary
    if passing:
        code, proof, _ = cli(project, "feature", "evidence", "t2")
        assert code == 0 and proof["state"] == "current" and proof["checks"] == {"docs": "pass"}


def test_automatic_sync_rechecks_opt_in_under_lock(project, monkeypatch):
    ctx, selected, base = _prepared(project)
    before = features.map_path(ctx).read_bytes()
    values = iter([True, False])
    monkeypatch.setattr(feature_sync, "_opted_in", lambda _: next(values))
    assert feature_sync.after_pass(ctx, base, {}, enabled=True) is None
    assert feature_sync.after_pass(ctx, base, selected, enabled=True) == {
        "applied": 0, "pending": 1, "why": "disabled"
    }
    assert features.map_path(ctx).read_bytes() == before


@pytest.mark.parametrize("state", ["working", "staged", "committed_other_content"])
def test_uncommitted_moves_keep_the_old_owner_when_discarded(project, state):
    ctx, selected, base = _prepared(project, committed=False)
    if state == "staged":
        git(project, "add", "--", "old.py", "new.py")
    elif state == "committed_other_content":
        (project / "new.py").write_text("other\n")
        git(project, "add", "--", "old.py", "new.py")
        git(project, "commit", "-qm", "edited move")
        (project / "new.py").write_text("print(1)\n")
    assert selected["selected"] == ["send"] and not selected["unmatched"]
    assert feature_sync.after_pass(ctx, base, selected, enabled=True) == {
        "applied": 0, "pending": 1, "why": "uncommitted"
    }
    (project / "new.py").rename(project / "old.py")
    (project / "old.py").write_text("print(2)\n")
    assert feature_select.select(features.load(ctx), ["old.py"])["selected"] == ["send"]


def test_linked_checkout_keeps_old_path_and_its_downstream_checks(project):
    ctx, _, base = _prepared(project)
    features.add(ctx, "review", {"title": "Review", "reads": ["receipt"], "tests": ["true"], "status": "verified"})
    lane = project.parent / "lane"
    git(project, "worktree", "add", "--detach", str(lane), base)
    selected = feature_select.select_change(ctx, base, features.load(ctx), feature_select.changed_files(project, base))
    assert feature_sync.after_pass(ctx, base, selected, enabled=True) == {
        "applied": 0, "pending": 1, "why": "multiple_worktrees"
    }
    linked = Context(lane, PLUGIN, home=state_home(lane))
    assert linked.lane and linked.state == ctx.state
    (lane / "old.py").write_text("print(2)\n")
    result = feature_select.affected_command(linked, base, None)
    assert result["changed"] == ["old.py"]
    assert result["selected"] == ["review", "send"]


@pytest.mark.parametrize("automatic", [False, True])
@pytest.mark.parametrize("change", ["edit", "restore", "copy", "symlink"])
def test_candidate_changes_during_sync_keep_the_original_map(project, monkeypatch, automatic, change):
    ctx, selected, base = _prepared(project)
    before = features.map_path(ctx).read_bytes()
    original = feature_sync._moves

    def change_after_inspection(*args):
        moves = original(*args)
        if moves:
            dest = project / "new.py"
            if change == "edit":
                dest.write_text("print(2)\n")
            elif change == "restore":
                dest.rename(project / "old.py")
            elif change == "copy":
                (project / "copy.py").write_bytes(dest.read_bytes())
            else:
                dest.unlink()
                dest.symlink_to("README.md")
        return moves

    monkeypatch.setattr(feature_sync, "_moves", change_after_inspection)
    if automatic:
        assert feature_sync.after_pass(ctx, base, selected, enabled=True)["why"] == "moves_changed"
    else:
        with pytest.raises(FactoryError, match="File moves changed"):
            feature_sync.sync(ctx, base, apply=True)
    assert features.map_path(ctx).read_bytes() == before


def test_nested_project_committed_move_uses_project_relative_paths(project):
    child = project / "service"
    child.mkdir()
    ctx, selected, base = _prepared(child)
    assert feature_sync.after_pass(ctx, base, selected, enabled=True) == {"applied": 1, "pending": 0}
    assert features.load(ctx)["send"]["files"] == ["new.py"]
