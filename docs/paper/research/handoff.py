"""Compare scoped selection with a session focus across simulated handoffs.

    python3 -B docs/paper/research/handoff.py > docs/paper/research/handoff.json

Python 3.11+ and Git. Every command runs in a disposable local repository with
synthetic identities. We replay SessionStart and Stop events against the CLI.
The fixture controls progress in both arms independently of what next suggests.
This measures routing and hook outputs. No host, model or live compaction runs.
"""
from __future__ import annotations

from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

CLI = Path(__file__).resolve().parents[3] / "plugins" / "factory" / "bin" / "factory"
GOAL, STEP = "m-goal", "n-base"
HOST, WORKER, OTHER = "host-1", "host-2", "host-3"
EARLY, NOW = "2026-01-01T00:00:00Z", "2026-01-01T00:05:00Z"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def command(project, *args, host=None, event=None, alone=False, at=NOW):
    env = dict(PATH=str(Path(sys.executable).parent) + os.pathsep + os.environ["PATH"],
               HOME=str(project.parent), GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull,
               GIT_AUTHOR_NAME="fixture", GIT_COMMITTER_NAME="fixture",
               GIT_AUTHOR_EMAIL="fixture", GIT_COMMITTER_EMAIL="fixture",
               PYTHONDONTWRITEBYTECODE="1", FACTORY_NOW=at)
    if host:
        env["CLAUDE_CODE_SESSION_ID"] = host
    if alone:
        env["FACTORY_UNATTENDED"] = "1"
    result = subprocess.run(args, cwd=project, env=env, input=json.dumps(event) if event else "",
                            capture_output=True, text=True, timeout=45)
    require(result.returncode == 0, f"command failed {args[-2:]} {result.stdout[-300:]} {result.stderr[-300:]}")
    require("factory stop:" not in result.stderr, "Stop allowed after an internal error")
    return result.stdout.strip()


def factory(project, *args, **options):
    raw = command(project, sys.executable, "-B", str(CLI), "--project", str(project), *args, **options)
    return json.loads(raw) if raw else None


def commit(project, message):
    command(project, "git", "add", "-A")
    command(project, "git", "commit", "-qm", message)


def setup(project):
    project.mkdir()
    command(project, "git", "init", "-q", "-b", "work")
    for name in ("first", "second"):
        (project / f"{name}.txt").write_text("before\n", encoding="utf-8")
    commit(project, "Starting files")
    factory(project, "setup")
    # Imported tickets are inputs. All claims, phases and verdicts go through the CLI.
    for ticket, text in [(STEP, "Change the first label."), (GOAL, f"---\nafter: [{STEP}]\n---\nChange the second label.")]:
        folder = project / ".factory" / "tickets" / ticket
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "ticket.md").write_text(text + "\n", encoding="utf-8")
    commit(project, "Import assignment and prerequisite")


def worker(project, *args):
    return factory(project, *args, "--session", WORKER, host=WORKER)


def finish(project, ticket, name):
    """A fixed intervention. The same worker makes the same edit in each arm."""
    example = project / ".factory" / "tickets" / ticket / "examples"
    example.mkdir(exist_ok=True)
    (example / "accept-label.py").write_text(
        f"from pathlib import Path\nassert Path('{name}.txt').read_text().strip() == 'after'\n", encoding="utf-8")
    (example / "NO_REJECT.md").write_text("One fixed label.\n", encoding="utf-8")
    worker(project, "freeze", ticket)
    (project / f"{name}.txt").write_text("after\n", encoding="utf-8")
    verdict = worker(project, "verify", ticket, "--timeout", "15")
    require(verdict["verdict"] == "pass", "verification failed")
    commit(project, f"Update {name} label")
    for phase in ("report", "done"):
        moved = worker(project, "run", "advance", ticket, phase)
        require(moved["phase"] == phase, "unexpected phase")
    worker(project, "run", "release", ticket)


def next_ticket(project, host, *extra):
    return factory(project, "next", *extra, "--session", host, host=host)["ticket"]


def compact(project, host):
    event = dict(session_id=host, source="compact", cwd=str(project), hook_event_name="SessionStart")
    response = factory(project, "status", "--hook", event=event, host=host)["hookSpecificOutput"]
    require(response["hookEventName"] == "SessionStart", "wrong hook event")
    return response["additionalContext"]


