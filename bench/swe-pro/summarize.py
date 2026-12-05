"""Summarize a SWE-bench Pro A/B run: resolve rates, paired test, cost, validity, network audit.

Reads `jobs/<run>/<arm>__<task>/<trial>/` and writes `results/<run>/summary.md` plus
`results/<run>/trials.jsonl` (one row per trial, no transcript text). The score is the
fresh-image regrade reward; the in-place verifier reward is reported beside it as a check.
"""
from __future__ import annotations

import argparse
import json
import math
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
# Hosts or commands that could fetch the upstream fix. Package installs are flagged too, for
# a human to read; they are not proof of leakage.
AUDIT = {
    # URLs only: a bare `github.com/x/y` is a Go import path in an edit, not a fetch.
    "github": re.compile(r"https?://[^\s\"']*(github\.com|githubusercontent\.com)"),
    "git_remote": re.compile(r"git\s+(clone|fetch|pull|remote\s+add|ls-remote)"),
    "package_index": re.compile(r"pip3?\s+(install|download)|npm\s+(install|i|view)\b|yarn\s+add|go\s+(get|mod\s+download)|pypi\.org|registry\.npmjs|proxy\.golang"),
    "web_tool": re.compile(r'"name":\s*"(WebFetch|WebSearch)"'),
}


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    if n == 0:
        return (0.0, 0.0)
    p = k / n
    centre = (p + z * z / (2 * n)) / (1 + z * z / n)
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return (max(0.0, centre - half), min(1.0, centre + half))


def mcnemar_exact(b: int, c: int) -> float:
    """Two-sided exact McNemar p-value on discordant pairs b (A only) and c (B only)."""
    n = b + c
    if n == 0:
        return 1.0
    tail = sum(math.comb(n, i) for i in range(min(b, c) + 1)) / 2 ** n
    return min(1.0, 2 * tail)


def stream_events(path: Path) -> list[dict]:
    events = []
    if not path.exists():
        return events
    for line in path.read_text(errors="replace").splitlines():
        line = line.strip()
        if line.startswith("{"):
            try:
                events.append(json.loads(line))
            except json.JSONDecodeError:
                continue
    return events


def tool_inputs(events: list[dict]) -> list[str]:
    out = []
    for ev in events:
        message = ev.get("message")
        content = message.get("content") if isinstance(message, dict) else None
        if ev.get("type") != "assistant" or not isinstance(content, list):
            continue
        out += [json.dumps(c) for c in content if c.get("type") == "tool_use"]
    return out


def session_totals(results: list[dict]) -> dict:
    """One `result` event is emitted per resumption of the session (for example when a
    background task wakes it), each counting only its own turns and time, while the cost is
    cumulative. Sum turns, time and usage; take the cost's maximum."""
    if not results:
        return {}
    usage: dict[str, int] = {}
    for r in results:
        for key, value in (r.get("usage") or {}).items():
            if isinstance(value, int):
                usage[key] = usage.get(key, 0) + value
    return {
        "subtype": results[-1].get("subtype"),
        "num_turns": sum(r.get("num_turns") or 0 for r in results),
        "duration_ms": sum(r.get("duration_ms") or 0 for r in results),
        "total_cost_usd": max((r.get("total_cost_usd") or 0) for r in results),
        "usage": usage,
        "result_events": len(results),
        "models": sorted({m for r in results for m in (r.get("modelUsage") or {})}),
    }


def read_float(path: Path) -> float | None:
    try:
        return float(path.read_text().strip())
    except (OSError, ValueError):
        return None


