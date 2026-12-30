"""Control checks for the next single-ticket study. No host CLI or worker programs."""
import json
import runpy
import shutil
import subprocess
import sys
import time

from conftest import REPO

SOURCE = REPO / "docs/paper/research/delivery/receipt_timer.py"
timer = runpy.run_path(str(SOURCE))


def test_receipts_need_two_ordered_calls_and_one_matching_report():
    confirmed = timer["confirmed"]
    head = "c"*40
    verify = dict(operation="verify", status=0, before=head, after=head, start_ns=50, end_ns=70)
    seal = dict(verify, operation="seal", start_ns=71, end_ns=90)
    assert confirmed([verify, seal], head, [head], 90)
    for change in ({"before": None}, {"after": "d"*40}, {"status": 1},
                   {"end_ns": 72}, {"operation": "help"}):
        assert not confirmed([dict(verify, **change), seal], head, [head], 90)
    assert not confirmed([seal, verify], head, [head], 90)
    assert not confirmed([verify, seal], head, [head], 89)
    assert not confirmed([verify, seal], head, [head, head], 90)
    assert not confirmed([verify, seal], head, ["d"*40], 90)
    assert not confirmed([verify, dict(verify, status=1), seal], head, [head], 90)
    assert timer["category"](["begin", "--ask", "verify"]) == "begin"
    assert timer["category"](["seal", "--project=x"]) == "other"


def test_timer_records_real_git_changes_without_recording_arguments(tmp_path):
    repo = tmp_path/"repo"
    repo.mkdir()
    (tmp_path/"bin").mkdir()
    (tmp_path/"workflow/bin").mkdir(parents=True)
    adapter = tmp_path/"bin/factory"
    shutil.copyfile(SOURCE, adapter)
    tool = tmp_path/"workflow/bin/factory"
    tool.write_text('#!/bin/sh\nif test "$1" = seal; then git commit -qm change --allow-empty; fi\n')
    tool.chmod(0o755)
    for args in (["init", "-q"], ["config", "user.name", "test"],
                 ["config", "user.email", "test@example.invalid"], ["config", "commit.gpgsign", "false"],
                 ["commit", "-qm", "base", "--allow-empty"]):
        subprocess.run(["git", *args], cwd=repo, check=True)
    (tmp_path/"epoch").write_text(f"{time.monotonic_ns()} 120")
    for args in (["verify", "--help"], ["verify", "sample-argument"], ["seal"]):
        subprocess.run([sys.executable, str(adapter), *args], cwd=repo, check=True)
    log = (tmp_path/"commands.jsonl").read_text()
    assert "sample-argument" not in log
    help_call, verify, seal = map(json.loads, log.splitlines())
    assert help_call["operation"] == "help" and help_call["before"] is None
    assert verify["before"] and verify["before"] == verify["after"] == seal["before"]
    assert seal["after"] and seal["before"] != seal["after"]
