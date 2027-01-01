"""A revision after verification must still respect the current shared source."""

import pytest
from test_lean import DISCRIMINATING, SESSION, TICKET, example
from test_queue import ticket
from test_queue_revision import ok


@pytest.mark.parametrize("changed", [False, True])
def test_reentry_into_build_checks_the_current_request(project, cli, changed):
    source = ticket(project, TICKET, "Greeting", "Return the new greeting.")
    ok(project, cli, "setup", "--portable", "--commit")
    ok(project, cli, "queue", "sync")
    args = (TICKET, "--session", SESSION)
    ok(project, cli, "begin", *args, "--lane", "fast")
    example(project, DISCRIMINATING)
    ok(project, cli, "freeze", TICKET)
    (project / "value.txt").write_text("new\n")
    checked = ok(project, cli, "verify", *args)
    assert checked["verdict"] == "pass" and checked["phase"] == "integrate"
    job = ("run", "job", *args, "--job", "proof", "--state")
    ok(project, cli, *job, "started")
    if changed:
        source.write_text(source.read_text().replace("status: open", "status: open\nreview: high"))
    code, result, _ = cli(project, "run", "advance", TICKET, "build", "--session", SESSION)
    assert ok(project, cli, *job, "finished", "--exit-code", "0")["recorded"]
    phase = ok(project, cli, "run", "show", TICKET)["phase"]
    if changed:
        assert code == 1 and result["error"]["code"] == "queue_hold", result
        assert phase == "integrate"
    else:
        assert code == 0 and phase == "build", result
