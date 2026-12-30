"""Only verification under the current proven checks can authorize a local seal."""

from conftest import git
from factory_cli import binding, principle_checks
from test_land import TIMEOUT
from test_principle_checks import ready
from test_rule_handoff import PRINT, prove
from test_runs import S, T, advance, verdict


def local_change(cli, project, tmp_path):
    pid, patch = ready(cli, project, tmp_path)
    code, data, _ = cli(project, "begin", T, "--session", S, "--ask", "Fix the README example.")
    assert code == 0 and data["phase"] == "build", data
    # Documentation alone can pass without a frozen example. The new rule still applies.
    (project / "README.md").write_text("Use `print('new')`.\n", encoding="utf-8")
    git(project, "commit", "-qam", "docs: show usage")
    return pid, patch


def test_manual_pass_cannot_stand_in_for_a_proven_check(cli, project, tmp_path):
    pid, patch = local_change(cli, project, tmp_path)
    prove(cli, project, pid, patch, PRINT, ())
    assert advance(cli, project, "verify")[0] == 0
    claimed = {"check": f"principle {pid}", "command": f"grep {PRINT}", "result": "pass",
               "detail": "no added line matches"}
    code, data, _ = verdict(cli, project, tmp_path, "pass", [claimed])
    assert code == 1 and data["error"]["code"] == "unbound_verdict", data
    assert f"factory verify {T}" in data["error"]["message"]
    code, run, _ = cli(project, "run", "show", T)
    assert code == 0 and run["phase"] == "verify", run
    assert all(event["event"] != "verdict" for event in run["history"])


def test_local_seal_requires_verification_after_advice_becomes_enforced(cli, project, tmp_path):
    pid, patch = local_change(cli, project, tmp_path)
    code, data, _ = cli(project, "verify", T, "--session", S, *TIMEOUT)
    assert code == 0 and data["verdict"] == "pass" and data["principles"]["advisory"] == [pid], data
    bound = binding.latest(cli(project, "run", "show", T)[1])
    assert bound and "principles" not in bound  # Preserve the existing history when the rule is advisory.
    prove(cli, project, pid, patch, PRINT, ())
    code, data, _ = cli(project, "seal", T, "--session", S)
    assert code == 1 and data["error"]["code"] == "unbound_verdict", data
    assert f"factory verify {T}" in data["error"]["message"]
    assert cli(project, "run", "show", T)[1]["phase"] == "integrate"
    code, data, _ = cli(project, "verify", T, "--session", S, *TIMEOUT)
    assert code == 0 and (data["verdict"], data["phase"]) == ("fail", "build"), data
    failures = [(e["check"], e["detail"]) for e in data["evidence"] if e["result"] == "fail"]
    assert failures == [(f"principle {pid}", "violates at README.md:1")]


def test_command_identity_tracks_the_runner_invocation_and_ignores_proof_metadata():
    rule = {"principle": "I1", "command": "python3 -m pytest test_api.py", "proven": True,
            "proven_at": "2026-01-01T00:00:00Z", "break": "first.patch",
            "broken": {"result": "fail", "detail": "first failure"}}
    reproved = {**rule, "proven_at": "2026-01-02T00:00:00Z", "break": "second.patch",
                "broken": {"result": "fail", "detail": "second failure"}}
    changed = {**rule, "command": "python3 -m pytest test_ui.py"}
    identity = principle_checks.definitions([rule])
    assert principle_checks.definitions([reproved]) == identity
    assert principle_checks.definitions([changed]) != identity


def test_local_commit_cannot_be_split_from_the_final_rule_check(cli, project, tmp_path):
    """A caller inside a commit hook must get an immediate refusal, never wait for the commit."""
    import json
    import shlex
    import sys

    import pytest
    from conftest import CLI
    from test_land import land
    from test_rule_handoff import verified

    pytest.importorskip("fcntl")
    lane, pid, _ = verified(cli, project, tmp_path, r"print\('x'")
    report = tmp_path / "reply.json"
    program = tmp_path / "competing.py"
    program.write_text(
        "import subprocess, sys\n"
        "p = subprocess.run(sys.argv[2:], text=True, capture_output=True, timeout=10)\n"
        "with open(sys.argv[1], 'w') as f:\n"
        "    f.write(p.stdout)\n"
        "assert p.returncode == 1\n", encoding="utf-8")
    args = [sys.executable, str(program), str(report), sys.executable, str(CLI), "--project", str(project),
            "intent", "append", "--type", "note", "--supersedes", pid, "--text", "Retire the old rule."]
    hook = project / ".git" / "hooks" / "pre-commit"
    hook.parent.mkdir(exist_ok=True)
    hook.write_text("#!/bin/sh\nexec " + shlex.join(args) + "\n", encoding="utf-8")
    hook.chmod(0o755)
    code, result = land(cli, lane, "t1")
    assert code == 0 and result["landed"], result
    assert json.loads(report.read_text())["error"]["code"] == "principles_busy"
    assert cli(project, "principle", "show")[1]["enforced"][0]["principle"] == pid
    assert cli(project, "intent", "append", "--type", "note", "--supersedes", pid, "--text", "Retire the old rule.")[0] == 0
    assert not cli(project, "principle", "show")[1]["enforced"]
