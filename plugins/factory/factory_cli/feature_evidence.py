"""Read current patch evidence separately from declared feature status."""

from __future__ import annotations

from collections import Counter, defaultdict

from factory_cli import assume, binding, config, feature_select, features, runs, tickets
from factory_cli.common import Context, FactoryError


def _results(selected: dict, evidence: list[dict]) -> dict[str, str]:
    expected, seen = defaultdict(Counter), defaultdict(list)
    for item in selected["tests"]:
        expected[item["feature"]][item["command"]] += 1
    for row in evidence:
        name = row.get("check") if isinstance(row, dict) else None
        if isinstance(name, str) and name.startswith(feature_select.PREFIX):
            seen[name[len(feature_select.PREFIX):]].append(row)
    results = {}
    for fid in selected["selected"]:
        rows = seen[fid]
        results[fid] = "unknown"
        if not rows or not all(isinstance(item.get("command"), str) for item in rows):
            continue
        if expected[fid] != Counter(row["command"] for row in rows):
            continue
        values = [row.get("result") for row in rows]
        if all(value == "pass" for value in values):
            results[fid] = "pass"
        elif all(value == "skipped" for value in values):
            results[fid] = "skipped"
        else:
            results[fid] = next((v for v in ("fail", "error", "inconclusive") if v in values), "unknown")
    results.update({row["feature"]: "skipped" for row in selected["skipped"]})
    return results


def _observations(evidence: list[dict]) -> dict[tuple[str, str], list]:
    seen = defaultdict(list)
    for item in evidence:
        if isinstance(item, dict) and all(isinstance(item.get(k), str) for k in ("check", "command")):
            seen[item["check"], item["command"]].append(item.get("result"))
    return seen


def _latest_attempt(record: dict) -> dict:
    """A newer verification attempt supersedes every earlier pass."""
    for entry in reversed(record["history"]):
        if entry.get("event") in ("verdict", "rerun"):
            return entry if isinstance(entry.get("detail"), dict) else {}
        if entry.get("phase") == "verify" and entry.get("event") in ("advanced", assume.VERIFYING):
            break
    return {}


def passed_commands(record: dict, lock: str | None) -> set[tuple[str, str]]:
    """Unique feature passes from the same run snapshot land validated with binding.check."""
    entry = _latest_attempt(record)
    detail = entry.get("detail", {})
    if entry.get("event") != "verdict" or detail.get("verdict") != "pass" or detail.get("kernel_checks") is not True:
        return set()
    bound = detail.get("binding")
    if not isinstance(bound, dict) or not bound.get("checks") or bound.get("skipped") or bound.get("lock") != lock:
        return set()
    evidence = detail.get("evidence")
    if not isinstance(evidence, list):
        return set()
    return {(check, command) for (check, command), results in _observations(evidence).items()
            if check.startswith(feature_select.PREFIX) and command.strip() and results == ["pass"]}


def _links(selected: dict, evidence: list[dict]) -> list[dict]:
    rows = selected.get("link_checks", [])
    if not rows:
        return []
    seen = _observations(evidence)
    results = []
    for row in rows:
        observed = seen[feature_select.PREFIX + row["reader"], row["command"]]
        if not row["valid"]:
            outcome = "stale"
        elif row["reader"] not in selected["selected"]:
            outcome = "skipped"
        elif len(observed) == 1 and observed[0] in ("pass", "fail", "error", "inconclusive", "skipped"):
            outcome = observed[0]
        else:
            outcome = "unknown"
        results.append({**{k: row[k] for k in ("writer", "reader", "data")}, "result": outcome})
    return results


def summary(selected: dict, evidence: list[dict]) -> dict:
    """Bound the inline report. Full paths, selection reasons and command results have separate views."""
    return {"counts": dict(Counter(_results(selected, evidence).values())),
            "link_checks": dict(Counter(r["result"] for r in _links(selected, evidence))),
            "unmatched": len(selected["unmatched"]), "moves": len(selected.get("moves", []))}


def report(ctx: Context, ticket: str) -> dict:
    record = runs.load(ctx, tickets.validate_id(ticket))
    if record is None:
        raise FactoryError("not_found", f"No run for '{ticket}'")
    detail = _latest_attempt(record).get("detail", {})
    result = {"ticket": ticket, "verdict": detail.get("verdict"), "state": "unverified",
              "checks": {}, "reason": "No kernel pass for the latest attempt.",
              "scope": "Selected commands on this patch only. A pass does not prove every data link or line."}
    if not detail.get("kernel_checks"):
        return result
    if detail.get("verdict") != "pass":
        failed = set()
        for item in detail.get("evidence") or []:
            name = item.get("check") if isinstance(item, dict) else None
            if isinstance(name, str) and name.startswith(feature_select.PREFIX) and item.get("result") == "fail":
                failed.add(name[len(feature_select.PREFIX):])
        return {**result, "last_failed": sorted(failed)}
    try:
        assume.refuse_struck(ctx, record)
        current = binding.check(ctx, record)
        tickets.require_lock(ctx, record)
        if detail["binding"].get("lock") != tickets.lock_id(ctx, ticket):
            return {**result, "state": "stale", "reason": "examples_changed"}
        if current.get("checks") is None:
            return {**result, "state": "stale", "reason": "unbound_verdict"}
        if tickets.lock_path(ctx, ticket).exists() and not tickets.verify(ctx, ticket)["ok"]:
            return {**result, "state": "stale", "reason": "examples_changed"}
    except binding.DroppedReaders as exc:
        return {**result, "state": "stale", "reason": exc.code, "coverage_gaps": {"lost_readers": exc.readers}}
    except FactoryError as exc:
        return {**result, "state": "stale", "reason": exc.code}
    if current.get("skipped") or detail["binding"].get("skipped"):
        return {**result, "state": "stale", "reason": "unreadable_paths"}
    paths = current["checks"]["paths"]
    feats = features.load(ctx) or {}
    start = current["checks"].get("feature_base")
    chosen = feature_select.select_change(ctx, start or record["base_sha"], feats, paths, explain=True)
    if binding.snapshot(paths, config.load(ctx).get("checks", {}), chosen, start) != current["checks"]:
        return {**result, "state": "stale", "reason": "checks_changed"}
    if assume.repeated_answer_check(record):
        result["decision_review"] = assume.review_hint(record)
    checks = _results(chosen, detail.get("evidence") or [])
    for fid in chosen["selected"]:
        if checks[fid] not in ("pass", "skipped", "inconclusive"):
            checks[fid] = "unknown"
    if "pass" in checks.values():
        result["inspect"] = ("For the exact commands, read the latest event privately with "
                             f"{ctx.prog} run show TICKET --check 'feature ID'. Use an ID marked pass in checks. "
                             "A pass covers only what those checks assert.")
    return {**result, "state": "current", "reason": None, "checks": checks,
            "link_checks": _links(chosen, detail.get("evidence") or []),
            "reasons": chosen["reasons"], "unmatched": chosen["unmatched"],
            "coverage_gaps": chosen["coverage_gaps"]}
