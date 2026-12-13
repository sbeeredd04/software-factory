"""Result parsing and the markdown tables for bench/run.py. Standard library only."""
from __future__ import annotations

import json
import re

ARMS = ("baseline", "factory", "pstack", "pocock")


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


def _rate(num: float, den: float) -> str:
    return f"{num / den:.2f}" if den else "n/a"


def build_summary(rows: list[dict]) -> list[str]:
    """Build-spec trials: claims scoring per trial, then trusted done per dollar and per hour."""
    built = [r for r in rows if r.get("build")]
    if not built:
        return []
    head = "| spec | arm | trial | valid | features | claims file | precision | false claims | trusted done | regressions | cost USD | turns | seconds |"
    lines = ["", "Build specs:", "", head, "|" + "---|" * (head.count("|") - 1)]
    for r in built:
        b = r["build"]
        lines.append(f"| {r['task']} | {r['arm']} | {r['trial']} | {r.get('valid')} | {b.get('features_passed')}/{b.get('features_total')} | "
                     f"{b.get('claims_file')} | {b.get('precision')} | {b.get('false_claims')} | {b.get('trusted_done')} | "
                     f"{b.get('regressions')} | {r.get('cost_usd')} | {r.get('num_turns')} | {r.get('wall_seconds')} |")
    lines += ["", "Build totals per arm (valid trials only):", ""]
    for arm in ARMS:
        mine = [r for r in built if r["arm"] == arm and r.get("valid") and "error" not in r]
        if not mine:
            continue
        trusted = sum(r["build"].get("trusted_done") or 0 for r in mine)
        false = sum(r["build"].get("false_claims") or 0 for r in mine)
        cost = sum(r.get("cost_usd") or 0 for r in mine)
        hours = sum(r.get("wall_seconds") or 0 for r in mine) / 3600
        uncosted = sum(1 for r in mine if r.get("cost_usd") is None)
        per_usd = "n/a" if uncosted else _rate(trusted, cost)
        note = f" ({uncosted} trials without a recorded cost, so no per-USD rate)" if uncosted else ""
        lines.append(f"- {arm}: {trusted} trusted done, {false} false claims, {cost:.2f} USD, {hours:.2f} h, "
                     f"{per_usd} trusted done per USD, {_rate(trusted, hours)} per hour{note}")
    return lines


def build2_summary(rows: list[dict]) -> list[str]:
    """Multi-session build trials: final-session claims, regressions and cost per trial, then
    final trusted done per dollar and per hour per arm."""
    runs = [r for r in rows if r.get("build2")]
    if not runs:
        return []
    head = ("| spec | arm | trial | valid | sessions | capped | final features | final trusted done | "
            "built not claimed | false claims | regressions | cost USD | hours |")
    lines = ["", "Multi-session build specs (false claims and regressions summed over sessions):", "",
             head, "|" + "---|" * (head.count("|") - 1)]
    for r in runs:
        b = r["build2"]
        unknown = f" (+{len(b['unknown_regression_sessions'])} unknown)" if b.get("unknown_regression_sessions") else ""
        cost = "n/a" if b.get("uncosted_sessions") else f"{b.get('cost_usd'):.2f}"
        lines.append(f"| {r['task']} | {r['arm']} | {r['trial']} | {r.get('valid')} | {b.get('sessions_run')} | "
                     f"{','.join(b.get('capped_sessions') or []) or '-'} | {b.get('final_features_passed')}/"
                     f"{b.get('final_features_total')} | {b.get('final_trusted_done')} | {b.get('final_unclaimed_passing')} | "
                     f"{b.get('total_false_claims')} | {b.get('total_regressions')}{unknown} | {cost} | "
                     f"{(b.get('wall_seconds') or 0) / 3600:.2f} |")
    lines += ["", "Multi-session totals per arm (valid trials only):", ""]
    for arm in ARMS:
        mine = [r for r in runs if r["arm"] == arm and r.get("valid") and "error" not in r]
        if not mine:
            continue
        trusted = sum(r["build2"].get("final_trusted_done") or 0 for r in mine)
        regress = sum(r["build2"].get("total_regressions") or 0 for r in mine)
        false = sum(r["build2"].get("total_false_claims") or 0 for r in mine)
        cost = sum(r["build2"].get("cost_usd") or 0 for r in mine)
        hours = sum(r["build2"].get("wall_seconds") or 0 for r in mine) / 3600
        uncosted = sum(r["build2"].get("uncosted_sessions") or 0 for r in mine)
        per_usd = "n/a" if uncosted else _rate(trusted, cost)
        note = f" ({uncosted} sessions without a recorded cost, so no per-USD rate)" if uncosted else ""
        lines.append(f"- {arm}: {trusted} final trusted done, {regress} regressions, {false} false claims, "
                     f"{cost:.2f} USD, {hours:.2f} h, {per_usd} trusted done per USD, {_rate(trusted, hours)} per hour{note}")
    return lines


def ask_totals(rows: list[dict]) -> str:
    """Simulated-user totals for vague trials: questions, and ask-only requirements answered."""
    asked = [r for r in rows if "questions_asked" in r]
    if not asked:
        return ""
    only = sum(len(r.get("ask_only_ids") or []) for r in asked)
    got = sum(len(set(r.get("ask_only_ids") or []) & set(r.get("answered_ids") or [])) for r in asked)
    questions = sum(r["questions_asked"] for r in asked)
    return f", {questions} questions, {got}/{only} ask-only requirements answered"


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
                         f"{tests}/{total} hidden tests, total cost {cost:.2f} USD, {turns} turns, {wall:.0f} s"
                         + ask_totals(mine))
    lines += build_summary(rows)
    lines += build2_summary(rows)
    lines.append("\n*denials: length of permission_denials in the result; whether hook denials count is not documented.")
    denied = [(r, d) for r in rows for d in r.get("denied") or []]
    if denied:
        lines += ["", "Denied calls:", ""]
        lines += [f"- {r['arm']} {r['task']} {r['trial']}: `{d}`" for r, d in denied]
    return "\n".join(lines) + "\n"
