"""factory stop while background tasks run: the bookkeeping still runs, the block names the tasks, and a
turn a Stop hook already continued is not blocked again for the same wait."""

from __future__ import annotations

import json

from test_land import integration
from test_unattended_session import AUTOPILOT, mark
from test_waker import LATE

TASKS = [{"id": "bash-1", "description": "pytest tests/test_x.py"}, {"id": "bash-2", "command": "npm run build"}]


def stop(cli, project, **event):
    payload = json.dumps({"session_id": AUTOPILOT, "hook_event_name": "Stop", **event})
    code, data, _ = cli(project, "stop", stdin=payload, env=LATE)
    assert code == 0, data
    return data


def test_the_heartbeat_is_written_while_background_tasks_block(cli, project):
    integration(cli, project)
    mark(cli, project)
    data = stop(cli, project, background_tasks=TASKS, stop_hook_active=False)
    assert data["decision"] == "block", data
    beat = json.loads((project / ".factory" / "autopilot" / "heartbeat.json").read_text())
    assert beat["at"] == LATE["FACTORY_NOW"], beat


def test_the_block_names_the_running_tasks(cli, project):
    data = stop(cli, project, background_tasks=TASKS, stop_hook_active=False)
    assert "pytest tests/test_x.py" in data["reason"] and "npm run build" in data["reason"], data


def test_a_turn_a_stop_hook_continued_is_not_blocked_again_for_background_tasks(cli, project):
    assert stop(cli, project, background_tasks=TASKS, stop_hook_active=True) is None
