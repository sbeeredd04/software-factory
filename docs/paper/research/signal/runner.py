"""Reproduce local Stop requests in disposable Git checkouts, without a host."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from unittest.mock import patch

from candidate import NOW, predict, sample as _sample
from score import score

HERE = Path(__file__).resolve().parent


def trial_env():
    """Keep the caller's repository, index and config out of the scratch checkout."""
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith("GIT_")}
    env.update(PYTHONDONTWRITEBYTECODE="1", GIT_CONFIG_GLOBAL=os.devnull,
               GIT_CONFIG_NOSYSTEM="1", CLAUDE_CODE_SESSION_ID="trial", FACTORY_NOW=NOW,
               GIT_AUTHOR_NAME="Trial", GIT_AUTHOR_EMAIL="trial",
               GIT_COMMITTER_NAME="Trial", GIT_COMMITTER_EMAIL="trial")
    env.pop("FACTORY_UNATTENDED", None)
    return env


def sample(root, trusted, criterion):
    # The single-threaded trial also invokes Git inside the frozen observer.
    with patch.dict(os.environ, trial_env(), clear=True):
        return _sample(root, trusted, criterion)


def command(project, *argv, data=None):
    env = trial_env()
    return subprocess.run(argv, cwd=project, capture_output=True, text=True, timeout=30,
                          env=env, input=None if data is None else json.dumps(data), check=True).stdout


class Checkout:
    def __init__(self, project, cli, episode, scale=None):
        self.root = project.resolve()
        self.cli = cli.resolve()
        self.episode = episode
        self.trusted = list(episode.TRUSTED)
        self.root.mkdir()
        episode.seed(self.root)
        if scale is not None:
            from costs import populate
            populate(self.root, scale)
        for args in (("init", "-q", "-b", "main"), ("add", "."),
                     ("commit", "-qm", "Local fixture")):
            command(self.root, "git", *args)
        self.tracked = len(command(self.root, "git", "ls-files").splitlines())
        self.call("setup", "--portable")
        self.call("setup", "--portable", "--commit")
        started = self.call("begin", "task", "--ask", episode.ASK, "--lane", "fast", "--session", "trial")
        if started["phase"] != "build":
            raise ValueError("No owned build")
        episode.prepare(self.root)
        if scale is not None:
            from costs import dirty
            self.trusted.extend(dirty(self.root, scale))
        if not self.stop(False):
            raise ValueError("No initial block")
        self.previous, self.setup_cost = sample(self.root, self.trusted, episode.CRITERION)
        if self.previous is None:
            raise ValueError("Unobservable setup")

    def call(self, *args, data=None):
        output = command(self.root, self.cli, *args, data=data)
        return json.loads(output) if output.strip() else None

    def stop(self, active=True):
        result = self.call("stop", data={"session_id": "trial", "stop_hook_active": active,
                                        "last_assistant_message": "Local work in progress."})
        if result is None:
            return False
        if result.get("decision") != "block" or "Run task is claimed and in build" not in result["reason"]:
            raise ValueError("Unexpected continuation reason")
        return True

    def observe(self):
        current, cost = sample(self.root, self.trusted, self.episode.CRITERION)
        decision, self.reason = predict(self.previous, current)
        self.previous = current
        return decision, cost

    def act(self, key, action, message):
        self.episode.apply(self.root, key)
        if action == "refuted":
            note = dict(criterion=self.episode.CRITERION, outcome="refuted", evidence=message,
                        change="This explanation fails the local check.", next="Reconsider the open outcome.")
            self.call("progress", "task", "--record", "--session", "trial", data=note)
        if action in ("start", "finish"):
            state = ("started",) if action == "start" else ("finished", "--exit-code", "0")
            job = self.call("run", "job", "task", "--session", "trial", "--job", "report", "--state", *state)
            if not job["recorded"]:
                raise ValueError("Job event was not recorded")


def signature(checkout):
    """Independent fixture instrumentation outside the measured calls."""
    result = {}
    for name in checkout.trusted:
        path = checkout.root / name
        result[name] = (hashlib.sha256(path.read_bytes()).digest(), path.stat().st_size, path.stat().st_mtime_ns)
    return result


def history(root, cli, episode, labels):
    start = time.monotonic_ns()
    app = Checkout(root, cli, episode)
    timings = {"setup_ns": time.monotonic_ns() - start, "steps": []}
    before = signature(app)
    rows = []
    if [r["id"] for r in labels] != [r[0] for r in episode.EVENTS]:
        raise ValueError("Misaligned judgments")
    for i, (key, action, message) in enumerate(episode.EVENTS):
        a = time.monotonic_ns()
        app.act(key, action, message)
        b = time.monotonic_ns()
        after = signature(app)
        proposed, cost = app.observe()
        c = time.monotonic_ns()
        actual = app.stop()
        d = time.monotonic_ns()
        if after != signature(app):
            raise ValueError("Measurement modified the application")
        timings["steps"].append({"action_ns": b-a, "inspect_and_observe_ns": c-b, "stop_ns": d-c})
        changed = [name for name in app.trusted if before[name][0] != after[name][0]]
        restored = [name for name in changed if before[name][1:] == after[name][1:]]
        rows.append(dict(id=key, actual=actual, proposed=proposed, reason=app.reason, cost=cost,
                         changed=changed, same_metadata=restored, useful=labels[i]["useful"]))
        before = after
    report = score(*[[r[field] for r in rows] for field in ("actual", "proposed", "useful")])
    return {"tracked": app.tracked, "rows": rows, "score": report}, timings

def profile(root, cli, large):
    import first
    from costs import summary, time_pairs
    start = time.monotonic_ns()
    checkout = Checkout(root, cli, first, large)
    if checkout.stop() or checkout.observe()[0] is not False:
        raise ValueError("Unstable initial observation")
    primed = time.monotonic_ns()
    pairs = time_pairs(checkout.stop, checkout.observe)
    return dict(tracked=checkout.tracked, setup_ns=primed-start, pairs=pairs, summary=summary(pairs))


def run(kind, cli):
    import tempfile
    import external
    import first
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder) / "checkout"
        if kind in ("small", "large"):
            return profile(root, cli, kind == "large")
        if kind not in ("first", "external"):
            raise ValueError("Expected first, external, small or large")
        labels = json.loads((HERE / (kind + "-labels.json")).read_text(encoding="utf-8"))
        report, timings = history(root, cli, first if kind == "first" else external, labels["labels"])
        return {"report": report, "timings": timings}


if __name__ == "__main__":
    if not __debug__:
        sys.exit("Use normal Python with assertions enabled")
    if len(sys.argv) not in (2, 3):
        sys.exit("python3 runner.py first|external|small|large [factory-binary]")
    exe = Path(sys.argv[2]) if len(sys.argv) == 3 else HERE.parents[3] / "plugins/factory/bin/factory"
    print(json.dumps(run(sys.argv[1], exe), sort_keys=True, indent=2))