def stop(project):
    event = dict(session_id=HOST, cwd=str(project), hook_event_name="Stop", stop_hook_active=False,
                 last_assistant_message="Work checkpoint recorded.")
    response = factory(project, "stop", event=event, host=HOST, alone=True)
    require(response is None or response["decision"] == "block", "unexpected Stop response")
    return response["reason"] if response else ""


def trial(project, distractor, focused):
    if distractor:
        base = command(project, "git", "rev-parse", "HEAD")
        factory(project, "run", "create", distractor, "--branch", "other-work", "--base-sha", base, at=EARLY)
    worker(project, "begin", STEP, "--lane", "fast")
    worker(project, "run", "release", STEP)
    if focused:
        factory(project, "focus", "--ticket", GOAL, "--session", HOST, host=HOST)
    first = next_ticket(project, HOST, *(() if focused else ("--ticket", GOAL)))
    require(first == STEP, "assignment did not start at the prerequisite")
    require(factory(project, "focus", "--session", HOST, host=HOST)["ticket"] == (GOAL if focused else None),
            "unexpected persistent target")
    require(factory(project, "focus", "--session", OTHER, host=OTHER)["ticket"] is None,
            "assignment leaked to another session")
    observations = {}
    for state, target in (("ready", STEP), ("held", None), ("unblocked", GOAL), ("finished", None)):
        if state == "held":
            worker(project, "run", "claim", STEP)
        elif state == "unblocked":
            finish(project, STEP, "first")
        elif state == "finished":
            worker(project, "begin", GOAL, "--lane", "fast")
            finish(project, GOAL, "second")
        context = compact(project, HOST)
        choice = next_ticket(project, HOST)
        outsider = next_ticket(project, OTHER)
        expected = distractor or target
        require(outsider == expected, "other session lost the ordinary queue")
        require(choice == (target if focused else expected), f"unexpected resumed selection at {state}")
        why = stop(project)
        require(bool(why) == (choice is not None) and (not why or choice in why),
                f"stop and next differ at {state}: {why}")
        reminder = f"factory next --ticket {GOAL}" in context
        require(reminder == focused, "compact reminder differs from requested scope")
        observations[state] = dict(reminder=reminder, selected_unrelated=bool(distractor and choice == distractor),
                                  continued_unrelated=bool(distractor and distractor in why),
                                  continued=bool(why), matched_assignment=choice == target,
                                  other_session_kept_queue=outsider == expected)
    restored = None
    if focused:
        factory(project, "focus", "--clear", "--session", HOST, host=HOST)
        restored = next_ticket(project, HOST) == distractor and f"factory next --ticket {GOAL}" not in compact(project, HOST)
        require(restored, "clearing focus failed to restore queue")
    return first == STEP, observations, restored


def summarize(trials):
    """One observation at each of four states per project copy. States within a copy are paired."""
    stages = {}
    all_states = Counter()
    for state in ("ready", "held", "unblocked", "finished"):
        counts = Counter()
        for _, observations, _ in trials:
            counts.update({key: int(value) for key, value in observations[state].items()})
        counts["observations"] = len(trials)
        stages[state] = counts
        all_states.update(counts)
    return dict(projects=len(trials), started_at_prerequisite=sum(t[0] for t in trials),
                cleared_to_original_queue=sum(t[2] for t in trials) if trials[0][2] is not None else None,
                all_states=all_states, by_state=stages)


def experiment():
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp).resolve()
        setup(root / "seed")
        results = {}
        with ThreadPoolExecutor(max_workers=3) as workers:
            # IDs sort before and after both assignment tickets. Creation time stays earlier.
            for scope, focused in (("one_shot", False), ("focus", True)):
                trials = []
                for i, older in enumerate(("a-other", "z-other", None)):
                    project = shutil.copytree(root / "seed", root / f"{scope}-{i}")
                    trials.append(workers.submit(trial, project, older, focused))
                rows = [t.result() for t in trials]
                results[scope] = dict(older_unrelated=summarize(rows[:2]), empty_other_queue=summarize(rows[2:]))
    return dict(schema=1, arms=results,
                states=dict(ready="Prerequisite is available.", held="Another session holds the prerequisite.",
                            unblocked="Prerequisite passed and finished. Goal is available.",
                            finished="Both tickets passed and finished."),
                measures="One compact hook, bare next and unattended Stop per state. A reminder names the scoped "
                         "next command. Continued means Stop blocked. The correct pick when held or finished is null. "
                         "Other-session picks are checked against the ordinary queue. CLI observations only.")


if __name__ == "__main__":
    print(json.dumps(experiment(), sort_keys=True, indent=2))
