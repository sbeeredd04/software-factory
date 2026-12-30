"""Check assignment identity at selection and start, in fresh local projects."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

CLI = Path(sys.argv[1]).resolve() / "bin" / "factory"
OLD = "Give each postcard a four digit number."
NEW = "Give each postcard a six digit number."


def probe(root, case):
    env = dict(PATH=os.environ["PATH"], HOME=str(root.parent), GIT_CONFIG_GLOBAL=os.devnull,
               GIT_CONFIG_NOSYSTEM="1", PYTHONDONTWRITEBYTECODE="1")

    def invoke(*args):
        return subprocess.run(args, cwd=root, env=env, capture_output=True, text=True, timeout=45)

    def git(*args):
        call = invoke("git", *args)
        call.check_returncode()
        return call.stdout.strip()

    def run(*args, allow=False):
        call = invoke(sys.executable, "-B", str(CLI), *args)
        if not allow:
            call.check_returncode()
        return call.returncode, json.loads(call.stdout)

    def pick(*args):
        code, data = run("next", "--session", "arrival", *args, allow=True)
        return dict(code=code, ticket=data.get("ticket"), error=data.get("error", {}).get("code"))

    def sync():
        run("queue", "sync")
        return run("queue", "sync")[1]["items"] == []

    git("init", "-q", "-b", "main")
    git("config", "user.name", "fixture")
    git("config", "user.email", "study@example.invalid")
    backlog = root / "backlog"
    backlog.mkdir()
    source = backlog / "cards.md"
    source.write_text("---\ntitle: Postcard numbering\nstatus: open\n---\n\n" + OLD + "\n")
    git("add", "backlog")
    git("commit", "-qm", "Initial scope")
    run("setup", "--portable", "--commit")
    stable = sync()
    tickets = root / ".factory" / "tickets"
    local = tickets / "stamps"
    local.mkdir()
    (local / "ticket.md").write_text("---\nkind: feature\n---\n\nList the available stamp sizes.\n")
    imported = tickets / "cards" / "ticket.md"
    original = imported.read_bytes()
    git("add", "backlog", ".factory/tickets")
    git("commit", "-qm", "Save intake and independent assignment")
    before = git("rev-parse", "HEAD")
    checks = dict(initial=stable and OLD.encode() in original and pick()["ticket"] == "cards",
                  independent=pick("--ticket", "stamps")["ticket"] == "stamps")
    out = dict(checks=checks)
    if case == "invalid_folder":
        (backlog / "notes.py").write_text("# Local utility\n")
        code, response = run("queue", "sync", allow=True)
        checks["invalid"] = code == 1 and response.get("error", {}).get("code") == "invalid_queue_dir"
        target = "stamps"
    else:
        source.write_text(source.read_text().replace(OLD, NEW))
        stable = sync()
        current = imported.read_bytes()
        checks["corrected"] = stable and NEW.encode() in current and OLD.encode() not in current
        git("add", "backlog", ".factory/tickets")
        git("commit", "-qm", "Save approved correction")
        git("restore", "--source", before, "--", ".factory/tickets/cards/ticket.md")
        checks["reverted"] = imported.read_bytes() == original and NEW in source.read_text()
        sync()
        target = "cards"
    free, focused = pick(), pick("--ticket", "cards")
    out.update(free=free, focused=focused)
    checks["skip"] = focused["code"] == 0 and focused["ticket"] is None
    checks["unrelated"] = free["code"] == 0 and free["ticket"] == "stamps"
    if case == "restored":
        git("restore", "--source", "HEAD", "--", ".factory/tickets/cards/ticket.md")
        stable = sync()
        checks["available"] = stable and imported.read_bytes() == current and pick()["ticket"] == "cards"
    code, data = run("begin", target, "--lane", "fast", "--session", "arrival", allow=True)
    out["start"] = dict(code=code, ticket=data.get("ticket"), error=data.get("error", {}).get("code"),
                        old=OLD in imported.read_text(), new=NEW in imported.read_text())
    if case == "stale":
        checks["start"] = code == 1 and bool(out["start"]["error"]) and not (root / ".factory/runs/cards.json").exists()
    else:
        checks["start"] = (code == 0 and data.get("ticket") == target and data.get("phase") == "build"
                           and data.get("created_run") is True and not data.get("created_ticket")
                           and (case != "restored" or imported.read_bytes() == current))
    out["passed"] = all(checks.values())
    return out


if __name__ == "__main__":
    results = {}
    for label in ("stale", "restored", "invalid_folder"):
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp) / "postcards"
            project.mkdir()
            try:
                results[label] = probe(project, label)
            except (OSError, ValueError, KeyError, subprocess.SubprocessError) as exc:
                results[label] = dict(passed=False, failure=type(exc).__name__)
    print(json.dumps(dict(schema=1, cases=results), sort_keys=True, indent=2))
