"""Single-retry holdout. Run once per plugin using a new interpreter and disposable repositories."""
from hashlib import sha256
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
LIMIT = 165
CUE = "Print the curtain cue on page seven."
COSTUME = "Group costume tags by dressing room."
FOYER = "Count occupied seats in the balcony."


def read(path):
    return path.read_bytes() if path.is_file() else b""


def digest(data):
    return sha256(data).hexdigest() if data else None


def history(mode):
    started = monotonic_ns()
    checks, calls, evidence = {}, [], {}
    try:
        with TemporaryDirectory() as home:
            root = Path(home) / "theatre"
            root.mkdir()
            index = root / ".factory/queue/state.json"
            source = root / "backlog"
            source.mkdir()
            env = dict(HOME=home, PATH=os.environ["PATH"], GIT_CONFIG_GLOBAL=os.devnull,
                       GIT_CONFIG_NOSYSTEM="1", PYTHONDONTWRITEBYTECODE="1")

            def call(*args, fault=False, git=False):
                start = monotonic_ns()
                remaining = LIMIT - (start - START) / 1e9
                if remaining <= 0:
                    raise TimeoutError
                runenv = dict(env)
                if fault:
                    runenv["FACTORY_FAULT"] = "kill:.factory/queue/state.json"
                prefix = ["git"] if git else [sys.executable, "-B", str(CLI)]
                p = subprocess.run([*prefix, *args], cwd=root, capture_output=True, env=runenv,
                                   timeout=min(20, remaining))
                record = dict(action=" ".join(args), git=git, injected=fault, exit=p.returncode,
                              start_ns=start - started, elapsed_ns=monotonic_ns() - start)
                calls.append(record)
                if git:
                    if p.returncode:
                        raise RuntimeError("git")
                    return
                data = json.loads(p.stdout) if p.stdout.strip() else {}
                record["error"] = data.get("error", {}).get("code")
                return p.returncode, data

            def write(name, title, text, extra=""):
                (source / (name + ".md")).write_text(
                    f"---\ntitle: {title}\nstatus: open\n{extra}---\n\n{text}\n", encoding="utf-8")

            def ticket(name):
                return root / ".factory/tickets" / name / "ticket.md"

            def selected(name):
                rc, data = call("next", "--ticket", name)
                return data.get("ticket") if not rc and "ticket" in data else "command-error"

            def commit(message):
                call("add", "-A", git=True)
                call("commit", "--allow-empty", "-qm", message, git=True)

            call("init", "-q", "-b", "main", git=True)
            call("config", "user.name", "test", git=True)
            call("config", "user.email", "test@example.invalid", git=True)
            write("balcony", "Seat occupancy", FOYER)
            commit("Initial programme")
            checks["setup"] = call("setup", "--portable", "--commit")[0] == 0
            checks["seeded"] = call("queue", "sync")[0] == 0
            initial = read(index)
            seed = read(ticket("balcony"))
            write("curtain", "Stage manager", CUE)
            write("wardrobe", "Costume inventory", COSTUME)
            crash, _ = call("queue", "sync", fault=True)
            cue = read(ticket("curtain"))
            tags = read(ticket("wardrobe"))
            evidence.update(preexisting_index=digest(initial), interrupted_index=digest(read(index)),
                            cue=digest(cue), tags=digest(tags))
            checks["crash_boundary"] = (crash == -signal.SIGKILL and bool(initial) and initial == read(index)
                                        and CUE.encode() in cue and COSTUME.encode() in tags)
            if mode == "prerequisite":
                write("curtain", "Stage manager", "Print the curtain cue on page nine.", "after: [rehearsal]\n")
            elif mode == "withdrawn":
                (source / "curtain.md").unlink()
            elif mode == "annotation":
                with ticket("curtain").open("ab") as output:
                    output.write(b"\nHand correction: omit the cue until confirmed.\n")
            pending = read(ticket("curtain"))
            evidence["before_retry"] = selected("curtain")
            if mode != "fresh":
                checks["no_stale_offer"] = evidence["before_retry"] is None
            retry, _ = call("queue", "sync")
            checks["retry_succeeded"] = retry == 0
            rc, snapshot = call("queue", "show")
            entries = snapshot.get("items", {})
            counts = {name: sum(evt.get("event") == "imported" for evt in item.get("history", []))
                      for name, item in entries.items()}
            evidence.update(imports=counts, current_index=digest(read(index)),
                            current_cue=digest(read(ticket("curtain"))))
            needed = ("balcony", "wardrobe", "curtain") if mode == "fresh" else ("balcony", "wardrobe")
            checks["ownership_once"] = rc == 0 and all(
                entries.get(k, {}).get("imported") is True and counts.get(k) == 1 for k in needed)
            checks["prior_work_intact"] = bool(seed) and seed == read(ticket("balcony"))
            checks["sibling_intact"] = tags == read(ticket("wardrobe")) and bool(tags)
            if mode == "fresh":
                checks["unchanged"] = pending == read(ticket("curtain"))
                rc, data = call("queue", "pull")
                checks["cursor_current"] = rc == 0 and data.get("items") == []
            elif mode in ("annotation", "withdrawn"):
                checks["retained_for_reconciliation"] = read(ticket("curtain")) == pending
            commit("Preserve the intake snapshot")
            evidence["cue_selected"] = selected("curtain")
            evidence["sibling_selected"] = selected("wardrobe")
            checks["sibling_eligible"] = evidence["sibling_selected"] == "wardrobe"
            if mode == "fresh":
                checks["cue_eligible"] = evidence["cue_selected"] == "curtain"
                target = "curtain"
            else:
                checks["blocked"] = evidence["cue_selected"] is None
                claim, _ = call("queue", "claim", "curtain")
                checks["declined_claim"] = claim == 1
                attempt, err = call("begin", "curtain", "--session", "first", "--lane", "fast")
                checks["declined_start"] = attempt == 1 and bool(err.get("error", {}).get("code"))
                target = "wardrobe"
            rc, result = call("begin", target, "--session", "second", "--lane", "fast")
            evidence["start_target"] = target
            expected = CUE if target == "curtain" else COSTUME
            checks["usable_start"] = (rc == 0 and result.get("ticket") == target
                                      and ("> " + expected).encode() in read(ticket(target)))
            if mode in ("annotation", "withdrawn"):
                checks["preserved_after_start"] = read(ticket("curtain")) == pending
    except Exception as exc:
        checks["completed"] = False
        evidence["failure"] = type(exc).__name__
    return dict(checks=checks, passed=all(checks.values()), evidence=evidence, calls=calls,
                offset_ns=started - START, elapsed_ns=monotonic_ns() - started)


if __name__ == "__main__":
    print(json.dumps({k: history(k) for k in ("fresh", "prerequisite", "withdrawn", "annotation")},
                     sort_keys=True, indent=2))
