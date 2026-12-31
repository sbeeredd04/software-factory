"""Compare sender signals against the outgoing commit in an independent clone."""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

TICKET = ".factory/tickets/fare/ticket.md"
PROMISES = {
    "fare.py": "available",
    "absent.md": "missing",
    TICKET: "local_only",
    "reviewed.md": "available",
    "before.md": "missing",
    "after.md": "available",
    "staged.md": "local_only",
    "removed.md": "available",
    "original.json": "available",
    "replacement.json": "local_only",
}


def replay(root, baseline, candidate):
    src, fresh = root / "sender", root / "recipient"
    src.mkdir()
    env = {"PATH": os.environ["PATH"], "HOME": str(root), "GIT_CONFIG_NOSYSTEM": "1",
           "PYTHONDONTWRITEBYTECODE": "1", "GIT_TERMINAL_PROMPT": "0"}

    def run(*cmd, cwd=src):
        return subprocess.check_output(cmd, cwd=cwd, env=env, text=True).strip()

    def git(*args, cwd=src):
        return run("git", *args, cwd=cwd)

    def cli(*args, exe=baseline):
        return json.loads(run(sys.executable, str(exe), *args))

    git("init", "-q", "-b", "main")
    git("config", "user.name", "fixture")
    git("config", "user.email", "fixture.invalid")
    (src / ".gitignore").write_text("/.factory/tickets/\n")
    (src / "fare.py").write_text("print(2)\n")
    (src / "original.json").write_text("2\n")
    (src / "before.md").write_text("Keep the existing fare.\n")
    (src / "removed.md").write_text("Original tariff.\n")
    git("add", ".")
    git("commit", "-qm", "feat: quote a fare")
    cli("setup", "--portable")
    cli("config", "set-checks", "--test", "python3 fare.py")
    cli("setup", "--commit")
    cli("begin", "fare", "--session", "owner", "--lane", "fast", "--ask", "Private fare notes")
    cli("run", "release", "fare", "--session", "owner")
    git("check-ignore", "-q", TICKET)
    git("mv", "before.md", "after.md")
    (src / "fare.py").write_text('print(\'{"fare": 2}\')\n')
    (src / "reviewed.md").write_text("Run python3 fare.py. Replace the bare 2 with an object holding fare 2.\n")
    git("add", "fare.py", "reviewed.md")
    git("commit", "-qm", "feat: label the fare")
    (src / "replacement.json").write_text('{"fare": 2}\n')
    (src / "scratch.md").write_text("Unrelated\n")
    (src / "staged.md").write_text("Pending\n")
    git("add", "staged.md")
    git("rm", "-q", "removed.md")
    head = git("rev-parse", "HEAD")
    git("clone", "-q", "--no-local", str(src), str(fresh))
    assert git("rev-parse", "HEAD", cwd=fresh) == head
    truth = [(fresh / p).is_file() for p in PROMISES]
    assert truth[:2] == [True, False]
    assert truth == [state == "available" for state in PROMISES.values()]
    sender = [(src / p).is_file() for p in PROMISES]
    assert sender == [state != "missing" and p != "removed.md" for p, state in PROMISES.items()]
    result = json.loads(run(sys.executable, "fare.py", cwd=fresh))
    assert result != json.loads((fresh / "original.json").read_text())
    assert result == json.loads((src / "replacement.json").read_text()) == {"fare": 2}

    def score(label, predictions):
        pairs = list(zip(truth, predictions, strict=True))
        misses = sum(pred and not found for found, pred in pairs)
        noise = sum(found and not pred for found, pred in pairs)
        print(label, "omissions", misses, "of 5, false warnings", noise, "of 5")

    assignment = cli("assignment")
    assert not assignment["available"] and not assignment["invalid_handoffs"]
    assert not assignment["faults"] and "files" not in assignment
    print("baseline inventory fields", sorted(assignment))
    score("assignment (no specific alerts)", [True] * len(truth))
    score("sender filesystem", sender)
    score("index", [bool(git("ls-files", "--", p)) for p in PROMISES])
    score("HEAD lookup", [bool(git("ls-tree", "HEAD", "--", p)) for p in PROMISES])
    if candidate:
        args = [arg for path in PROMISES for arg in ("--check-file", path)]
        report = cli("assignment", *args, exe=candidate)
        assert report["revision"] == head
        assert not any(p in json.dumps(report) for p in (*PROMISES, "scratch.md", "Private fare notes"))
        rows = report["files"]
        assert [r["index"] for r in rows] == list(range(1, len(truth) + 1))
        states = [r["state"] for r in rows]
        score("explicit check", [s == "available" for s in states])
        assert states == list(PROMISES.values())


if __name__ == "__main__":
    if len(sys.argv) not in (2, 3):
        sys.exit("usage: python3 replay.py BASELINE_SSTACK [CANDIDATE_SSTACK]")
    with tempfile.TemporaryDirectory() as temp:
        replay(Path(temp).resolve(), Path(sys.argv[1]).resolve(),
               Path(sys.argv[2]).resolve() if len(sys.argv) == 3 else None)
