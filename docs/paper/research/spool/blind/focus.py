"""Hold out two focused, interrupted intake histories for a reef census application."""
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import monotonic_ns


CLI = Path(sys.argv[1]).resolve() / "bin" / "factory"
START = monotonic_ns()


def history(available):
    offset = monotonic_ns()
    checks, calls = {}, []
    evidence = {"offset_ns": offset - START, "calls": calls}

    try:
        with TemporaryDirectory() as sandbox:
            root = Path(sandbox) / "reef"
            root.mkdir()
            env = dict(HOME=sandbox, PATH=os.environ["PATH"], GIT_CONFIG_NOSYSTEM="1",
                       GIT_CONFIG_GLOBAL=os.devnull, PYTHONDONTWRITEBYTECODE="1")

            def run(*args, git=False, interrupt=False):
                timed = monotonic_ns()
                budget = 105 - (timed - START) / 1e9
                if budget <= 0:
                    raise TimeoutError
                opts = env.copy()
                if interrupt:
                    opts["FACTORY_FAULT"] = "kill:.factory/queue/state.json"
                prefix = ["git"] if git else [sys.executable, "-B", str(CLI)]
                result = subprocess.run([*prefix, *args], env=opts, cwd=root, capture_output=True,
                                        timeout=min(16, budget), text=True)
                record = dict(git=git, command=list(args), fault=interrupt, exit=result.returncode,
                              start_ns=timed - offset, elapsed_ns=monotonic_ns() - timed)
                calls.append(record)
                if git:
                    if result.returncode:
                        raise RuntimeError("git")
                    return
                data = json.loads(result.stdout) if result.stdout.strip() else {}
                record["error"] = data.get("error", {}).get("code")
                if "ticket" in data:
                    record["selected"] = data["ticket"]
                return result.returncode, data

            def item(name, title, text, after=""):
                edge = f"after: [{after}]\n" if after else ""
                body = f"---\ntitle: {title}\nstatus: open\n{edge}---\n\n{text}\n"
                (backlog / (name + ".md")).write_text(body, encoding="utf-8")

            def selection(*args):
                code, data = run("next", *args)
                return data["ticket"] if code == 0 and "ticket" in data else "command failed"

            def commit(label):
                run("add", "-A", git=True)
                run("commit", "-qm", label, git=True)

            run("init", "-q", "-b", "main", git=True)
            run("config", "user.name", "test", git=True)
            run("config", "user.email", "test@example.invalid", git=True)
            backlog = root / "backlog"
            backlog.mkdir()
            item("atlas", "Survey atlas", "Show the census chart for each reef.", "panel")
            item("panel", "Transect panel", "Combine species totals and survey depths.", "depth, totals")
            item("totals", "Fish observations", "Count the fish in each species.",
                 "" if available else "taxonomy")
            item("badges", "Diver badges", "Display the volunteer initials on each badge.")
            commit("Define reef census views")
            checks["setup"] = run("setup", "--portable", "--commit")[0] == 0
            checks["initial_sync"] = run("queue", "sync")[0] == 0
            code, snapshot = run("queue", "show")
            keys = ("atlas", "panel", "totals", "badges")
            checks["known_work"] = code == 0 and all(
                snapshot["items"][key].get("imported") is True for key in keys)
            expected = "totals" if available else None
            evidence["before"] = selection("--ticket", "atlas")
            checks["baseline_focus"] = evidence["before"] == expected
            state = root / ".factory/queue/state.json"
            original = state.read_bytes()
            item("depth", "Depth scale", "Mark the survey depth in metres.")
            code, _ = run("queue", "sync", interrupt=True)
            path = root / ".factory/tickets/depth/ticket.md"
            checks["interrupted_after_publication"] = (
                code == -signal.SIGKILL and state.read_bytes() == original and path.is_file()
                and "Mark the survey depth in metres." in path.read_text())
            commit("Save the interrupted observation")
            evidence["ordinary"] = selection()
            evidence["focused"] = selection("--ticket", "atlas")
            evidence["intermediate"] = selection("--ticket", "panel")
            checks["unrelated_available"] = evidence["ordinary"] == "badges"
            checks["focus"] = evidence["focused"] == expected
            checks["nested_focus"] = evidence["intermediate"] == expected
            checks["pending_not_selected"] = selection("--ticket", "depth") is None
            for key in ("atlas", "panel", "depth"):
                code, data = run("queue", "claim", key)
                checks[key + "_claim_refused"] = code == 1 and bool(data.get("error", {}).get("code"))
            target = "totals" if available else "badges"
            code, data = run("begin", target, "--session", "census", "--lane", "fast")
            checks["eligible_start"] = code == 0 and data.get("ticket") == target
    except Exception as exc:
        evidence["failure"] = type(exc).__name__
        checks["completed"] = False
    evidence["elapsed_ns"] = monotonic_ns() - offset
    return {"checks": checks, "passed": all(checks.values()), "evidence": evidence}


if __name__ == "__main__":
    print(json.dumps({"available": history(True), "waiting": history(False)}, sort_keys=True, indent=2))
