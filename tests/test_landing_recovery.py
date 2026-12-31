"""A lane cut between two merges must still run the first ticket's examples after recovery."""

import json
from pathlib import Path

import pytest

import conftest
from conftest import git
from test_land import TIMEOUT, finish, integration, land, record, results, settled


def begin_lane(cli, project: Path, ticket: str) -> Path:
    lane = project.parent / ticket
    git(project, "worktree", "add", "-q", "-b", f"factory/{ticket}", str(lane), "dev")
    code, data, _ = cli(lane, "begin", ticket, "--session", ticket, "--lane", "fast", "--ask", f"Add {ticket}.")
    assert code == 0, data
    files = {"accept-it.py": f"from pathlib import Path\nassert Path('{ticket}.txt').read_text() == 'new'\n",
             "NO_REJECT.md": "Nothing to refuse.\n"}
    code, data, _ = cli(lane, "ticket", "draft", ticket, "--session", ticket, stdin=json.dumps(files))
    assert code == 0, data
    code, data, _ = cli(lane, "freeze", ticket, "--before-build")
    assert code == 0, data
    return lane


def interrupt_land(cli, lane, monkeypatch, boundary):
    """Exit only the CLI child, on entry to or return from the real receipt write."""
    driver = lane.parent / "interrupt.py"
    driver.write_text(f"""
import os, runpy, sys

def interrupt(frame, event, arg):
    if (event == {boundary!r} and frame.f_code.co_name == "log_event"
            and frame.f_globals.get("__name__") == "factory_cli.runs"
            and frame.f_locals["event"] == "landed"):
        os._exit(73)

sys.setprofile(interrupt)
runpy.run_path({str(conftest.CLI)!r}, run_name="__main__")
""")
    with monkeypatch.context() as patch:
        patch.setattr(conftest, "CLI", driver)
        code, data = land(cli, lane, "price")
        assert code == 73, data


def receipts(run):
    return [entry for entry in run["history"] if entry["event"] == "landed"]


@pytest.mark.parametrize("boundary", [None, "call", "return"], ids=["ordinary", "before-receipt", "after-receipt"])
def test_recovery_after_dev_moves_keeps_the_first_landing_visible(cli, project, monkeypatch, boundary):
    integration(cli, project)
    base = git(project, "rev-parse", "dev")
    price = begin_lane(cli, project, "price")
    pack = begin_lane(cli, project, "pack")
    finish(cli, price, "price", {"price.txt": "new"})
    finish(cli, pack, "pack", {"pack.txt": "new"})

    if boundary:
        interrupt_land(cli, price, monkeypatch, boundary)
    else:
        assert land(cli, price, "price")[1]["landed"]
    first = git(project, "rev-parse", "dev")
    assert git(project, "rev-parse", "dev^1", "dev^2").split() == [base, git(price, "rev-parse", "HEAD")]
    prior = record(project, "price")
    assert prior["phase"] == ("integrate" if boundary else "done")
    assert len(receipts(prior)) == (0 if boundary == "call" else 1)

    probe = begin_lane(cli, project, "probe")
    assert git(probe, "rev-parse", "HEAD") == first
    assert land(cli, pack, "pack")[1]["landed"]
    second = git(project, "rev-parse", "dev")
    assert git(project, "rev-parse", "dev^1", "dev^2").split() == [first, git(pack, "rev-parse", "HEAD")]

    if boundary:
        code, result = land(cli, price, "price")
        assert code == 0 and result["landed"] and result["evidence"] == [], result
        expected = (first, base) if receipts(prior) else (second, second)
        assert (result["merge"], result["tip_before"]) == expected
    done = record(project, "price")
    assert done["phase"] == "done" and done.get("claim") is None
    assert len(receipts(done)) == 1
    detail = receipts(done)[0]["detail"]
    assert detail["lane_head"] == git(price, "rev-parse", "HEAD")
    if receipts(prior):
        assert receipts(done) == receipts(prior)
        assert detail["merge"] == first and detail["checks"] > 0
    else:
        assert detail["merge"] == second and detail["already"] and detail["external"]
        assert detail["checks"] == 0
    assert land(cli, price, "price")[0] == 1
    assert record(project, "price") == done
    assert git(project, "rev-parse", "dev") == second and settled(project)
    assert not (project / ".factory/cache/land.json").exists()

    (probe / "probe.txt").write_text("new")
    (probe / "price.txt").write_text("broken")
    code, verdict, _ = cli(probe, "verify", "probe", "--session", "probe", *TIMEOUT)
    assert code == 0, verdict
    checks = results(verdict["evidence"])
    assert checks[".factory/tickets/probe/examples/accept-it.py"] == "pass"
    assert checks["regress pack"] == "skipped"
    assert checks.get("regress price/examples/accept-it.py") == "fail", checks
    assert verdict["verdict"] == "fail"