def trial_row(trial: Path, arm: str, task: str) -> dict:
    agent = trial / "agent"
    events = stream_events(agent / "claude-code.txt")
    result = session_totals([e for e in events if e.get("type") == "result"])
    init = next((e for e in events if e.get("type") == "system" and e.get("subtype") == "init"), {})
    meta = json.loads((agent / "bench-meta.json").read_text()) if (agent / "bench-meta.json").exists() else {}
    regrade = json.loads((trial / "regrade" / "regrade.json").read_text()) if (trial / "regrade" / "regrade.json").exists() else {}
    calls = tool_inputs(events)
    usage = result.get("usage") or {}
    plugins = [p.get("name") if isinstance(p, dict) else p for p in init.get("plugins") or []]
    status = meta.get("factory_status") if isinstance(meta.get("factory_status"), dict) else {}
    row = {
        "task": task, "arm": arm, "trial": trial.name,
        "reward": regrade.get("reward"),
        "reward_in_place": read_float(trial / "verifier" / "reward.txt"),
        "apply_failed": regrade.get("apply_failed"),
        "patch_bytes": regrade.get("patch_bytes"),
        **exception_fields(trial),
        "result_subtype": result.get("subtype"),
        "cost_usd": result.get("total_cost_usd"),
        "turns": result.get("num_turns"),
        "duration_s": round((result.get("duration_ms") or 0) / 1000, 1),
        "output_tokens": usage.get("output_tokens"),
        "input_tokens": (usage.get("input_tokens") or 0) + (usage.get("cache_read_input_tokens") or 0)
        + (usage.get("cache_creation_input_tokens") or 0),
        "model": init.get("model"),
        "claude_version": init.get("claude_code_version"),
        "result_events": result.get("result_events"),
        "models": result.get("models"),
        "git_remotes": meta.get("git_remotes"),
        "harness_commit": meta.get("harness_commit"),
        "audit": {name: sum(bool(rx.search(c)) for c in calls) for name, rx in AUDIT.items()},
    }
    if arm == "factory":
        row.update({
            "plugin_loaded": any("factory" in str(p) for p in plugins),
            "loop_ran": loop_ran(calls, meta.get("factory_runs")),
            "doctor_healthy": (meta.get("doctor") or {}).get("healthy") if isinstance(meta.get("doctor"), dict) else None,
            "plugins_ok": meta.get("plugins_ok"),
            "checks_test": meta.get("checks_test"),
            "factory_phase": json.dumps(status.get("run") or status.get("phase") or "")[:200],
        })
    return row


FACTORY_CALL = re.compile(
    r'"command":\s*"[^"]*\bfactory (doctor|run|intent|next|begin|verify|seal)\b'
    r'|"skill":\s*"factory:(intake|loop)"'
)


def loop_ran(calls: list[str], runs) -> bool:
    """The factory was used, not just loaded: the agent called the kernel or the intake/loop
    skills, or a run record exists. The init event lists every skill, so it proves nothing."""
    if any(FACTORY_CALL.search(c) for c in calls):
        return True
    records = runs.get("runs") if isinstance(runs, dict) else runs
    return bool(records) if isinstance(records, list) else False


def exception_fields(trial: Path) -> dict:
    """Harbor's own error policy decides whether an exception voids the trial: setup and
    install failures do; agent outcomes (timeout, non-zero exit, context overflow) do not."""
    try:
        info = json.loads((trial / "result.json").read_text()).get("exception_info") or {}
    except (OSError, json.JSONDecodeError):
        info = {"exception_type": "missing result.json", "policy": {"has_valid_reward": False}}
    return {
        "exception_type": info.get("exception_type"),
        "exception": bool(info) and not (info.get("policy") or {}).get("has_valid_reward", True),
    }


def valid(row: dict) -> bool:
    if row["exception"] or row["reward"] is None:
        return False
    if row["arm"] == "factory":
        return bool(row.get("plugin_loaded") and row.get("plugins_ok"))
    return True


