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

import quality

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
        # The Stop hook logs only when FACTORY_STOP_LOG reached the claude process, and that key
        # travels in the same extra_env as the Bash settings (harness.bench_env).
        "env_proven": bool(meta.get("stop_hook_fired")),
        "moved_to_background": moved_to_background(agent / "claude-code.txt"),
        "audit": {name: sum(bool(rx.search(c)) for c in calls) for name, rx in AUDIT.items()},
    }
    row["escalated"] = escalated(row.get("model"), row.get("models"))
    row["quality"] = quality.for_trial(trial, task_path(trial))
    row["clean_resolved"] = row["reward"] == 1.0 and row["quality"]["clean"]
    if arm == "pstack":
        row.update({
            "plugin_loaded": any("pstack" in str(p) for p in plugins),
            "plugins_ok": meta.get("plugins_ok"),
            "entry_invoked": entry_invoked(agent / "trajectory.json"),
            "entry_ran": any(PSTACK_CALL.search(c) for c in calls),
            "pstack_commit": meta.get("pstack_commit"),
        })
    if arm == "factory":
        row.update({
            "plugin_loaded": any("factory" in str(p) for p in plugins),
            "loop_ran": loop_ran(calls, meta.get("factory_runs")),
            "doctor_healthy": (meta.get("doctor") or {}).get("healthy") if isinstance(meta.get("doctor"), dict) else None,
            "plugins_ok": meta.get("plugins_ok"),
            "checks_test": meta.get("checks_test"),
            "factory_phase": json.dumps(status.get("run") or status.get("phase") or "")[:200],
            **verify_reads(events),
        })
    return row


def moved_to_background(stream: Path) -> int:
    """Commands Claude Code moved to the background. Zero when CLAUDE_CODE_DISABLE_BACKGROUND_TASKS took effect."""
    if not stream.exists():
        return 0
    return stream.read_text(encoding="utf-8", errors="replace").count(BACKGROUND_NOTICE)


BACKGROUND_NOTICE = "was moved to the background"


VERIFY_CALL = re.compile(r"\bfactory\s+verify\s")
CUT = re.compile(r"\|\s*(head|tail|sed)\b")
CHANGE_TOOLS = {"Edit", "Write", "MultiEdit", "NotebookEdit"}


def _result_text(content: object) -> str:
    if isinstance(content, list):
        return " ".join(c.get("text", "") for c in content if isinstance(c, dict))
    return content if isinstance(content, str) else ""


def verify_reads(events: list[dict]) -> dict:
    """How agents read `factory verify`: calls, calls cut through head/tail/sed, wrong_phase
    refusals, and calls with no edit or commit since the previous verify (a re-read)."""
    counts = {"verify_calls": 0, "verify_cut": 0, "verify_wrong_phase": 0, "verify_rerun_unchanged": 0}
    verify_ids: set[str] = set()
    seen_verify = changed = False
    for ev in events:
        message = ev.get("message")
        content = message.get("content") if isinstance(message, dict) else None
        if not isinstance(content, list):
            continue
        for block in content:
            if not isinstance(block, dict):
                continue
            if block.get("type") == "tool_result" and block.get("tool_use_id") in verify_ids:
                counts["verify_wrong_phase"] += "wrong_phase" in _result_text(block.get("content"))
            if block.get("type") != "tool_use":
                continue
            command = str((block.get("input") or {}).get("command") or "")
            if block.get("name") in CHANGE_TOOLS or (block.get("name") == "Bash" and "git commit" in command):
                changed = True
            if block.get("name") != "Bash" or not VERIFY_CALL.search(command):
                continue
            counts["verify_calls"] += 1
            counts["verify_cut"] += bool(CUT.search(command))
            counts["verify_rerun_unchanged"] += seen_verify and not changed
            verify_ids.add(block.get("id"))
            seen_verify, changed = True, False
    return counts


def entry_invoked(trajectory: Path) -> bool:
    """The session expanded the pstack entry command, so its skill text reached the model."""
    try:
        text = trajectory.read_text()
    except OSError:
        return False
    return f"<command-name>{PSTACK_ENTRY}</command-name>" in text


PSTACK_ENTRY = "/pstack:poteto-mode"
# pstack's entry skill tells the agent to read the Claude Code adapter and the principle leaves
# from the plugin folder, so a Read of a pstack file shows the entry command took effect.
PSTACK_CALL = re.compile(r'"(file_path|path|command)":\s*"[^"]*(/pstack/|docs/harness/claude-code\.md|poteto-mode)')
LARGER = ("opus", "fable")


def escalated(session_model, models) -> bool:
    """True when the trial called a larger model family than the pinned session model, which
    would confound the comparison (pstack's defaults route work to Opus and Fable)."""
    session = str(session_model or "")
    return any(fam in str(m) and fam not in session for m in models or [] for fam in LARGER)


