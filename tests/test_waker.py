"""The re-waker: a heartbeat from the unattended session's hooks, and a tick that relaunches it.

`factory autopilot wake --command CMD` launches CMD (detached, FACTORY_UNATTENDED=1, in the project)
only when the heartbeat is stale, `next` has work, and today's wake cap is not spent.
`factory autopilot waker --print launchd|loop` prints the schedule for the director to install;
nothing here loads it. CMD is a stub that writes a file: no agent CLI runs in these tests.
"""

from __future__ import annotations

import json
import os
import plistlib
import signal
import subprocess
import time
from pathlib import Path
from types import SimpleNamespace

from test_authority import UNATTENDED
from test_land import integration, start
from test_unattended_session import AUTOPILOT, guard, mark

EARLY = {"FACTORY_NOW": "2026-01-01T00:00:00Z"}
LATE = {"FACTORY_NOW": "2026-01-01T01:00:00Z"}


def stub(tmp_path: Path) -> tuple[str, Path]:
    marker = tmp_path / "woken.txt"
    script = tmp_path / "stub.sh"
    script.write_text(f'printf "%s %s\\n" "$FACTORY_UNATTENDED" "$PWD" >> "{marker}"\n', encoding="utf-8")
    return f"sh {script}", marker


def wait_for(path: Path) -> str:
    for _ in range(50):
        if path.is_file() and path.read_text():
            return path.read_text()
        time.sleep(0.1)
    return ""


def wake(cli, project: Path, command: str, env: dict, *extra: str) -> dict:
    code, data, _ = cli(project, "autopilot", "wake", "--command", command, *extra, env=env, tty=True)
    assert code == 0, data
    return data


def with_work(cli, project: Path) -> None:
    integration(cli, project)
    start(cli, project, "t1", "test -f built.txt")


def beat(cli, project: Path, env: dict) -> None:
    payload = json.dumps({"hook_event_name": "SessionStart", "session_id": AUTOPILOT, "source": "startup"})
    assert cli(project, "status", "--hook", stdin=payload, env={**UNATTENDED, **env})[0] == 0


def test_a_fresh_heartbeat_means_no_wake(cli, project, tmp_path):
    with_work(cli, project)
    command, marker = stub(tmp_path)
    beat(cli, project, EARLY)
    data = wake(cli, project, command, {"FACTORY_NOW": "2026-01-01T00:05:00Z"})
    assert (data["action"], data["reason"]) == ("none", "alive"), data
    time.sleep(0.5)
    assert not marker.exists()


def test_inside_claude_code_a_short_stale_window_is_ignored(cli, project, tmp_path):
    with_work(cli, project)
    command, marker = stub(tmp_path)
    beat(cli, project, {"FACTORY_NOW": "2026-01-01T00:55:00Z"})
    for tty, env in (("claude", {}), (True, {"CLAUDECODE": "1"})):
        code, data, _ = cli(project, "autopilot", "wake", "--command", command, "--stale-minutes", "0", tty=tty,
                            env={**LATE, **env})
        assert code == 0 and (data["action"], data["reason"]) == ("none", "alive"), data
    time.sleep(0.5)
    assert not marker.exists()


def test_a_stale_heartbeat_with_work_launches_the_command_unattended_once(cli, project, tmp_path):
    with_work(cli, project)
    command, marker = stub(tmp_path)
    beat(cli, project, EARLY)
    data = wake(cli, project, command, LATE)
    assert data["action"] == "launched" and data["ticket"] == "t1", data
    assert wait_for(marker).split()[0] == "1"
    again = wake(cli, project, command, {"FACTORY_NOW": "2026-01-01T01:01:00Z"})
    assert (again["action"], again["reason"]) == ("none", "alive"), again


def test_no_work_means_no_wake(cli, project, tmp_path):
    integration(cli, project)
    command, marker = stub(tmp_path)
    data = wake(cli, project, command, LATE)
    assert data["action"] == "none" and data["reason"].startswith("no work"), data
    time.sleep(0.5)
    assert not marker.exists()


def test_the_daily_wake_cap_stops_a_crash_loop(cli, project, tmp_path):
    with_work(cli, project)
    command, marker = stub(tmp_path)
    assert wake(cli, project, command, LATE, "--max-per-day", "1", "--stale-minutes", "1")["action"] == "launched"
    data = wake(cli, project, command, {"FACTORY_NOW": "2026-01-01T02:00:00Z"}, "--max-per-day", "1",
                "--stale-minutes", "1")
    assert data["action"] == "none" and data["reason"].startswith("wake cap"), data


def test_the_stop_hook_beats_for_an_unattended_session(cli, project):
    integration(cli, project)
    mark(cli, project)
    payload = json.dumps({"session_id": AUTOPILOT, "hook_event_name": "Stop", "stop_hook_active": False})
    cli(project, "stop", stdin=payload, env=LATE)
    beat_file = project / ".factory" / "autopilot" / "heartbeat.json"
    assert json.loads(beat_file.read_text())["at"] == LATE["FACTORY_NOW"]


def test_the_launchd_schedule_runs_the_tick_and_is_only_printed(cli, project, tmp_path):
    integration(cli, project)
    command, _ = stub(tmp_path)
    code, data, _ = cli(project, "autopilot", "waker", "--print", "launchd", "--interval", "600", "--command", command)
    assert code == 0, data
    plist = plistlib.loads(data["text"].encode())
    args = plist["ProgramArguments"]
    assert plist["StartInterval"] == 600 and args[args.index("autopilot") + 1] == "wake", plist
    assert args[args.index("--command") + 1] == command and str(project) in args
    assert "PATH" in plist["EnvironmentVariables"] and data["loaded"] is False


