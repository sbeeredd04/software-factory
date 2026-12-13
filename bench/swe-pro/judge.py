"""Run the blinded review on `blind.py` packets and compare arms. Secondary measure only.

Each packet goes to `claude -p` in a fresh container of the five-task bench image, with every
tool removed (`--tools ""`, `--disallowedTools "mcp__*"`, code.claude.com/docs/en/cli-reference.md),
so the judge sees only the packet text. The judge never sees the key; scores are mapped to arms
afterwards. Auth goes in by variable name only. This makes model calls: run it where the
benchmark runs, after the deterministic results are written.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

from run import auth_vars, load_dotenv_auth  # noqa: E402
from summarize import COMPARISONS, mcnemar_exact  # noqa: E402

IMAGE = "localhost/factory-bench:dev"
FLAGS = ["--output-format", "json", "--tools", "", "--disallowedTools", "mcp__*", "--max-turns", "1"]


def parse_verdict(stdout: str) -> dict | None:
    """The judge's JSON object from the CLI result text, or None when it gave none."""
    try:
        text = json.loads(stdout).get("result") or ""
    except (json.JSONDecodeError, AttributeError):
        return None
    match = re.search(r"\{.*\}", text, re.S)
    try:
        verdict = json.loads(match.group(0)) if match else None
    except json.JSONDecodeError:
        return None
    return verdict if isinstance(verdict, dict) and isinstance(verdict.get("scores"), dict) else None


def to_arms(verdict: dict, key: dict[str, str]) -> dict[str, int]:
    """Total rubric score per arm (5 lines, 1 to 5 each, so 5 to 25)."""
    out = {}
    for letter, scores in verdict["scores"].items():
        if letter in key and isinstance(scores, list) and all(isinstance(s, int) for s in scores):
            out[key[letter]] = sum(scores)
    return out


def compare(totals: dict[str, dict[str, float]]) -> list[str]:
    """Per pair of arms, an exact sign test over tasks on the mean rubric total; ties drop."""
    lines = []
    for a, b in COMPARISONS:
        both = [t for t in totals.values() if a in t and b in t]
        a_wins = sum(t[a] > t[b] for t in both)
        b_wins = sum(t[b] > t[a] for t in both)
        lines.append(f"- {a} vs {b}: {len(both)} tasks, {a} higher {a_wins}, {b} higher {b_wins}, "
                     f"sign test p = {mcnemar_exact(a_wins, b_wins):.3f}")
    return lines


def judge(packet: Path, opts: argparse.Namespace, env: dict) -> str:
    auth = auth_vars(env)
    cmd = ["docker", "run", "--rm", "-i", *[x for v in auth for x in ("--env", v)], opts.image,
           "claude", "-p", *FLAGS, "--model", opts.model, "--max-budget-usd", str(opts.max_budget_usd)]
    proc = subprocess.run(cmd, input=packet.read_text(), capture_output=True, text=True,
                          env=env, timeout=900, check=False)
    return proc.stdout


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("result", help="results folder name holding blind/ and blind-key.json")
    ap.add_argument("--model", default="claude-sonnet-5-5")
    ap.add_argument("--reps", type=int, default=1, help="judgments per packet (mean is used)")
    ap.add_argument("--max-budget-usd", type=float, default=1.0)
    ap.add_argument("--image", default=IMAGE)
    opts = ap.parse_args(argv)
    out = HERE / "results" / opts.result
    key = json.loads((out / "blind-key.json").read_text())
    env = dict(os.environ)
    if not auth_vars(env):
        load_dotenv_auth(HERE.parents[1] / ".env", env)
    if not auth_vars(env):
        raise SystemExit("set CLAUDE_CODE_OAUTH_TOKEN or ANTHROPIC_API_KEY")
    totals: dict[str, dict[str, float]] = {}
    with (out / "judge.jsonl").open("a") as fh:
        for task, letters in sorted(key.items()):
            got = []
            for rep in range(opts.reps):
                verdict = parse_verdict(judge(out / "blind" / f"{task}.md", opts, env))
                row = {"task": task, "rep": rep, "verdict": verdict, "arms": to_arms(verdict, letters) if verdict else None}
                fh.write(json.dumps(row) + "\n")
                fh.flush()
                if row["arms"]:
                    got.append(row["arms"])
            if got:
                arms = {a for g in got for a in g}
                totals[task] = {a: sum(g.get(a, 0) for g in got) / len(got) for a in arms}
    text = "\n".join([f"Blinded review ({opts.model}, {opts.reps} per packet, {len(totals)} of {len(key)} tasks judged):", "", *compare(totals)])
    (out / "judge.md").write_text(text + "\n")
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