def task_path(trial: Path) -> Path | None:
    try:
        raw = json.loads((trial / "config.json").read_text())["task"]["path"]
    except (OSError, json.JSONDecodeError, KeyError, TypeError):
        return None
    return Path(raw)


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
    if row["exception"] or row["reward"] is None or row.get("escalated"):
        return False
    if row["arm"] in ("factory", "pstack"):
        return bool(row.get("plugin_loaded") and row.get("plugins_ok"))
    return True


def summarize(rows: list[dict]) -> str:
    lines = ["| arm | trials | valid | resolved | rate | 95% CI | clean resolved | in-place agrees | cost USD | mean turns | mean s |",
             "|---|---|---|---|---|---|---|---|---|---|---|"]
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
        kc = sum(bool(r.get("clean_resolved")) for r in ok)
        lines.append(f"| {arm} | {len(arm_rows)} | {len(ok)} | {k} | {rate:.1%} | {lo:.1%}-{hi:.1%} "
                     f"| {kc} | {agree}/{len(ok)} | {cost:.2f} | {turns:.1f} | {secs:.0f} |")
    fac = [r for r in rows if r["arm"] == "factory" and valid(r)]
    if fac:
        used = [r for r in fac if r.get("loop_ran")]
        k = sum(r["reward"] == 1.0 for r in used)
        lines += ["", "Primary analysis is intention-to-treat: every valid trial counts. "
                  f"The factory loop ran in {len(used)}/{len(fac)} valid factory trials "
                  "(the plugin loaded but the agent never called the kernel or the intake/loop skills "
                  f"in the rest). Per-protocol (loop ran only, secondary, biased): {k}/{len(used)} resolved."]
    pst = [r for r in rows if r["arm"] == "pstack" and valid(r)]
    if pst:
        invoked = sum(bool(r.get("entry_invoked")) for r in pst)
        used = [r for r in pst if r.get("entry_ran")]
        lines += ["", f"pstack's entry command was expanded in {invoked}/{len(pst)} valid pstack trials; "
                  f"its skill took effect (a pstack file was read) in {len(used)}/{len(pst)} "
                  "valid pstack trials."]
    present = {r["arm"] for r in rows}
    for a, b_arm in COMPARISONS:
        if {a, b_arm} <= present:
            lines += ["", *comparison(rows, a, b_arm)]
    lines += ["", quality_table(rows), "", reliability_table(rows)]
    commits = sorted({r.get("harness_commit") or "unknown" for r in rows})
    lines += ["", f"Harness commits seen: {len(commits)} ({', '.join(c[:12] for c in commits)})."]
    lines += ["", env_line(rows)]
    if fac:
        lines += ["", verify_line(fac)]
    flagged = [r for r in rows if any(r["audit"].values())]
    lines += ["", f"Network audit: {len(flagged)} trials made calls matching the audit patterns "
              "(see trials.jsonl `audit`; a match needs a human read, it is not proof of leakage)."]
    return "\n".join(lines) + "\n"


def env_line(rows: list[dict]) -> str:
    """Self-check that every trial ran with the harness's Bash settings, per arm."""
    parts = []
    for arm in sorted({r["arm"] for r in rows}):
        arm_rows = [r for r in rows if r["arm"] == arm]
        proven = sum(bool(r.get("env_proven")) for r in arm_rows)
        moved = sum(bool(r.get("moved_to_background")) for r in arm_rows)
        parts.append(f"{arm} {proven}/{len(arm_rows)} proven, {moved} with a command moved to the background")
    return ("Harness env (Stop hook log present; a command moved to the background means the Bash "
            "settings did not apply): " + "; ".join(parts) + ".")


def verify_line(rows: list[dict]) -> str:
    """How factory trials read verify. The brief (verify's first key) should drive the last three to zero."""
    total = {key: sum(r.get(key) or 0 for r in rows) for key in
             ("verify_calls", "verify_cut", "verify_wrong_phase", "verify_rerun_unchanged")}
    trials = sum(bool(r.get("verify_cut") or r.get("verify_rerun_unchanged")) for r in rows)
    return (f"Verify reads: {total['verify_calls']} calls in {len(rows)} valid factory trials; "
            f"{total['verify_cut']} cut through head, tail or sed; {total['verify_rerun_unchanged']} "
            f"with no edit or commit since the previous verify; {total['verify_wrong_phase']} refused "
            f"with wrong_phase; {trials} trials with a cut or a re-read.")


COMPARISONS = (("baseline", "factory"), ("baseline", "pstack"), ("factory", "pstack"))
OUTCOMES = (("resolved", lambda r: r["reward"] == 1.0), ("clean resolved", lambda r: bool(r.get("clean_resolved"))))


