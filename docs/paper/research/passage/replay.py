"""Exercise local authority and product behavior. No agent, remote or private example needed."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
DRIVER = HERE.parents[3] / "plugins/factory/bin/sstack"


def run(directory, *command, data=None, session=None, expected=0):
    env = {k: v for k, v in os.environ.items() if not k.startswith(("GIT_", "CLAUDE_", "FACTORY_"))}
    env.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1", GIT_ALLOW_PROTOCOL="file",
               PYTHONDONTWRITEBYTECODE="1")
    if session:
        env.update(CLAUDE_SESSION_ID=session, CLAUDE_CODE_SESSION_ID=session)
    result = subprocess.run(command, cwd=directory, env=env, capture_output=True, text=True,
                            input=json.dumps(data) if data is not None else "", timeout=20)
    if result.returncode != expected:
        raise RuntimeError((command, result.returncode, result.stdout, result.stderr))
    return result.stdout.strip()


def transfer(root):
    sender = root / "sender"
    sender.mkdir()

    def git(*args):
        return run(sender, "git", *args)

    def cli(owner, *args, data=None, error=None, cwd=sender):
        result = json.loads(run(cwd, sys.executable, "-B", DRIVER, *args, session=owner,
                                expected=int(error is not None), data=data))
        if error:
            assert result["error"]["code"] == error and "brief" not in result
        return result

    git("init", "-q", "-b", "main")
    git("config", "user.name", "Replay")
    git("config", "user.email", "replay@example.invalid")
    (sender / "app.py").write_bytes((HERE / "base.py.src").read_bytes())
    git("add", "app.py")
    git("commit", "-qm", "feat: count tools")
    cli("first", "setup", "--portable", "--commit")
    base = git("rev-parse", "HEAD")
    brief = dict(objective="Report tools available to lend.", criteria=["Only positive counts."],
                 protected=["Keep the ordinary counts."], remaining=["Add the new option."],
                 next="Check how repairs affect the default count.")
    cli("first", "begin", "update", "--lane", "fast", "--session", "first",
        "--base-sha", base, "--ask", brief["objective"])

    def assignment(owner, *args, **kwargs):
        return cli(owner, "assignment", "update", "--session", owner, *args, **kwargs)

    cli_record = assignment("first", "--record", data=brief)
    assert cli_record["recorded"] and not assignment("first")["local_stale"]
    assert assignment("first", "--export")["brief"] == brief
    cli("first", "run", "release", "update", "--session", "first")
    assignment("first", "--export", error="not_claimed")
    cli("second", "run", "claim", "update", "--session", "second")
    view = assignment("second")
    assert view["execution"] == "owned" and view["local_stale"]
    assert view["run"]["progress"]["count"] == 0 and view["revision"] == base
    assignment("second", "--export", error="stale_assignment")
    assignment("second", "--record", data=brief)
    assert assignment("second", "--export")["brief"] == brief
    note = dict(criterion=brief["protected"][0], outcome="observed",
                evidence="Local observation kept out of the portable brief.",
                change="The default includes repairs.", next="Use the public example.")
    cli("second", "progress", "update", "--record", "--session", "second", data=note)
    view = assignment("second")
    assert view["run"]["progress"]["count"] == 1 and view["revision"] == base and view["local_stale"]
    assignment("second", "--export", error="stale_assignment")
    reviewed = dict(brief, next="Check the new option against the public inventory.")
    assignment("second", "--record", data=reviewed)
    out = assignment("second", "--export")
    assert out == dict(schema=1, revision=base, ticket="update", brief=reviewed)
    target = sender / "sstack-handoffs/update.json"
    target.parent.mkdir(exist_ok=True)
    target.write_text(json.dumps(out), encoding="utf-8")
    git("add", "sstack-handoffs/update.json")
    git("commit", "-qm", "docs: carry the approved product contract")
    git("clone", "--no-local", "-q", "--single-branch", str(sender), str(root / "fresh"))
    view = assignment("third", cwd=root / "fresh")
    assert view["portable_tree_matches"] and view["portable"] == out
    assert view["run"] is None and view["local"] is None and "local_ticket" not in view
    assert view["execution"] == "unconfirmed"
    print("Reclaim and progress separately invalidate export. A fresh clone inherits no run.")


def products(root):
    cases = json.loads((HERE / "checks.json").read_text())["cases"]
    for name in ("base", "maple", "pine"):
        (root / "app.py").write_bytes((HERE / (name + ".py.src")).read_bytes())
        source = root / "inventory.json"
        for _, rows, default, available in cases:
            raw = (" \n" + json.dumps(rows, indent=3, ensure_ascii=False) + "\r\n").encode()
            for flags, expected in (([], default), (["--lendable"], available)):
                source.write_bytes(raw)
                absent = name == "base" and bool(flags)
                output = run(root, sys.executable, "-B", "app.py", source, *flags, expected=2 if absent else 0)
                assert source.read_bytes() == raw
                if not absent:
                    pairs = json.loads(output, object_pairs_hook=list)
                    assert len(pairs) == len(expected) and dict(pairs) == expected
                    assert all(type(count) is int for _, count in pairs)
        print(name, "default preserved, option", "absent" if name == "base" else "verified")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Enable assertions to replay the checks.")
    with tempfile.TemporaryDirectory() as tmp:
        transfer(Path(tmp))
        products(Path(tmp))
