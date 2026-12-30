"""The re-waker's headless runs: budget flags from the remaining fuel, and the run's own cost.

The default command passes --max-budget-usd from the fuel left (run and day caps) and reads
total_cost_usd from the --output-format json result, which replaces the Stop hook's transcript
estimate for that session. A stub named claude on PATH stands in for the CLI: none runs here.
"""

from __future__ import annotations

import json
import os
import time
from pathlib import Path

from test_authority import grant
from test_fuel import HOST, ROOMY, claimed, entry, fuel, stop

LATER = {"FACTORY_NOW": "2026-12-14T11:00:00Z"}
LATER2 = {"FACTORY_NOW": "2026-12-14T11:01:00Z"}


def fake_claude(tmp_path: Path, cost: float) -> tuple[dict, Path]:
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    args = tmp_path / "args.txt"
    script = bin_dir / "claude"
    result = json.dumps({"type": "result", "session_id": HOST, "total_cost_usd": cost})
    script.write_text(f"#!/bin/sh\nprintf '%s\\n' \"$@\" > '{args}'\nprintf '%s\\n' '{result}'\n", encoding="utf-8")
    script.chmod(0o755)
    return {"PATH": f"{bin_dir}{os.pathsep}{os.environ['PATH']}"}, args


def tick(cli, project: Path, env: dict) -> dict:
    code, data, _ = cli(project, "autopilot", "wake", env=env, tty=True)
    assert code == 0, data
    return data


def settled(project: Path) -> None:
    folder = project / ".factory" / "autopilot" / "results"
    for _ in range(50):
        files = list(folder.glob("*.json")) if folder.is_dir() else []
        if files and all(f.read_text().strip() for f in files):
            time.sleep(0.3)
            return
        time.sleep(0.1)


def test_the_default_headless_run_gets_a_budget_from_the_fuel_left(cli, project, tmp_path):
    lane = claimed(cli, project)
    grant(project, ROOMY)
    stop(cli, lane, tmp_path / "t.jsonl", [entry("m1")])  # 24 USD estimated
    path, args = fake_claude(tmp_path, 3.0)
    data = tick(cli, project, {**LATER, **path})
    assert data["action"] == "launched", data
    for _ in range(50):
        if args.is_file() and args.read_text():
            break
        time.sleep(0.1)
    sent = args.read_text().splitlines()
    assert sent[0] == "-p" and sent[sent.index("--output-format") + 1] == "json", sent
    assert sent[sent.index("--max-budget-usd") + 1] == "976.00", sent
    assert sent[sent.index("--max-turns") + 1] == "200" and "--permission-prompts" in sent, sent


def test_the_runs_reported_cost_replaces_the_sessions_estimate(cli, project, tmp_path):
    lane = claimed(cli, project)
    grant(project, ROOMY)
    stop(cli, lane, tmp_path / "t.jsonl", [entry("m1")])
    assert fuel(cli, project)["runs"]["t1"]["usd"] == 24.0
    path, _ = fake_claude(tmp_path, 3.0)
    assert tick(cli, project, {**LATER, **path})["action"] == "launched"
    settled(project)
    tick(cli, project, {**LATER2, **path})
    data = fuel(cli, project)
    assert data["runs"]["t1"]["usd"] == 3.0 and data["days"]["2026-12-14"]["usd"] == 3.0, data
    assert data["sessions"][HOST] == {"usd": 3.0, "estimate": False}, data
    tick(cli, project, {**LATER2, **path})
    assert fuel(cli, project)["runs"]["t1"]["usd"] == 3.0


def test_no_launch_once_the_days_fuel_is_spent(cli, project, tmp_path):
    lane = claimed(cli, project)
    grant(project, "[authority]\nspend_cap_run_usd = 1000.0\nspend_cap_day_usd = 5.0\n")
    stop(cli, lane, tmp_path / "t.jsonl", [entry("m1")])
    path, args = fake_claude(tmp_path, 3.0)
    data = tick(cli, project, {**LATER, **path})
    assert data["action"] == "none" and data["reason"].startswith("fuel spent"), data
    time.sleep(0.3)
    assert not args.exists()


def test_a_run_no_stop_hook_charged_still_pays_its_cost_to_its_ticket(cli, project, tmp_path):
    claimed(cli, project)
    grant(project, ROOMY)
    path, _ = fake_claude(tmp_path, 3.0)
    assert tick(cli, project, {**LATER, **path})["action"] == "launched"
    settled(project)
    tick(cli, project, {**LATER2, **path})
    data = fuel(cli, project)
    assert data["runs"]["t1"]["usd"] == 3.0 and data["days"]["2026-12-14"]["usd"] == 3.0, data
