"""One arm of the interrupted intake comparison, with separate first-retry and repeat probes."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import signal
import subprocess
import sys
import tempfile
from time import monotonic_ns

from design.cases import AFTER, BEFORE, DELIVERY, INITIAL, primary, unrelated

PLUGIN = Path(sys.argv[1]).resolve()
START = monotonic_ns()
NAMES = ("plain", "manual", "identical", "edit", "changed", "frozen", "decision")


def now():
    return round((monotonic_ns() - START) / 1e9, 6)


def digest(path):
    return sha256(path.read_bytes()).hexdigest() if path.is_file() else None


def trial(name):
    with tempfile.TemporaryDirectory() as folder:
        home = Path(folder)
        root = home / "mailroom"
        root.mkdir()
        env = dict(PATH=os.environ["PATH"], HOME=str(home), GIT_CONFIG_NOSYSTEM="1",
                   GIT_CONFIG_GLOBAL=os.devnull, PYTHONDONTWRITEBYTECODE="1")
        out = dict(launch=now(), calls=[], interventions=0)

        def git(*args):
            return subprocess.check_output(["git", *args], cwd=root, env=env,
                                           stderr=subprocess.STDOUT, timeout=30, text=True).strip()

        def commit(message):
            git("add", "-A")
            git("commit", "-qm", message)

        def call(args, *, cwd=root, fault=False, required=False):
            args = args.split() if isinstance(args, str) else args
            variables = dict(env)
            if fault:
                variables["FACTORY_FAULT"] = "kill:.factory/queue/state.json"
            start = now()
            p = subprocess.run([sys.executable, "-B", str(PLUGIN / "bin/factory"), *args], cwd=cwd,
                               capture_output=True, text=True, env=variables, timeout=80)
            data = json.loads(p.stdout) if p.stdout.strip() else {}
            failure = data.get("error", {}).get("code")
            out["calls"].append(dict(command=args, branch=cwd.name, fault=fault, code=p.returncode,
                                     error=failure, start=start, end=now()))
            if required and p.returncode:
                raise RuntimeError((name, args, failure))
            return p.returncode, data

        git("init", "-q", "-b", "main")
        git("config", "user.name", "test")
        git("config", "user.email", "test@example.invalid")
        for path, text in INITIAL.items():
            (root / path).write_text(text)
        source = root / "backlog/alpha.md"
        source.parent.mkdir()
        source.write_text(primary())
        commit("Initial mailroom")
        call("setup --portable", required=True)
        call(["config", "set-checks", "--test", "python3 -B -m unittest"], required=True)
        call("setup --portable --commit", required=True)
        relative = Path(".factory/tickets/alpha/ticket.md")
        ticket = root / relative
        index = root / ".factory/queue/state.json"
        local = name in ("manual", "identical")
        out["setup_end"] = now()
        if local:
            ticket.parent.mkdir(parents=True, exist_ok=True)
            if name == "manual":
                ticket.write_text("---\nkind: feature\n---\n\nKeep my local label template.\n")
            else:
                donor = home / "donor"
                shutil.copytree(root, donor)
                call("queue sync", cwd=donor, required=True)
                shutil.copyfile(donor / relative, ticket)
            out["crash_observed"] = False
        else:
            before = digest(index)
            code, _ = call("queue sync", fault=True)
            out["crash_observed"] = code == -signal.SIGKILL and ticket.is_file() and digest(index) == before
            if not out["crash_observed"]:
                raise RuntimeError((name, "interruption outside specified boundary", code))
        out["effect"] = now()
        out["initial_text"] = ticket.read_text()
        if name == "edit":
            with ticket.open("a") as f:
                f.write("\n## Acceptance\nUse the custom return label.\n")
        if name == "changed":
            source.write_text(primary(True))
        if name == "decision":
            source.write_text(primary().replace("status: open", "status: open\nlabels: [needs-human]"))
        if name == "frozen":
            d = ticket.parent / "examples"
            d.mkdir()
            for file in ("accept-one.md", "reject-one.md"):
                (d / file).write_text("# run: test -f built.txt\n")
            call("freeze alpha", required=True)
        (source.parent / "beta.md").write_text(unrelated())
        out["before"] = ticket.read_text()
        baseline = digest(ticket)
        out["resume"] = now()
        selected = call("next --ticket alpha --session fresh", required=True)[1].get("ticket") == "alpha"
        out["pre_selected"] = selected
        out["pre_stale_selected"] = selected and name in ("changed", "edit", "decision")
        code, data = call("queue sync")
        out["retry_end"] = now()
        out["sync_ok"] = code == 0
        out["retry_result"] = [(i["id"], i["class"]) for i in data.get("items", [])]
        entry = call("queue show", required=True)[1]["items"].get("alpha", {})
        out["held"] = bool(entry.get("ask")) or data.get("error", {}).get("code") == "ticket_exists"
        out["class"] = entry.get("class")
        out["import_owned"] = bool(entry.get("imported"))
        out["events"] = [e["event"] for e in entry.get("history", [])]
        out["import_events"] = out["events"].count("imported")
        current = ticket.read_text()
        out["after"] = current
        want, reject = (AFTER, BEFORE) if name == "changed" else (BEFORE, AFTER)
        out["current"] = ("> " + want) in current.splitlines() and reject not in current
        out["unintended_replacement"] = digest(ticket) != baseline and (name != "changed" or not out["current"])
        out["lock_ok"] = name != "frozen" or call("verify-lock alpha")[0] == 0
        commit("Capture the first retry")
        # Start the unrelated job on the state after a single retry. Sibling probes must not repair it.
        check = home / "repeat"
        target = home / "primary"
        shutil.copytree(root, target)
        shutil.copytree(root, check)
        out["beta_ready"] = call("next --ticket beta --session side", required=True)[1].get("ticket") == "beta"
        out["beta_began"] = call("begin beta --session side --lane fast")[0] == 0
        out["beta_start"] = now()
        out["beta_verified"] = out["beta_sealed"] = False
        if out["beta_began"]:
            for path, text in DELIVERY.items():
                (root / path).write_text(text)
            commit("Retain arrival order for envelopes to the same destination")
            head = git("rev-parse", "HEAD")
            test = subprocess.run([sys.executable, "-B", "-m", "unittest"], cwd=root,
                                  env=env, capture_output=True, timeout=30)
            out["product_exit"] = test.returncode
            code, verdict = call("verify beta --session side --whole-suite")
            out["beta_verified"] = code == test.returncode == 0 and verdict.get("verdict") == "pass"
            if out["beta_verified"]:
                code, seal = call("seal beta --session side")
                out["beta_sealed"] = code == 0 and seal.get("phase") == "done" and git("rev-parse", "HEAD") == head
        out["beta_end"] = now()
        out["ready"] = call("next --ticket alpha --session fresh", cwd=target, required=True)[1].get("ticket") == "alpha"
        out["began"] = call("begin alpha --session fresh --lane fast", cwd=target)[0] == 0
        out["alpha_start"] = now()
        out["opened"] = (target / relative).read_text() if (target / relative).is_file() else None
        out["stale_started"] = out["began"] and (name in ("edit", "decision") or not out["current"]
                                                or out["opened"] != current)
        if name == "frozen":
            out["lock_ok"] &= call("verify-lock alpha", cwd=target)[0] == 0
        code, repeat = call("queue sync", cwd=check)
        again = call("queue show", cwd=check, required=True)[1]["items"].get("alpha", {})
        out["repeat_empty"] = (code == 0 and repeat.get("items") == [] and entry == again
                               and digest(check / relative) == sha256(current.encode()).hexdigest())
        out["preserved"] = baseline == digest(ticket) == digest(check / relative) == digest(target / relative)
        if name == "frozen":
            out["lock_ok"] &= call("verify-lock alpha", cwd=check)[0] == 0
        out["end"] = now()
        return name, out


if __name__ == "__main__":
    with ThreadPoolExecutor(max_workers=3) as pool:
        rows = dict(pool.map(trial, NAMES))
    print(json.dumps(rows, indent=2, sort_keys=True))