def comparison(rows: list[dict], a: str, b: str) -> list[str]:
    """McNemar on (task, attempt) pairs and a task-level sign test, for both outcomes."""
    out = [f"**{a} vs {b}**"]
    for label, ok in OUTCOMES:
        pairs = paired(rows, a, b, ok)
        only_a = sum(1 for x, y in pairs if x and not y)
        only_b = sum(1 for x, y in pairs if y and not x)
        worse, better = task_signs(rows, a, b, ok)
        out.append(f"- {label}: {len(pairs)} pairs, {a} only {only_a}, {b} only {only_b}, "
                   f"McNemar p = {mcnemar_exact(only_a, only_b):.3f}; tasks {b} higher {better}, "
                   f"{a} higher {worse}, sign test p = {mcnemar_exact(worse, better):.3f}.")
    return out


def quality_table(rows: list[dict]) -> str:
    """Patch-quality secondaries over resolved valid trials, so a failed patch cannot look lean."""
    lines = ["Patch quality over resolved valid trials (medians; counts are trials with any):", "",
             "| arm | resolved | median lines | median size vs gold | bloated (over 3x gold) | outside gold files | comment ratio | debug | TODO |",
             "|---|---|---|---|---|---|---|---|---|"]
    for arm in sorted({r["arm"] for r in rows}):
        ok = [r["quality"] for r in rows if r["arm"] == arm and valid(r) and r["reward"] == 1.0 and r.get("quality")]
        ratios = [q["size_ratio"] for q in ok if q.get("size_ratio") is not None]
        lines.append(
            f"| {arm} | {len(ok)} | {median([q['lines_changed'] for q in ok])} | {median(ratios)} "
            f"| {sum(r > quality.BLOAT_RATIO for r in ratios)} | {sum(bool(q.get('files_outside_gold')) for q in ok)} "
            f"| {median([q['comment_ratio'] for q in ok])} | {sum(bool(q['debug_lines_added']) for q in ok)} "
            f"| {sum(bool(q['markers_added']) for q in ok)} |")
    return "\n".join(lines)


def reliability_table(rows: list[dict]) -> str:
    """Per arm, how many tasks it resolves in every valid trial, in some, and in none, counting
    only tasks where the arm has at least `need` valid trials (the number of passes)."""
    need = max(1, len({r.get("run", "") for r in rows}))
    lines = [f"Reliability: tasks by how many of their {need} valid trials resolved "
             f"(tasks with fewer than {need} valid trials for the arm are left out):", "",
             "| arm | tasks | all resolved | some | none | all clean resolved |", "|---|---|---|---|---|---|"]
    for arm in sorted({r["arm"] for r in rows}):
        per: dict[str, list[dict]] = {}
        for r in rows:
            if r["arm"] == arm and valid(r):
                per.setdefault(r["task"], []).append(r)
        full = {t: rs for t, rs in per.items() if len(rs) >= need}
        hits = [sum(r["reward"] == 1.0 for r in rs) for rs in full.values()]
        clean_all = sum(all(r.get("clean_resolved") for r in rs) for rs in full.values())
        lines.append(f"| {arm} | {len(full)} | {sum(h == len(rs) for h, rs in zip(hits, full.values()))} "
                     f"| {sum(0 < h < len(rs) for h, rs in zip(hits, full.values()))} | {hits.count(0)} | {clean_all} |")
    return "\n".join(lines)


def median(values: list) -> float | str:
    vals = sorted(values)
    if not vals:
        return "-"
    mid = len(vals) // 2
    return vals[mid] if len(vals) % 2 else round((vals[mid - 1] + vals[mid]) / 2, 3)


def _resolved(r: dict) -> bool:
    return r["reward"] == 1.0


def task_signs(rows: list[dict], a: str = "baseline", b: str = "factory", ok=_resolved) -> tuple[int, int]:
    """Count tasks where a's rate beats b's, and the reverse; ties drop.
    Tasks missing a valid trial in either arm are left out."""
    rates: dict[str, dict[str, list[bool]]] = {}
    for r in rows:
        if valid(r):
            rates.setdefault(r["task"], {}).setdefault(r["arm"], []).append(ok(r))
    worse = better = 0
    for arms in rates.values():
        if a in arms and b in arms:
            diff = sum(arms[b]) / len(arms[b]) - sum(arms[a]) / len(arms[a])
            worse += diff < 0
            better += diff > 0
    return worse, better


def paired(rows: list[dict], a: str = "baseline", b: str = "factory", ok=_resolved) -> list[tuple[bool, bool]]:
    """Pair the n-th valid trial of each arm per (task, run). Trial names carry a random
    suffix, so the order within a run is independent of the outcome."""
    by_key: dict[tuple[str, str, int], dict[str, dict]] = {}
    for arm in (a, b):
        per_task: dict[tuple[str, str], list[dict]] = {}
        for r in sorted((r for r in rows if r["arm"] == arm and valid(r)), key=lambda r: r["trial"]):
            per_task.setdefault((r["task"], r.get("run", "")), []).append(r)
        for (task, run), trials in per_task.items():
            for i, r in enumerate(trials):
                by_key.setdefault((task, run, i), {})[arm] = r
    out = []
    for pair in by_key.values():
        x, y = pair.get(a), pair.get(b)
        if x and y:
            out.append((ok(x), ok(y)))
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
