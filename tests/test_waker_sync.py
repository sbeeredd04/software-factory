"""The waker syncs the queue and the pull requests before it picks, so a run only pr sync can see counts.

gh is the fake from test_land_remote; CMD is a stub that writes a file: no agent CLI runs here.
"""

from __future__ import annotations

import json

from test_pr_tend import at_merge_ready, script
from test_land_remote import view
from test_waker import LATE, stub, wait_for, wake


def test_a_pull_request_merged_elsewhere_wakes_a_session_without_a_manual_sync(cli, project, tmp_path):
    _, env, head = at_merge_ready(cli, project, tmp_path)
    script(tmp_path, **{"pr view": [json.dumps(view(head, state="MERGED")), 0]})
    command, marker = stub(tmp_path)
    data = wake(cli, project, command, {**env, **LATE})
    assert data["action"] == "launched" and data["ticket"] == "t1", data
    assert wait_for(marker)


def test_a_gh_that_fails_leaves_the_tick_picking_from_what_it_knows(cli, project, tmp_path):
    _, env, _ = at_merge_ready(cli, project, tmp_path)
    (tmp_path / "bin" / "gh").write_text("#!/bin/sh\nexit 1\n", encoding="utf-8")
    command, _ = stub(tmp_path)
    data = wake(cli, project, command, {**env, **LATE})
    assert data["action"] == "none" and "merge-ready" in data["reason"] and "synced" in data, data
