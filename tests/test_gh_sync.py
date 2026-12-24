"""gh calls cannot hang the waker, and a gh that fails keeps what the last sync knew.

Every gh call has a timeout (remote.GH_TIMEOUT, FACTORY_GH_TIMEOUT here); a timeout is reported in the
waker's synced like other failures. A pull request gh failed to answer for keeps its last entry instead of
turning UNKNOWN. gh is the fake from test_land_remote, or a stub that hangs; no agent CLI runs here.
"""

from __future__ import annotations

import json
import time

from test_authority import UNATTENDED
from test_pr_tend import at_merge_ready, script
from test_waker import LATE, stub, wake


def test_a_hung_gh_times_out_and_the_tick_reports_it(cli, project, tmp_path):
    _, env, _ = at_merge_ready(cli, project, tmp_path)
    (tmp_path / "bin" / "gh").write_text("#!/bin/sh\nsleep 30\necho '{}'\n", encoding="utf-8")
    command, _ = stub(tmp_path)
    started = time.monotonic()
    data = wake(cli, project, command, {**env, **LATE, "FACTORY_GH_TIMEOUT": "1"})
    assert time.monotonic() - started < 20, data
    assert data["synced"]["prs"] == "failed: gh_timeout", data


def test_a_gh_that_exits_non_zero_keeps_the_last_entry(cli, project, tmp_path):
    _, env, _ = at_merge_ready(cli, project, tmp_path)
    code, first, _ = cli(project, "pr", "sync", env={**env, **UNATTENDED})
    assert code == 0 and first["prs"][0]["state"] == "OPEN", first
    script(tmp_path, **{"pr view": ["", 1]})
    code, again, _ = cli(project, "pr", "sync", env={**env, **UNATTENDED})
    assert code == 0 and again["prs"] == first["prs"] and again["kept"] == ["t1"], again
    stored = json.loads((project / ".factory" / "autopilot" / "prs.json").read_text(encoding="utf-8"))
    assert stored["prs"]["t1"]["state"] == "OPEN", stored
