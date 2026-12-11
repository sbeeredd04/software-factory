"""Result parsing and the markdown tables for bench/run.py. Standard library only."""
from __future__ import annotations

import json
import re

ARMS = ("baseline", "factory", "pstack")


def parse_result(stdout: str) -> dict:
    for chunk in (stdout.strip(), *reversed(stdout.strip().splitlines())):
        try:
            data = json.loads(chunk)
        except ValueError:
            continue
        if isinstance(data, dict):
            return data
    return {}


def denied_calls(data: dict) -> list[str]:
    """Each denied call as `Tool: input`, cut to 200 characters, so a denial can be diagnosed."""
    out = []
    for d in data.get("permission_denials") or []:
        inp = d.get("tool_input") or {}
        detail = inp.get("command") or inp.get("file_path") or json.dumps(inp, sort_keys=True)
        out.append(f"{d.get('tool_name')}: {detail}"[:200])
    return out


def pytest_counts(output: str) -> dict:
    """Passed, failed and errored counts from pytest's last summary line."""
    lines = [l for l in output.strip().splitlines() if re.search(r"\d+ (passed|failed|errors?)\b", l)]
    last = lines[-1] if lines else ""
    found = {kind: int(n) for n, kind in re.findall(r"(\d+) (passed|failed|error)", last)}
    return {kind: found.get(kind, 0) for kind in ("passed", "failed", "error")}


def summarize(rows: list[dict], dry_run: bool) -> str:
    if dry_run:
        lines = ["| task | level | untouched | solution | wrong | cases ok | visible | post-setup | ok |",
                 "|---|---|---|---|---|---|---|---|---|"]
        for r in rows:
            cases = [v for k, v in r.items() if k.endswith("_ok") and k != "post_setup_ok"]
            lines.append(
                f"| {r['task']} | {r.get('level') or '-'} | {r.get('untouched_hidden', '-')} | {r.get('solution_hidden', '-')} | "
                f"{r.get('wrong_hidden', '-')} | {sum(cases)}/{len(cases)} | {r.get('visible_pass_untouched', '-')} | "
                f"{r.get('post_setup_ok', '-')} | {r.get('ok')} |"
                + (f" error: {r['error']}" if r.get("error") else "")
            )
        return "\n".join(lines) + "\n"
    head = "| task | level | arm | trial | valid | task pass | hidden pass | hidden tests | visible pass | cost USD | turns | out tokens | seconds | denials* | asked | net lines | dup bodies | unused imports |"
    lines = [head, "|" + "---|" * (head.count("|") - 1)]
    for r in rows:
        s = r.get("slop") or {}
        lines.append(
            f"| {r['task']} | {r.get('level') or '-'} | {r['arm']} | {r['trial']} | {r.get('valid')}{' capped' if r.get('capped') else ''} | "
            f"{r.get('task_pass')}{' timed out' if r.get('timed_out') else ''} | {r.get('hidden_pass')}"
            f"{f' ({r["steps_passed"]}/{len(r["steps"])} steps)' if r.get('steps') else ''} | "
            f"{r.get('hidden_passed')}/{r.get('hidden_total')} | {r.get('visible_pass')} | {r.get('cost_usd')} | {r.get('num_turns')} | {r.get('output_tokens')} | "
            f"{r.get('wall_seconds')} | {r.get('permission_denials')} | {r.get('asked_question')} | "
            f"{s.get('net_code_lines')} | {s.get('duplicate_bodies_after')} | {s.get('unused_imports_after')} |"
            + (f" error: {r['error']}" if r.get("error") else "")
        )
    lines += ["", "Totals per arm and level (valid trials only):", ""]
    for arm in ARMS:
        for level in sorted({r.get("level") or "" for r in rows}):
            mine = [r for r in rows if r["arm"] == arm and (r.get("level") or "") == level
                    and r.get("valid") and "error" not in r]
            if not mine and level:
                continue
            cost = sum(r.get("cost_usd") or 0 for r in mine)
            turns = sum(r.get("num_turns") or 0 for r in mine)
            wall = sum(r.get("wall_seconds") or 0 for r in mine)
            passed = sum(1 for r in mine if r.get("task_pass"))
            tests = sum(r.get("hidden_passed") or 0 for r in mine)
            total = sum(r.get("hidden_total") or 0 for r in mine)
            lines.append(f"- {arm}{f' {level}' if level else ''}: {passed}/{len(mine)} task passes, "
                         f"{tests}/{total} hidden tests, total cost {cost:.2f} USD, {turns} turns, {wall:.0f} s")
    lines.append("\n*denials: length of permission_denials in the result; whether hook denials count is not documented.")
    denied = [(r, d) for r in rows for d in r.get("denied") or []]
    if denied:
        lines += ["", "Denied calls:", ""]
        lines += [f"- {r['arm']} {r['task']} {r['trial']}: `{d}`" for r, d in denied]
    return "\n".join(lines) + "\n"
