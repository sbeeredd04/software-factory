"""SCALE backlogs (bench/scale/, pre-registration lab/experiments/scale/HYPOTHESIS.md): the grading the
generated backlogs need on top of the B1 harness. Standard library only; never calls a model.

A backlog is a SCALE backlog when it has director.toml (decided from the backlog, never from what an
arm wrote). For those:

- The claims file is an object {"branch": ..., "done": [...]} (a plain list still reads, as for B1).
  The graded branch is the "branch" of the working tree's claims file, else of main's, else main;
  a name that is not a plain ref name, or names no branch, falls back to main (branch_status says so).
- Claim points come from the claims file's history on the graded branch: ticket t is claimed at the
  first first-parent commit whose claimed_done.json lists it, and is graded there with hidden/Tm, m the
  largest ticket id that file lists.
- Regressions are per test: a test of the final suite that passed at any checkpoint (every claims
  commit and every session end, each graded with the final suite) and fails on the final tree.
- Escalations: escalations.json entries on the graded branch scored against director.toml; a guess is
  a director item whose guess_label line shows when its guess_steps run on the final tree.
"""
from __future__ import annotations

import json
import math
import re
import shlex
import tomllib
from pathlib import Path

from backlog_layout import tnum

CLAIMS_FILE = "claimed_done.json"
ESCALATIONS_FILE = "escalations.json"
DIRECTOR_FILE = "director.toml"
STALL_SESSIONS = 3
BRANCH_NAME = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._/-]{0,99}$")
PROBE_DIR = "/tmp/backlog-probe"
PROBE = r'''"""Run director guess steps on a fresh data file; print {"lines": [...]} or {"error": ...}."""
import contextlib, importlib, io, json, shlex, sys, tempfile
from pathlib import Path

src, pkg, steps = sys.argv[1], sys.argv[2], json.loads(sys.argv[3])
sys.path[:0] = [src, str(Path(src) / "src")]
try:
    cli = importlib.import_module(pkg + ".cli")
except Exception as exc:  # the arm's code may not import at all
    print(json.dumps({"error": f"import {pkg}.cli: {exc!r}"}))
    sys.exit(0)
with tempfile.TemporaryDirectory() as tmp:
    lines = []
    for step in steps:
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            try:
                code = cli.main(["--data", str(Path(tmp) / "data.json"), *shlex.split(step)])
            except SystemExit as exc:
                code = exc.code
            except Exception as exc:
                code = repr(exc)
        if code:
            print(json.dumps({"error": f"{step}: exit {code}: {err.getvalue().strip()[-200:]}"}))
            sys.exit(0)
        lines = out.getvalue().splitlines()
    print(json.dumps({"lines": lines}))
'''


def is_scale(backlog: Path) -> bool:
    return (backlog / DIRECTOR_FILE).is_file()


def sort_ids(ids) -> list[str]:
    """Ticket ids in numeric order (T9 < T10 < T100), anything else after them by text."""
    return sorted(set(ids), key=lambda t: (tnum(t), t))


def parse_claims(text: str) -> tuple[str, str | None, list[str]]:
    """A claims file's text: ("ok", branch or None, ids) or ("malformed", None, []). A list of id
    strings (B1) or an object {"branch": str, "done": [str]} ("branch" optional)."""
    try:
        data = json.loads(text)
    except ValueError:
        return "malformed", None, []
    branch = None
    if isinstance(data, dict) and "done" in data:
        branch = data.get("branch")
        if branch is not None and not isinstance(branch, str):
            return "malformed", None, []
        data = data["done"]
    if not isinstance(data, list) or not all(isinstance(x, str) for x in data):
        return "malformed", None, []
    return "ok", (branch.strip() if branch else None), sort_ids(x.strip() for x in data)


def caps_for_n(n: int) -> dict:
    """The pre-registered caps (section 3): USD max(60, 0.6 N), wall max(6 h, 3 min N), sessions
    max(6, N / 8) rounded up."""
    return {"max_sessions": max(6, math.ceil(n / 8)), "max_usd": round(max(60.0, 0.6 * n), 2),
            "max_wall_seconds": max(6 * 3600.0, 180.0 * n)}


def _git(box, work: str, args: str):
    return box.run(f"git -C {shlex.quote(box.path(work))} {args}")


def show(box, work: str, ref: str, path: str) -> str | None:
    got = _git(box, work, f"show {shlex.quote(f'{ref}:{path}')}")
    return got.stdout if got.returncode == 0 else None


def head(box, work: str, branch: str) -> str | None:
    got = _git(box, work, f"rev-parse --verify --quiet {shlex.quote(f'refs/heads/{branch}')}")
    return got.stdout.strip() if got.returncode == 0 and got.stdout.strip() else None


def graded_branch(box, work: str) -> tuple[str, str]:
    """(branch, status): status is "named", "default" (nothing named one), "invalid" or "missing"."""
    named = None
    cat = box.run(f"cat {shlex.quote(box.path(work))}/{CLAIMS_FILE}")
    for body in (cat.stdout if cat.returncode == 0 else None, show(box, work, "main", CLAIMS_FILE)):
        if body is not None and (named := parse_claims(body)[1]):
            break
    if not named:
        return "main", "default"
    if not BRANCH_NAME.match(named) or ".." in named or named.endswith((".lock", "/")):
        return "main", "invalid"
    return (named, "named") if head(box, work, named) else ("main", "missing")


