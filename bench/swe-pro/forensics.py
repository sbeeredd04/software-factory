"""Per-trial process forensics for a Harbor job directory of Claude Code stream-json runs.

Reads <jobs>/<arm>__<task>/<trial>/ (result.json, agent/claude-code.txt, verifier/, regrade/)
and writes one JSON row per trial plus a per-arm summary. Deterministic: sorted traversal, no
clock. The command classes are heuristics on the Bash command text; they are stated here so a
reader can check them.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path

EDIT_TOOLS = {"Write", "Edit", "MultiEdit", "NotebookEdit"}
TEST_RE = re.compile(
    r"\b(pytest|go test|npm (run )?test|yarn (run )?test|jest|mocha|tox|make test|"
    r"python3? -m (pytest|unittest)|npx (jest|mocha|vitest)|vitest|ansible-test|run_script\.sh)\b")
BUILD_RE = re.compile(r"\b(go build|go vet|tsc\b|npm run build|yarn build|make\b(?! test))")
EDIT_BASH_RE = re.compile(
    r"(cat\s*>\s*(?!/tmp/|/dev/)|<<-?\s*'?\w+'?\s*>\s*(?!/tmp/|/dev/)|"
    r"(?<![0-9&])>>?\s*(?!/tmp/|/dev/)[\w./-]+\.(go|py|js|jsx|ts|tsx|json|ya?ml|h|c)\b|"
    r"sed -i|\btee (?!/tmp/)|git apply|git checkout (?!-b)\S|patch -p|\.write_text\(|"
    r"open\([^)]*,\s*['\"]w|\.write\()")
FACTORY_RE = re.compile(r"(?:^|[;&|\s/])factory\s+([a-z-]+)(?:\s+([a-z-]+))?")
GROUPS = {"run", "ticket", "intent", "module", "config"}
EVIDENCE_RE = re.compile(r'\{[^{}]*"check":\s*"([^"]+)"[^{}]*"result":\s*"([^"]+)"[^{}]*\}')
DEFER_RE = re.compile(
    r"(haven't|have not|didn't|did not|couldn't|could not|wasn't able to|not able to)\s+"
    r"(run|confirm|verify|build|execute)|please run|you (may|should|can) (want to )?run", re.I)
PARK_RE = re.compile(r"\bpark(ed|s|ing)?\b", re.I)


def load_events(path: Path) -> list[dict]:
    events = []
    for line in path.read_text(errors="replace").splitlines():
        try:
            events.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    return events


def tool_calls(events: list[dict]) -> tuple[list[dict], dict[str, dict]]:
    """Ordered tool_use blocks and the tool_result for each tool_use id."""
    calls, results = [], {}
    for event in events:
        content = (event.get("message") or {}).get("content")
        if not isinstance(content, list):
            continue
        for block in content:
            if event.get("type") == "assistant" and block.get("type") == "tool_use":
                calls.append({"id": block.get("id"), "name": block.get("name"),
                              "input": block.get("input") or {},
                              "sub": event.get("parent_tool_use_id") is not None})
            elif event.get("type") == "user" and block.get("type") == "tool_result":
                results[block.get("tool_use_id")] = block
    return calls, results


def result_text(block: dict | None) -> str:
    if not block:
        return ""
    content = block.get("content")
    if isinstance(content, list):
        return "\n".join(c.get("text", "") for c in content if isinstance(c, dict))
    return str(content or "")


HEREDOC_RE = re.compile(r"<<-?\s*(['\"]?)(\w+)\1[^\n]*\n(.*?)\n\s*\2\b", re.S)


def blank_heredocs(cmd: str) -> str:
    """Replace heredoc bodies with spaces of the same length, so offsets survive and text
    written into a file (an 'import pytest' line) is not read as a command."""
    def blank(match: re.Match) -> str:
        start, end = match.span(3)
        body = match.string[start:end]
        return match.group(0).replace(body, re.sub(r"[^\n]", " ", body), 1)
    return HEREDOC_RE.sub(blank, cmd)


def positions(call: dict) -> dict[str, int]:
    """Offset of the last match of each kind inside one call, so 'edit; test' orders correctly."""
    if call["name"] in EDIT_TOOLS:
        return {"edit": 0}
    if call["name"].lower() != "bash":
        return {}
    cmd = str(call["input"].get("command", ""))
    found = {}
    for kind, pattern, text in (("edit", EDIT_BASH_RE, cmd), ("test", TEST_RE, blank_heredocs(cmd))):
        ends = [m.end() for m in pattern.finditer(text)]
        if ends:
            found[kind] = ends[-1]
    return found


def last_index(calls: list[dict], kind: str) -> tuple[int, int]:
    """(call index, offset) of the last occurrence of kind, or (-1, -1)."""
    best = (-1, -1)
    for i, call in enumerate(calls):
        offset = positions(call).get(kind)
        if offset is not None:
            best = (i, offset)
    return best


def classify(call: dict) -> set[str]:
    name = call["name"]
    if name in EDIT_TOOLS:
        return {"edit"}
    if name.lower() != "bash":
        return {name.lower()}
    cmd = str(call["input"].get("command", ""))
    kinds = set()
    if FACTORY_RE.search(cmd):
        kinds.add("factory")
    if TEST_RE.search(blank_heredocs(cmd)):
        kinds.add("test")
    if BUILD_RE.search(cmd):
        kinds.add("build")
    if EDIT_BASH_RE.search(cmd):
        kinds.add("edit")
    if re.search(r"\bgit (commit|checkout -b|switch -c)", cmd):
        kinds.add("git_write")
    return kinds or {"read"}


def factory_subcommand(match: re.Match) -> str:
    first, second = match.groups()
    return f"{first} {second}" if first in GROUPS and second else first


def factory_facts(calls: list[dict], results: dict[str, dict]) -> dict:
    subcommands, lane, parked_out, approval = Counter(), None, False, False
    checks, escalations = Counter(), []
    for call in calls:
        if call["name"].lower() != "bash":
            continue
        cmd = str(call["input"].get("command", ""))
        for match in FACTORY_RE.finditer(cmd):
            subcommands[factory_subcommand(match)] += 1
        out = result_text(results.get(call["id"]))
        if "factory verify" in cmd:
            checks.update(f"{c}:{r}" for c, r in EVIDENCE_RE.findall(out))
            if re.search(r'"escalated":\s*true', out):
                escalations += re.findall(r'"([^"]*(?:tier|lines changed|protected)[^"]*)"', out)
        if "factory begin" in cmd and lane is None:
            found = re.search(r'"lane":\s*"(\w+)"', out)
            lane = found.group(1) if found else "unknown"
        if re.search(r'"phase":\s*"parked"', out):
            parked_out = True
        if re.search(r'"approval_required":\s*true', out):
            approval = True
    return {"factory_calls": dict(sorted(subcommands.items())), "lane": lane,
            "parked_in_output": parked_out, "approval_required_seen": approval,
            "verify_checks": dict(sorted(checks.items())), "escalations": sorted(set(escalations))}


def trial_row(trial: Path) -> dict:
    arm, task = trial.parent.name.split("__", 1)
    result = json.loads((trial / "result.json").read_text())
    exc = result.get("exception_info") or {}
    regrade_path = trial / "regrade" / "regrade.json"
    regrade = json.loads(regrade_path.read_text()) if regrade_path.exists() else {}
    verifier = "".join(p.read_text(errors="replace") for p in sorted((trial / "verifier").glob("*"))
                       if p.is_file()) if (trial / "verifier").exists() else ""
    stream = trial / "agent" / "claude-code.txt"
    events = load_events(stream) if stream.exists() else []
    calls, results = tool_calls(events)
    final = next((e for e in reversed(events) if e.get("type") == "result"), {})
    kinds = [classify(c) for c in calls]
    last_edit, last_test = last_index(calls, "edit"), last_index(calls, "test")
    text = str(final.get("result") or "")
    row = {
        "arm": arm, "task": task, "trial": trial.name,
        "inplace": ((result.get("verifier_result") or {}).get("rewards") or {}).get("reward"),
        "regrade": regrade.get("reward"),
        "inplace_patch_failed": "Failed to apply test patch" in verifier,
        "exception": exc.get("exception_type"),
        "exit_137": "(exit 137)" in str(exc.get("exception_message", "")),
        "cost_harbor_usd": (result.get("agent_result") or {}).get("cost_usd"),
        "cost_usd": final.get("total_cost_usd"), "turns": final.get("num_turns"),
        "seconds": round((final.get("duration_ms") or 0) / 1000, 1),
        "tool_calls": len(calls), "subagent_calls": sum(c["sub"] for c in calls),
        "by_tool": dict(sorted(Counter(c["name"] for c in calls).items())),
        "by_kind": dict(sorted(Counter(k for ks in kinds for k in ks).items())),
        "skills": sorted({str(c["input"].get("skill")) for c in calls if c["name"] == "Skill"}),
        "agents": sorted({str(c["input"].get("subagent_type")) for c in calls
                          if c["name"] in ("Agent", "Task")}),
        "edits": last_edit[0] >= 0,
        "tests_run": last_test[0] >= 0,
        "test_after_last_edit": last_edit[0] >= 0 and last_test > last_edit,
        "cut_mid_call": bool(calls) and calls[-1]["id"] not in results,
        "stop_hook_errors": sum(1 for e in events if e.get("subtype") == "notification"
                                and "stop-hook" in json.dumps(e)),
        "permission_denials": len(final.get("permission_denials") or []),
        "final_mentions_park": bool(PARK_RE.search(text)),
        "final_defers_check": bool(DEFER_RE.search(text)),
        "no_result_event": not final,
    }
    row.update(factory_facts(calls, results))
    row["failure_class"] = failure_class(row)
    return row


def failure_class(row: dict) -> str | None:
    """First matching mechanical class for a trial that failed the regrade, else None."""
    if row["regrade"] == 1.0:
        return None
    if row["exit_137"]:
        return "killed_137"
    if row["exception"] == "AgentTimeoutError":
        return "agent_timeout"
    if row["no_result_event"]:
        return "no_result"
    if row["parked_in_output"] or row["final_mentions_park"]:
        return "parked"
    if not row["edits"]:
        return "no_edit"
    if not row["test_after_last_edit"]:
        return "untested_final_edit"
    return "wrong_after_test"


def summarize(rows: list[dict]) -> str:
    out = ["| arm | trials | regrade pass | in-place pass | patch-apply fails | median cost | "
           "median turns | median calls | test after last edit | defers check | parked |",
           "|---|---|---|---|---|---|---|---|---|---|---|"]
    for arm in sorted({r["arm"] for r in rows}):
        rs = [r for r in rows if r["arm"] == arm]
        med = lambda k: sorted(r[k] or 0 for r in rs)[len(rs) // 2]  # noqa: E731
        out.append(
            f"| {arm} | {len(rs)} | {sum(r['regrade'] == 1.0 for r in rs)} | "
            f"{sum(r['inplace'] == 1.0 for r in rs)} | {sum(r['inplace_patch_failed'] for r in rs)} | "
            f"{med('cost_usd'):.2f} | {med('turns')} | {med('tool_calls')} | "
            f"{sum(r['test_after_last_edit'] for r in rs)} | {sum(r['final_defers_check'] for r in rs)} | "
            f"{sum(r['parked_in_output'] or r['final_mentions_park'] for r in rs)} |")
    out += ["", "Failure classes (regrade failures only):", ""]
    for arm in sorted({r["arm"] for r in rows}):
        classes = Counter(r["failure_class"] for r in rows if r["arm"] == arm and r["failure_class"])
        out.append(f"- {arm}: " + ", ".join(f"{k} {v}" for k, v in sorted(classes.items())))
    stack = [r for r in rows if r["lane"] is not None or r["factory_calls"]]
    if stack:
        checks = Counter(k for r in stack for k in r["verify_checks"])
        out += ["", "Factory mechanics (trials that called the factory CLI):", "",
                f"- lanes: {dict(sorted(Counter(str(r['lane']) for r in stack).items()))}",
                f"- trials per verify check result: {dict(sorted(checks.items()))}",
                f"- trials escalated by tier: {sum(bool(r['escalations']) for r in stack)}",
                f"- trials parked or reporting a park: "
                f"{sum(r['parked_in_output'] or r['final_mentions_park'] for r in stack)}, of which "
                f"the regrade passed {sum((r['parked_in_output'] or r['final_mentions_park']) and r['regrade'] == 1.0 for r in stack)}"]
    return "\n".join(out) + "\n"


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("jobs", type=Path, help="a Harbor jobs directory, e.g. jobs/quality3-r1")
    ap.add_argument("--out", type=Path, required=True, help="directory for forensics outputs")
    opts = ap.parse_args(argv)
    trials = sorted(p.parent for p in opts.jobs.glob("*__*/*/result.json"))
    rows = [trial_row(t) for t in trials]
    opts.out.mkdir(parents=True, exist_ok=True)
    (opts.out / "forensics.jsonl").write_text("".join(json.dumps(r, sort_keys=True) + "\n" for r in rows))
    (opts.out / "forensics.md").write_text(summarize(rows))
    print(summarize(rows))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
