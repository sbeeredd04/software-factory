"""Private handoff detail changes presentation only, even for workers sharing a checkout."""
import json

from test_assignment import SESSION, start
from test_work_status import inspect, snapshot


def test_detail_follows_this_request_without_changing_project_evidence(cli, project, tmp_path):
    start(cli, project)
    assert cli(project, "run", "advance", "trip", "verify", *SESSION)[0] == 0
    file = tmp_path / "failed.json"
    file.write_text(json.dumps([{"result": "fail", "check": "private check"}, {"result": "skipped"}]))
    assert cli(project, "run", "verdict", "trip", *SESSION, "--verdict", "fail", "--evidence-file", str(file))[0] == 0
    assert cli(project, "run", "job", "trip", *SESSION, "--job", "print", "--state", "started")[0] == 0
    before = snapshot(project)
    scoped = (*SESSION, "--ticket", "trip")
    full = inspect(cli, project, *scoped)
    brief = inspect(cli, project, *scoped, "--handoff", "brief")
    assert len(json.dumps(brief)) < len(json.dumps(full))
    assert all(brief[k] == full[k] for k in ("action", "goal", "selection", "blocker", "runtime"))
    row, = brief["runs"]
    assert row["last_verdict"]["result"] == "fail" and row["last_verdict"]["checks"] == {"fail": 1, "skipped": 1}
    assert row["jobs"]["started_without_exit"] == ["print"]
    assert row["claim"] == "owned" and "private check" not in json.dumps(brief)
    for default, override, expected, once in (("brief", "detailed", brief, full), ("detailed", "brief", full, brief)):
        env = {"SSTACK_HANDOFF": default}
        assert inspect(cli, project, *scoped, env=env) == full
        assert inspect(cli, project, *scoped, "--handoff", env=env) == expected
        assert inspect(cli, project, *scoped, "--handoff", override, env=env) == once
        assert inspect(cli, project, *scoped, "--handoff", env=env) == expected
    for value in ("", "private invalid choice"):
        assert inspect(cli, project, *scoped, "--handoff", env={"SSTACK_HANDOFF": value}) == brief
    assert snapshot(project) == before


def test_short_handoff_preserves_pending_work_and_setup_faults(cli, project):
    from test_setup import _set_version

    start(cli, project)
    assert cli(project, "run", "advance", "trip", "parked", *SESSION, "--question", "Private detail?")[0] == 0
    for mismatch in (False, True):
        if mismatch:
            _set_version(project, "0.1.0")
        before = snapshot(project)
        args = (*SESSION, "--ticket", "trip")
        full = inspect(cli, project, *args)
        brief = inspect(cli, project, *args, "--handoff", "brief")
        assert brief["selection"]["ticket"] is None and brief["action"] == full["action"]
        assert brief["runs"][0]["question_pending"] and "Private detail" not in json.dumps(brief)
        if mismatch:
            assert brief["faults"] == ["version_mismatch"] and "doctor" in brief["action"]
        else:
            assert "Wait for a decision" in brief["action"]
        assert snapshot(project) == before


def test_handoff_does_not_route_to_hook_or_change_ordinary_status(cli, project):
    before = snapshot(project)
    assert cli(project, "status", env={"SSTACK_HANDOFF": "brief"}) == cli(project, "status")
    for view in ((), ("--files",), ("--hook",)):
        code, out, _ = cli(project, "status", *view, "--handoff", stdin='{"session_id":"other"}')
        assert code != 0 and out["error"]["code"] == "usage"
    assert snapshot(project) == before


def test_short_handoff_preserves_the_goal_and_unresolved_prerequisites(cli, project):
    from test_first_run import set_up
    from test_next import _imported

    set_up(cli, project)
    _imported(project, "catalogue", "stock, labels")
    _imported(project, "stock")
    assert cli(project, "focus", *SESSION, "--ticket", "catalogue")[0] == 0
    before = snapshot(project)
    normal = inspect(cli, project, *SESSION)
    short = inspect(cli, project, *SESSION, "--handoff", "brief")
    assert short["goal"] == "catalogue" and short["selection"]["ticket"] == "stock"
    assert short["after"] == normal["after"] and short["missing"] == ["labels"]
    assert snapshot(project) == before


def _profile(home, mode="detailed"):
    path = home / ".config" / "sstack" / "handoff.json"
    for folder in (home, home / ".config", path.parent):
        folder.mkdir(mode=0o700)
    path.write_text(json.dumps({"schema": 1, "detail": mode}))
    path.chmod(0o600)
    return path