def summarize(rows: list[dict]) -> str:
    lines = ["| arm | trials | valid | resolved | rate | 95% CI | in-place agrees | cost USD | mean turns | mean s |",
             "|---|---|---|---|---|---|---|---|---|---|"]
    for arm in sorted({r["arm"] for r in rows}):
        arm_rows = [r for r in rows if r["arm"] == arm]
        ok = [r for r in arm_rows if valid(r)]
        k = sum(r["reward"] == 1.0 for r in ok)
        lo, hi = wilson(k, len(ok))
        agree = sum(r["reward"] == r["reward_in_place"] for r in ok)
        cost = sum(r["cost_usd"] or 0 for r in ok)
        turns = sum(r["turns"] or 0 for r in ok) / max(1, len(ok))
        secs = sum(r["duration_s"] or 0 for r in ok) / max(1, len(ok))
        rate = k / len(ok) if ok else 0.0
        lines.append(f"| {arm} | {len(arm_rows)} | {len(ok)} | {k} | {rate:.1%} | {lo:.1%}-{hi:.1%} "
                     f"| {agree}/{len(ok)} | {cost:.2f} | {turns:.1f} | {secs:.0f} |")
    fac = [r for r in rows if r["arm"] == "factory" and valid(r)]
    if fac:
        used = [r for r in fac if r.get("loop_ran")]
        k = sum(r["reward"] == 1.0 for r in used)
        lines += ["", "Primary analysis is intention-to-treat: every valid trial counts. "
                  f"The factory loop ran in {len(used)}/{len(fac)} valid factory trials "
                  "(the plugin loaded but the agent never called the kernel or the intake/loop skills "
                  f"in the rest). Per-protocol (loop ran only, secondary, biased): {k}/{len(used)} resolved."]
    pairs = paired(rows)
    if pairs:
        b = sum(1 for a, f in pairs if a and not f)
        c = sum(1 for a, f in pairs if f and not a)
        lines += ["", f"Paired (task, attempt) trials where both arms are valid: {len(pairs)}. "
                  f"Baseline only: {b}. Factory only: {c}. Exact McNemar p = {mcnemar_exact(b, c):.3f}."]
    worse, better = task_signs(rows)
    if worse + better:
        lines += ["", f"Task level: per-task resolve rate over all valid trials. Factory higher on {better} "
                  f"tasks, baseline higher on {worse}. Exact sign test p = {mcnemar_exact(worse, better):.3f}."]
    commits = sorted({r.get("harness_commit") or "unknown" for r in rows})
    lines += ["", f"Harness commits seen: {len(commits)} ({', '.join(c[:12] for c in commits)})."]
    flagged = [r for r in rows if any(r["audit"].values())]
    lines += ["", f"Network audit: {len(flagged)} trials made calls matching the audit patterns "
              "(see trials.jsonl `audit`; a match needs a human read, it is not proof of leakage)."]
    return "\n".join(lines) + "\n"


def task_signs(rows: list[dict]) -> tuple[int, int]:
    """Count tasks where baseline's resolve rate beats factory's, and the reverse; ties drop.
    Tasks missing a valid trial in either arm are left out."""
    rates: dict[str, dict[str, list[bool]]] = {}
    for r in rows:
        if valid(r):
            rates.setdefault(r["task"], {}).setdefault(r["arm"], []).append(r["reward"] == 1.0)
    worse = better = 0
    for arms in rates.values():
        if "baseline" in arms and "factory" in arms:
            diff = sum(arms["factory"]) / len(arms["factory"]) - sum(arms["baseline"]) / len(arms["baseline"])
            worse += diff < 0
            better += diff > 0
    return worse, better


def paired(rows: list[dict]) -> list[tuple[bool, bool]]:
    """Pair the n-th valid trial of each arm per (task, run). Trial names carry a random
    suffix, so the order within a run is independent of the outcome."""
    by_key: dict[tuple[str, str, int], dict[str, dict]] = {}
    for arm in ("baseline", "factory"):
        per_task: dict[tuple[str, str], list[dict]] = {}
        for r in sorted((r for r in rows if r["arm"] == arm and valid(r)), key=lambda r: r["trial"]):
            per_task.setdefault((r["task"], r.get("run", "")), []).append(r)
        for (task, run), trials in per_task.items():
            for i, r in enumerate(trials):
                by_key.setdefault((task, run, i), {})[arm] = r
    out = []
    for pair in by_key.values():
        a, f = pair.get("baseline"), pair.get("factory")
        if a and f:
            out.append((a["reward"] == 1.0, f["reward"] == 1.0))
    return out


def collect(run_dir: Path) -> list[dict]:
    rows = []
    for job in sorted(p for p in run_dir.iterdir() if p.is_dir() and "__" in p.name):
        arm, task = job.name.split("__", 1)
        for cfg in sorted(job.glob("*/config.json")):
            rows.append({"run": run_dir.name, **trial_row(cfg.parent, arm, task)})
    return rows


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("runs", nargs="+", help="run names under jobs/ (several passes combine)")
    ap.add_argument("--out", help="results folder name (default: the first run)")
    opts = ap.parse_args(argv)
    rows = [row for run in opts.runs for row in collect(HERE / "jobs" / run)]
    name = opts.out or opts.runs[0]
    out = HERE / "results" / name
    out.mkdir(parents=True, exist_ok=True)
    (out / "trials.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
    text = summarize(rows)
    runs = ", ".join(f"`{r}`" for r in opts.runs)
    (out / "summary.md").write_text(f"# SWE-bench Pro `{name}` (runs {runs})\n\n{text}")
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