def test_the_loop_schedule_is_valid_shell(cli, project, tmp_path):
    integration(cli, project)
    code, data, _ = cli(project, "autopilot", "waker", "--print", "loop", "--interval", "300")
    assert code == 0, data
    assert "sleep 300" in data["text"] and "autopilot wake" in data["text"] and "--max-turns 200" in data["text"]
    assert "--command" not in data["text"]  # the default is built at each tick, with the fuel left as budget
    script = tmp_path / "loop.sh"
    script.write_text(data["text"], encoding="utf-8")
    assert subprocess.run(["sh", "-n", str(script)]).returncode == 0


def test_unattended_the_guard_denies_scheduling_itself(cli, project):
    integration(cli, project)
    mark(cli, project)
    for command in ("launchctl load ~/Library/LaunchAgents/x.plist", "launchctl bootstrap gui/501 x.plist",
                    "crontab job.txt"):
        assert guard(cli, project, command, AUTOPILOT), command


def test_an_unattended_process_cannot_run_the_tick(cli, project, tmp_path):
    with_work(cli, project)
    mark(cli, project)
    command, marker = stub(tmp_path)
    for env in ({"CLAUDE_CODE_SESSION_ID": AUTOPILOT, **LATE}, {**UNATTENDED, **LATE}):
        code, data, _ = cli(project, "autopilot", "wake", "--command", command, "--stale-minutes", "0", env=env)
        assert code == 1 and data["error"]["code"] == "wake_refused", data
    time.sleep(0.5)
    assert not marker.exists()


def test_inside_claude_code_the_tick_wants_a_terminal(cli, project, tmp_path):
    with_work(cli, project)
    command, marker = stub(tmp_path)
    code, data, _ = cli(project, "autopilot", "wake", "--command", command, env={"CLAUDECODE": "1", **LATE}, stdin="")
    assert code == 1 and data["error"]["code"] == "wake_refused", data
    time.sleep(0.5)
    assert not marker.exists()


def test_the_ancestor_walk_finds_claude_and_stops_at_init(monkeypatch):
    from factory_cli import waker

    def table(chain):
        def run(args, **_kwargs):
            return subprocess.CompletedProcess(args, 0, chain[int(args[-1])], "")
        return run
    monkeypatch.setattr(waker.os, "getppid", lambda: 30)
    monkeypatch.setattr(waker.subprocess, "run", table({30: "20 /bin/zsh\n", 20: "1 /usr/bin/login\n"}))
    assert waker._under_claude() is False
    monkeypatch.setattr(waker.subprocess, "run", table({30: "20 /bin/zsh\n", 20: "10 claude\n"}))
    assert waker._under_claude() is True


def test_the_schedule_runs_the_tick_without_a_terminal_outside_claude_code(project, monkeypatch):
    from conftest import PLUGIN
    from factory_cli import autopilot, waker
    from factory_cli.common import Context, FactoryError

    for name in ("CLAUDECODE", "FACTORY_UNATTENDED", "CLAUDE_CODE_SESSION_ID"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setattr(autopilot, "terminal", lambda: False)
    monkeypatch.setattr(waker, "wake", lambda *_args, **_kw: {"action": "none", "reason": "reached"})
    args = SimpleNamespace(command=None, stale_minutes=20, max_per_day=24, max_turns=200)
    ctx = Context(project=project, plugin_root=PLUGIN)
    monkeypatch.setattr(waker, "_under_claude", lambda: False)
    assert waker._tick(args, ctx)["reason"] == "reached"
    monkeypatch.setattr(waker, "_under_claude", lambda: True)
    try:
        waker._tick(args, ctx)
    except FactoryError as exc:
        assert exc.code == "wake_refused"
    else:
        raise AssertionError("the tick ran under a claude ancestor without a terminal")


def test_unattended_the_guard_denies_the_tick(cli, project):
    integration(cli, project)
    mark(cli, project)
    for command in ("factory autopilot wake --command 'gh pr merge 1'",
                    "sh -c 'plugins/factory/bin/factory autopilot wake --stale-minutes 0'"):
        assert "wake" in (guard(cli, project, command, AUTOPILOT) or ""), command


def test_no_second_launch_while_the_last_launched_session_lives(cli, project, tmp_path):
    with_work(cli, project)
    first = wake(cli, project, "sleep 30", LATE)
    try:
        assert first["action"] == "launched", first
        second = wake(cli, project, "sleep 30", {"FACTORY_NOW": "2026-01-01T03:00:00Z"})
        assert (second["action"], second["reason"]) == ("none", "previous launch alive"), second
    finally:
        os.killpg(first["pid"], signal.SIGKILL)


def test_a_dead_launchs_process_group_is_reaped_before_the_next_launch(cli, project, tmp_path):
    with_work(cli, project)
    child = tmp_path / "child.pid"
    command = f"sh -c 'sleep 300 & echo $! > {child}'"
    first = wake(cli, project, command, LATE)
    assert first["action"] == "launched", first
    orphan = int(wait_for(child).strip())
    os.kill(orphan, 0)  # the tool child outlives its parent
    second = wake(cli, project, "true", {"FACTORY_NOW": "2026-01-01T01:05:00Z"})  # fresh: reap, no launch
    for _ in range(50):
        try:
            os.kill(orphan, 0)
        except ProcessLookupError:
            break
        time.sleep(0.1)
    else:
        os.kill(orphan, signal.SIGKILL)
        raise AssertionError(f"the dead launch's child still runs: {second}")
    assert second.get("reaped") is True and second["action"] == "none", second
    state = json.loads((project / ".factory" / "autopilot" / "waker.json").read_text(encoding="utf-8"))
    assert "last_pid" not in state, state  # reaped once: a pid the system reuses later is never signalled