def test_saved_detail_is_per_home_and_current_requests_win(cli, project, tmp_path, monkeypatch):
    monkeypatch.delenv("SSTACK_HANDOFF", raising=False)
    start(cli, project)
    args = (*SESSION, "--ticket", "trip")
    a, b = tmp_path / "first", tmp_path / "second"
    saved = _profile(a)
    _profile(b, "brief")
    env = {"HOME": str(a)}
    before = snapshot(project), snapshot(a), snapshot(b)
    full = inspect(cli, project, *args, env=env)
    brief = inspect(cli, project, *args, "--handoff", "brief", env=env)
    assert brief != full
    assert inspect(cli, project, *args, "--handoff", env=env) == full
    assert inspect(cli, project, *args, "--handoff", env={"HOME": str(b)}) == brief
    for override in ("brief", "", "unknown"):
        shell = dict(env, SSTACK_HANDOFF=override)
        assert inspect(cli, project, *args, "--handoff", env=shell) == brief
        assert inspect(cli, project, *args, "--handoff", "detailed", env=shell) == full
    assert inspect(cli, project, *args, "--handoff", "auto", env=env) == full
    assert (snapshot(project), snapshot(a), snapshot(b)) == before
    saved.unlink()
    assert inspect(cli, project, *args, "--handoff", env=env) == brief
    assert not saved.exists()


def test_profile_requires_an_explicit_compatible_choice(tmp_path, monkeypatch):
    from factory_cli.common import Context
    from factory_cli.work_status import saved_detail

    home = tmp_path / "reader"
    path = _profile(home, "brief")
    root = tmp_path / "project"
    root.mkdir()
    ctx = Context(project=root, plugin_root=root)
    monkeypatch.setenv("HOME", str(home))
    assert saved_detail(ctx) == "brief"
    for raw in (b'{}', b'[]', b'{"schema":true,"detail":"detailed"}', b'{"schema":1.0,"detail":"detailed"}',
                b'{"schema":2,"detail":"detailed"}', b'{"schema":1,"detail":"auto"}',
                b'{"schema":1,"detail":"brief","detail":"detailed"}',
                b'{"schema":1,"detail":"detailed","other":"private"}', b'\xff', b'[' * 1024,
                b'{"schema":1,"detail":"detailed"}' + b' ' * 1024):
        path.write_bytes(raw)
        assert saved_detail(ctx) is None
        assert path.read_bytes() == raw


def test_profile_rejects_project_files_and_shared_or_redirected_inputs(tmp_path, monkeypatch):
    import os
    from factory_cli.common import Context
    from factory_cli.work_status import saved_detail

    home = tmp_path / "home"
    path = _profile(home)
    root = tmp_path / "checkout"
    root.mkdir()
    ctx = Context(project=root, plugin_root=root)
    monkeypatch.setenv("HOME", str(home))
    assert saved_detail(ctx) == "detailed"
    assert saved_detail(Context(project=home, plugin_root=root)) is None
    assert saved_detail(Context(project=root, plugin_root=root, home=home)) is None
    path.chmod(0o644)
    assert saved_detail(ctx) is None
    path.chmod(0o600)
    path.parent.chmod(0o755)
    assert saved_detail(ctx) is None
    path.parent.chmod(0o700)
    other = root / "local"
    other.hardlink_to(path)
    assert saved_detail(ctx) is None
    path.unlink()
    path.symlink_to(other)
    assert saved_detail(ctx) is None
    path.unlink()
    os.mkfifo(path)
    assert saved_detail(ctx) is None
    path.unlink()
    other.rename(path)
    real = path.parent.rename(home / "elsewhere")
    path.parent.symlink_to(real, target_is_directory=True)
    assert saved_detail(ctx) is None
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("HOME", "home")
    assert saved_detail(ctx) is None


def test_profile_is_never_opened_for_an_override_or_ordinary_status(project, monkeypatch):
    from argparse import Namespace
    from factory_cli import project as status, work_status
    from factory_cli.common import Context

    def unexpected(_):
        raise AssertionError("Unexpected personal profile lookup")

    monkeypatch.setattr(work_status, "saved_detail", unexpected)
    monkeypatch.delenv("SSTACK_HANDOFF", raising=False)
    ctx = Context(project=project, plugin_root=project)
    args = Namespace(work=True, ticket=None, session=None, handoff=None, hook=False, files=False)
    full = status._status(args, ctx)
    args.handoff = "brief"
    short = status._status(args, ctx)
    assert short != full
    args.handoff = "detailed"
    assert status._status(args, ctx) == full
    args.handoff = "auto"
    monkeypatch.setenv("SSTACK_HANDOFF", "")
    assert status._status(args, ctx) == short
    monkeypatch.delenv("SSTACK_HANDOFF")
    args.work, args.handoff = False, None
    assert status._status(args, ctx)
    args.hook = True
    monkeypatch.setattr(status, "_hook_event", lambda: {})
    assert "hookSpecificOutput" in status._status(args, ctx)
