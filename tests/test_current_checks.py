"""A previous pass covers only the obligations applicable to that change."""
from pathlib import Path

import pytest

from conftest import git
from test_binding import commit, land, verified


@pytest.mark.parametrize("kind", ["feature", "suite", "unrelated"])
def test_shared_obligations_after_lane_pass(cli, project: Path, kind):
    lane = verified(cli, project)
    commit(lane)
    if kind == "suite":
        assert cli(project, "config", "set-checks", "--test", "false")[0] == 0
    else:
        changed = "value.txt" if kind == "feature" else "other.txt"
        assert cli(project, "feature", "add", "reader", "--title", "Reader", "--file", changed,
                   "--status", "verified", "--test", "false")[0] == 0
        git(project, "add", ".factory/features.json")
        git(project, "commit", "-qm", "test: track reader")
    code, result = land(cli, lane, "t1")
    if kind == "unrelated":
        assert code == 0 and result["landed"], result
    else:
        assert code == 1 and result["error"]["code"] == "unbound_verdict", result
        assert not (project / "value.txt").exists()



def test_rule_publication_during_local_commit_is_refused(cli, project):
    from conftest import PLUGIN
    from factory_cli import intent
    from factory_cli.common import Context

    if intent.fcntl is None:
        pytest.skip("this platform lacks advisory file locks")
    ctx = Context(project=project, plugin_root=PLUGIN)
    with intent.rule_lock(ctx):
        for args in (("config", "set-checks", "--test", "false"),
                     ("feature", "add", "reader", "--title", "Reader", "--test", "false")):
            code, result, _ = cli(project, *args)
            assert code == 1 and result["error"]["code"] == "principles_busy", result
    assert not (ctx.state / "features.json").exists()
    assert not (ctx.state / "overrides.toml").exists()


def test_prepared_commands_survive_transient_config_changes(monkeypatch, project):
    from conftest import PLUGIN
    from factory_cli import config, quick_suite, verify_scope
    from factory_cli.common import Context
    from factory_cli.verify_examples import _timeout

    ctx = Context(project=project, plugin_root=PLUGIN)
    obligations = dict(test=["test-old"], lint=["lint-old"], whole_suite=True, suite_seconds=8, timeout_seconds=20)
    monkeypatch.setattr(config, "load", lambda _: {"checks": {"test": ["test-other"], "suite_seconds": 0}})
    assert verify_scope.commands(ctx, "test", obligations) == ["test-old"]
    assert verify_scope.commands(ctx, "lint", obligations) == ["lint-old"]
    assert verify_scope.whole_suite(ctx, False, obligations)
    assert quick_suite._seconds(ctx, obligations) == 8
    assert _timeout(ctx, None, obligations) == 20

