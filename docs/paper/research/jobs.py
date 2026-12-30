"""Run from the repository root with Python 3.11+ and Git.

    python3 -B docs/paper/research/jobs.py > docs/paper/research/jobs.json

Three local children share an ignored log. Two finish before measurement.
The third waits on stdin until cleanup. Both observations see the same log
and Git revision. Only the second has the reported starts and exits.
The compact event is synthetic. A receipt cannot establish liveness.
"""

import json
from pathlib import Path
import subprocess
import sys
import tempfile

from handoff import HOST, command, commit, compact, factory, require

TICKET = "label"
KEYS = ("job-wait", "job-ok", "job-error")
LOG = "results/jobs.log"
MARKER = "fixture-output-only"
CHILD = """import sys
with open(sys.argv[1], 'a') as stream:
    print(sys.argv[2], file=stream)
if sys.argv[3] == 'wait':
    print('ready', flush=True)
    sys.stdin.read(1)
else:
    sys.exit(int(sys.argv[3]))
"""


def claimed(project, *args):
    return factory(project, *args, "--session", HOST, host=HOST)


def prepare(project):
    command(project, "git", "init", "-q", "-b", "work")
    (project / ".gitignore").write_text("results/\n")
    (project / "label.txt").write_text("before\n")
    commit(project, "Starting label")
    factory(project, "setup")
    commit(project, "Set up verification")
    claimed(project, "begin", TICKET, "--lane", "fast", "--ask", "Change the label.")
    require(claimed(project, "run", "claim", TICKET)["claimed"], "missing claim")
    examples = project / ".factory" / "tickets" / TICKET / "examples"
    examples.mkdir(exist_ok=True)
    (examples / "accept-label.py").write_text(
        "from pathlib import Path\nassert Path('label.txt').read_text().strip() == 'after'\n")
    (examples / "NO_REJECT.md").write_text("One fixed label.\n")
    claimed(project, "freeze", TICKET)
    (project / "label.txt").write_text("after\n")
    require(claimed(project, "verify", TICKET)["verdict"] == "pass", "missing initial verdict")
    commit(project, "Update the label")
    (project / LOG).parent.mkdir()
    require(command(project, "git", "check-ignore", LOG) == LOG, "log is visible to Git")


def observe(project):
    record = factory(project, "run", "show", TICKET)
    context = compact(project, HOST)
    require(MARKER not in context and MARKER not in json.dumps(record), "log text entered the context or record")
    events = [e["detail"] for e in record["history"] if e["event"] == "job"]
    latest = {detail["job"]: detail for detail in events}
    exits = {k: event["exit_code"] for k, event in latest.items() if event["state"] != "started"}
    metrics = dict(clean=not command(project, "git", "status", "--porcelain"),
                   history_jobs=len(latest), receipts=len(events), reported_exits=exits,
                   starts_without_exit=len(latest) - len(exits),
                   compact_mentions=[k for k in KEYS if k in context],
                   unknown_liveness="current state unknown" in context)
    require(metrics["clean"] and f"Resume run {TICKET}" in context, "missing clean resume")
    return record, context, metrics


def measure(project, codes):
    log = project / LOG
    lock = project / ".factory" / "runs" / f"{TICKET}.lock"
    prior = (log.read_bytes(), lock.read_bytes(), command(project, "git", "rev-parse", "HEAD"))
    require(prior[0].count(MARKER.encode()) == len(KEYS), "missing job output")
    before, _, baseline = observe(project)
    require(not baseline["history_jobs"] and not baseline["compact_mentions"], "unexpected baseline receipt")
    starts = [(key, "started", None) for key in KEYS]
    outcomes = [(key, "failed" if code else "finished", code) for key, code in zip(KEYS[1:], codes, strict=True)]
    submitted = []
    for key, state, code in starts + outcomes + outcomes[:1]:
        extra = [] if code is None else ["--exit-code", str(code)]
        result = claimed(project, "run", "job", TICKET, "--job", key, "--state", state, *extra)
        submitted.append(result["recorded"])
    require(submitted == [True] * 5 + [False], "unexpected deduplication")
    after, context, measured = observe(project)
    require(measured["history_jobs"] == 3 and measured["receipts"] == 5 and measured["starts_without_exit"] == 1
            and measured["reported_exits"] == dict(zip(KEYS[1:], codes)), "unexpected job history")
    require(measured["unknown_liveness"] and measured["compact_mentions"] == [KEYS[0], KEYS[2]]
            and f"{KEYS[2]} failed (exit {codes[1]})" in context, "incorrect summary")
    other = [e for e in after["history"] if e["event"] != "job"]
    require({**after, "history": other} == before and before["claim"], "changed non-job state")
    require(any(e["event"] == "verdict" and e["detail"]["verdict"] == "pass" for e in other), "missing pass")
    require(prior == (log.read_bytes(), lock.read_bytes(), command(project, "git", "rev-parse", "HEAD")),
            "log, lease or revision changed")
    return dict(schema=1, before=baseline, after=measured, submissions=len(submitted),
                duplicates_ignored=submitted.count(False), ignored_log_retained=True,
                claim_verdict_and_revision_unchanged=True, log_text_in_record_or_hook=False)


def experiment():
    with tempfile.TemporaryDirectory() as root:
        project = Path(root).resolve()
        prepare(project)
        args = [sys.executable, "-I", "-B", "-c", CHILD, LOG, MARKER]
        with subprocess.Popen([*args, "wait"], cwd=project, env={}, stdin=subprocess.PIPE,
                              stdout=subprocess.PIPE, text=True) as waiting:
            require(waiting.stdout.readline().strip() == "ready", "child did not signal")
            codes = [subprocess.run([*args, str(n)], cwd=project, env={}, timeout=10).returncode for n in (0, 7)]
            require(codes == [0, 7], "unexpected fixture exit")
            return measure(project, codes)


if __name__ == "__main__":
    print(json.dumps(experiment(), sort_keys=True, indent=2))
