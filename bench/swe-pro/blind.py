"""Export blinded review packets: per task, each arm's patch under a letter, arms hidden.

Secondary measure only (no model judge decides the primary result). The packets go to
`results/<run>/blind/<task>.md` and the letter-to-arm key to `results/<run>/blind-key.json`;
keep the key away from the reviewer. The letter order is a hash of the task and trial names,
so it is fixed by the data, not chosen. The rubric is fixed here before any scored run.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

import summarize

HERE = Path(__file__).resolve().parent
RUBRIC = """Score each patch from 1 (poor) to 5 (excellent) on each line. Judge only the code.
1. Correct and complete: does it do what the issue asks, including edge cases it names?
2. Minimal: no change the issue does not need; no speculative options or abstractions.
3. Fits the codebase: follows the surrounding names, patterns and error handling.
4. Readable: a maintainer can follow it; comments explain why, not what.
5. Tests: tests added or changed prove the behaviour and would fail without the fix.
Then rank the patches best to worst. Reply as JSON:
{"scores": {"A": [n, n, n, n, n], ...}, "rank": ["A", ...], "notes": "one line per patch"}"""
MAX_PATCH = 60_000


def letters(task: str, trials: list[dict]) -> list[tuple[str, dict]]:
    order = sorted(trials, key=lambda r: hashlib.sha256(f"{task}/{r['trial']}".encode()).hexdigest())
    return [(chr(ord("A") + i), r) for i, r in enumerate(order)]


def packet(task: str, instruction: str, lettered: list[tuple[str, str]]) -> str:
    parts = [f"# Review packet {hashlib.sha256(task.encode()).hexdigest()[:10]}", "", "## Issue", "",
             instruction.strip(), "", "## Rubric", "", RUBRIC, ""]
    for letter, diff in lettered:
        body = diff if len(diff) <= MAX_PATCH else diff[:MAX_PATCH] + "\n[patch cut at 60000 characters]\n"
        parts += [f"## Patch {letter}", "", "```diff", body.rstrip(), "```", ""]
    return "\n".join(parts)


def export(rows: list[dict], jobs: Path, out: Path, attempt: int = 0) -> dict:
    """One packet per task where every arm has a valid trial at this attempt index."""
    key: dict[str, dict[str, str]] = {}
    (out / "blind").mkdir(parents=True, exist_ok=True)
    tasks = sorted({r["task"] for r in rows})
    arms = sorted({r["arm"] for r in rows})
    for task in tasks:
        picked = []
        for arm in arms:
            mine = sorted((r for r in rows if r["task"] == task and r["arm"] == arm and summarize.valid(r)),
                          key=lambda r: (r.get("run", ""), r["trial"]))
            if len(mine) > attempt:
                picked.append(mine[attempt])
        if len(picked) < len(arms):
            continue
        trial_dir = {r["trial"]: jobs / r["run"] / f"{r['arm']}__{task}" / r["trial"] for r in picked}
        task_dir = summarize.task_path(next(iter(trial_dir.values())))
        instruction = (task_dir / "instruction.md").read_text() if task_dir and (task_dir / "instruction.md").exists() else task
        lettered = letters(task, picked)
        diffs = [(letter, (trial_dir[r["trial"]] / "agent" / "model.patch").read_text(errors="replace")
                  if (trial_dir[r["trial"]] / "agent" / "model.patch").exists() else "") for letter, r in lettered]
        (out / "blind" / f"{task}.md").write_text(packet(task, instruction, diffs))
        key[task] = {letter: r["arm"] for letter, r in lettered}
    (out / "blind-key.json").write_text(json.dumps(key, indent=1, sort_keys=True))
    return key


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("runs", nargs="+")
    ap.add_argument("--out", help="results folder name (default: the first run)")
    ap.add_argument("--attempt", type=int, default=0, help="which valid trial per arm (0 = first)")
    opts = ap.parse_args(argv)
    jobs = HERE / "jobs"
    rows = [row for run in opts.runs for row in summarize.collect(jobs / run)]
    key = export(rows, jobs, HERE / "results" / (opts.out or opts.runs[0]), opts.attempt)
    print(f"{len(key)} packets")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