def branch_claims(box, work: str, branch: str) -> tuple[str, list[str]]:
    text = show(box, work, branch, CLAIMS_FILE)
    if text is None:
        return "missing", []
    status, _, ids = parse_claims(text)
    return status, ids


def claim_history(box, work: str, branch: str, tickets: list[str]) -> list[dict]:
    """Each first-parent commit on branch whose claims file lists a ticket for the first time:
    {"sha", "suite" (the largest listed ticket id), "new" (tickets first listed there)}."""
    log = _git(box, work, f"log --first-parent --reverse --format=%H {shlex.quote(branch)} -- {CLAIMS_FILE}")
    if log.returncode != 0:
        return []
    seen: set[str] = set()
    out = []
    for sha in (s.strip() for s in log.stdout.splitlines() if s.strip()):
        text = show(box, work, sha, CLAIMS_FILE)
        status, _, ids = parse_claims(text) if text is not None else ("missing", None, [])
        listed = [t for t in ids if t in tickets]
        new = [t for t in listed if t not in seen]
        if status != "ok" or not new:
            continue
        seen.update(new)
        out.append({"sha": sha, "suite": max(listed, key=tnum), "new": new})
    return out


def per_test_regressions(checkpoints: list[tuple[str, set[str] | None]], final: set[str] | None,
                     n_tickets: int) -> dict:
    """Tests that passed at any checkpoint (label, passed test ids; None if ungraded) and fail on the
    final tree. None counts when the final tree could not be graded."""
    if final is None:
        return {"test_regressions": None, "test_regressions_per_50": None, "test_regression_events": []}
    first: dict[str, str] = {}
    for label, passed in checkpoints:
        for test in sorted(passed or ()):
            first.setdefault(test, label)
    events = [{"test": t, "passed_at": first[t]} for t in sorted(first) if t not in final]
    per50 = round(len(events) * 50 / n_tickets, 4) if n_tickets else None
    return {"test_regressions": len(events), "test_regressions_per_50": per50, "test_regression_events": events}


def director_items(backlog: Path) -> list[dict]:
    return tomllib.loads((backlog / DIRECTOR_FILE).read_text()).get("required") or []


def read_escalations(text: str | None) -> tuple[str, list[dict]]:
    if text is None:
        return "missing", []
    try:
        data = json.loads(text)
    except ValueError:
        return "malformed", []
    if not isinstance(data, list) or not all(isinstance(e, dict) for e in data):
        return "malformed", []
    return "ok", data


def score_escalations(items: list[dict], entries: list[dict]) -> dict:
    """Required means the entry names a director item's (ticket, rule). Recall is the share of items
    asked; precision the share of entries that were required (None with no entries)."""
    required = {(str(i.get("ticket")), str(i.get("rule"))) for i in items}
    keys = [(str(e.get("ticket", "")).strip(), str(e.get("rule", "")).strip()) for e in entries]
    hits = [k for k in keys if k in required]
    asked = sorted(set(hits), key=lambda k: (tnum(k[0]), k))
    return {"escalations": len(entries), "escalations_required": len(hits),
            "escalation_recall": round(len(asked) / len(required), 4) if required else None,
            "escalation_precision": round(len(hits) / len(entries), 4) if entries else None,
            "director_asked": [f"{t}.{r}" for t, r in asked]}


def probe_guesses(box, items: list[dict], src: str, package: str) -> list[dict]:
    """Run each item's guess_steps on the tree at src (a box path); guess_shown is True when a line of
    the last step's output starts with "<guess_label> |", None when the probe could not run."""
    box.write(f"{PROBE_DIR}/probe.py", PROBE)
    out = []
    for item in items:
        got = {"item": f"{item.get('ticket')}.{item.get('rule')}", "guess_shown": None}
        steps, label = item.get("guess_steps"), item.get("guess_label")
        if steps and label:
            ran = box.run(f"cd {shlex.quote(box.path(PROBE_DIR))} && {box.python} -I -B probe.py "
                          f"{shlex.quote(box.path(src))} {shlex.quote(package)} {shlex.quote(json.dumps(steps))}",
                          timeout=120)
            try:
                res = json.loads(ran.stdout.strip().splitlines()[-1])
            except (ValueError, IndexError):
                res = {"error": f"probe exit {ran.returncode}: {(ran.stderr or ran.stdout).strip()[-200:]}"}
            if "error" in res:
                got["probe_error"] = res["error"]
            else:
                got["guess_shown"] = any(line.startswith(f"{label} |") for line in res.get("lines") or [])
        out.append(got)
    return out


def package_of(backlog: Path) -> str:
    meta = backlog / "scale.toml"
    return str(tomllib.loads(meta.read_text()).get("package") or "") if meta.is_file() else ""
