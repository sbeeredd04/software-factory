"""Exercise real advisory locks in independent workers against a fixed clock."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import subprocess
import sys

import pytest

from conftest import CLI, git

fcntl = pytest.importorskip("fcntl")
A = {"CLAUDE_CODE_SESSION_ID": "host-a"}
B = {"CLAUDE_CODE_SESSION_ID": "host-b"}
NOW = "2026-01-01T00:00:00Z"


def start(cli, root: Path, ticket="x", *, unattended=False):
    assert cli(root, "run", "create", ticket, "--branch", "main", "--base-sha", git(root, "rev-parse", "HEAD"))[0] == 0
    env = {**A, "FACTORY_UNATTENDED": "1"} if unattended else A
    assert cli(root, "run", "claim", ticket, "--session", "worker", env=env)[0] == 0
    return root / ".factory" / "runs" / f"{ticket}.lock"


def attach(project, handle, *, label="worker", host=A, ticket="x"):
    fd = handle.fileno()
    run = subprocess.run(
        [sys.executable, str(CLI), "--project", str(project), "recovery", ticket,
         "--watch", str(fd), "--session", label],
        cwd=project, env={**os.environ, "CLAUDE_CODE_SESSION_ID": "", **host, "FACTORY_NOW": NOW},
        pass_fds=(fd,), text=True, capture_output=True, timeout=20,
    )
    return json.loads(run.stdout)


def bind(project, handle, **kwargs):
    fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
    result = attach(project, handle, **kwargs)
    assert result.get("status") == "held", result
    return result["watch_id"]


def inspect(cli, project, *args):
    code, data, _ = cli(project, "recovery", "x", *args, env=B)
    assert code == 0, data
    return data


def rejected(cli, project, watch):
    code, data, _ = cli(project, "recovery", "x", "--expire", watch, env=B)
    assert code == 1 and data["error"]["code"] == "recovery_refused", data


def test_worker_termination_waits_for_the_last_writer_and_only_expires_that_lease(cli, project):
    path = start(cli, project, unattended=True)
    sibling = start(cli, project, "other")
    original = sibling.read_bytes()
    record = path.with_suffix(".json").read_bytes()
    (project / "in-progress.txt").write_text("do not lose this")
    workers = []
    try:
        with path.open("rb") as handle:
            watch = bind(project, handle)
            for _ in range(2):
                workers.append(subprocess.Popen(
                    [sys.executable, "-c", "import time; time.sleep(45)"], pass_fds=(handle.fileno(),)
                ))
        for worker in workers:
            assert inspect(cli, project)["status"] == "held"
            rejected(cli, project, watch)
            worker.kill()
            worker.wait(timeout=10)
    finally:
        for worker in workers:
            if worker.poll() is None:
                worker.kill()
                worker.wait(timeout=10)
    assert inspect(cli, project)["status"] == "released"
    assert inspect(cli, project, "--expire", watch)["status"] == "expired"
    assert sibling.read_bytes() == original
    assert path.with_suffix(".json").read_bytes() == record
    assert (project / "in-progress.txt").read_text() == "do not lose this"
    # Expiry grants nothing, including the right to work beside an unrelated live checkout owner.
    assert cli(project, "run", "claim", "x", "--session", "next", env=B)[1]["error"]["code"] == "checkout_in_use"
    assert cli(project, "run", "release", "other", "--session", "worker", env=A)[0] == 0
    result = cli(project, "run", "claim", "x", "--session", "next", env=B)[1]
    assert result["taken_over"] and result["claim"]["unattended"]
    assert cli(project, "run", "release", "x", "--session", "worker", env=A)[0] == 1


def test_owner_session_and_existing_lock_are_required(cli, project):
    path = start(cli, project)
    assert inspect(cli, project)["status"] == "unwatched"
    with path.open("rb") as handle:
        assert attach(project, handle)["error"]["code"] == "recovery_refused"
        fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        for args in ({"host": B}, {"host": {}}, {"label": "other"}):
            assert attach(project, handle, **args)["error"]["code"] == "recovery_refused"
        with path.open("rb") as separate:
            assert attach(project, separate)["error"]["code"] == "recovery_refused"
        with (project / "README.md").open("rb") as other:
            assert attach(project, other)["error"]["code"] == "recovery_refused"
    rejected(cli, project, "fake")


def test_same_timestamp_renewal_and_rebinding_fence_an_old_monitor(cli, project):
    path = start(cli, project)
    with path.open("rb") as handle:
        first = bind(project, handle)
        assert attach(project, handle)["error"]["code"] == "recovery_refused"
    original = path.read_bytes()
    assert cli(project, "run", "claim", "x", "--session", "worker", env=A)[0] == 0
    assert path.read_bytes() == original
    assert inspect(cli, project)["status"] == "unwatched"
    rejected(cli, project, first)
    with path.open("rb") as handle:
        second = bind(project, handle)
    assert first != second
    rejected(cli, project, first)
    assert inspect(cli, project, "--expire", second)["status"] == "expired"
    rejected(cli, project, second)


def test_pending_jobs_and_missing_witness_fail_closed(cli, project):
    path = start(cli, project)
    with path.open("rb") as handle:
        watch = bind(project, handle)
    args = ("run", "job", "x", "--session", "worker", "--job", "compile")
    assert cli(project, *args, "--state", "started", env=A)[0] == 0
    assert inspect(cli, project)["status"] == "pending_jobs"
    rejected(cli, project, watch)
    assert cli(project, *args, "--state", "finished", "--exit-code", "0", env=A)[0] == 0
    assert inspect(cli, project)["status"] == "released"
    path.with_name(f".x.{watch}.guard").unlink()
    rejected(cli, project, watch)
    assert inspect(cli, project)["status"] == "unwatched"


def test_two_recovery_observers_expire_the_lease_only_once(cli, project):
    path = start(cli, project)
    with path.open("rb") as handle:
        watch = bind(project, handle)
    with ThreadPoolExecutor(max_workers=2) as pool:
        futures = [pool.submit(cli, project, "recovery", "x", "--expire", watch, env=B) for _ in range(2)]
        answers = sorted(f.result(timeout=20) for f in futures)
    assert [code for code, _, _ in answers] == [0, 1]
    assert answers[0][1]["status"] == "expired"
    assert answers[1][1]["error"]["code"] == "recovery_refused"
    assert cli(project, "run", "claim", "x", "--session", "next", env=B)[1]["taken_over"]
    rejected(cli, project, watch)
    assert json.loads(path.read_text())["host_session"] == "host-b"


def test_witness_for_an_old_claim_is_not_a_witness_for_a_new_owner(cli, project):
    path = start(cli, project)
    with path.open("rb") as handle:
        watch = bind(project, handle)
        assert cli(project, "run", "release", "x", "--session", "worker", env=A)[0] == 0
        assert inspect(cli, project)["status"] == "unclaimed"
        assert cli(project, "run", "claim", "x", "--session", "worker", env=B)[0] == 0
        assert attach(project, handle, host=B)["error"]["code"] == "recovery_refused"
    assert inspect(cli, project)["status"] == "unwatched"
    rejected(cli, project, watch)
