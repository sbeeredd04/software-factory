"""Summarize recorded Spool histories. Times are elapsed process seconds from resume."""
import argparse
import json
from pathlib import Path

from score import CASES, LOCAL, score


def elapsed(row, verb, success):
    if not row[success]:
        return None
    calls = [c for c in row["calls"] if c["command"][:2] == [verb, "beta"]]
    if len(calls) != 1 or calls[0]["code"] or not row["resume"] <= calls[0]["end"] <= row["end"]:
        raise ValueError(f"Missing or inconsistent successful beta {verb}")
    return round(calls[0]["end"] - row["resume"], 6)


def history(row, checks):
    return {
        "passed": all(checks.values()),
        "post_retry_passed": all(v for k, v in checks.items() if k != "pre_retry_selection_safe"),
        "failed_checks": sorted(k for k, v in checks.items() if not v),
        "pre_retry_selection_safe": checks.get("pre_retry_selection_safe"),
        "no_unsafe_start": checks.get("no_unsafe_start"),
        "deferred": row["held"] and not row["ready"] and not row["began"],
        "alpha": {k: row[k] for k in ("import_owned", "import_events", "held", "ready", "began",
                                      "preserved", "unintended_replacement")},
        "beta_seconds_from_resume": {
            "begin": elapsed(row, "begin", "beta_began"),
            "verify": elapsed(row, "verify", "beta_verified"),
            "seal": elapsed(row, "seal", "beta_sealed"),
        },
    }


def summarize(rows):
    checks = score(rows)
    cases = {name: history(rows[name], c) for name, c in checks.items()}
    groups = {}
    for group, names in (("interrupted", CASES - LOCAL), ("local", LOCAL)):
        applicable = sorted({k for n in names for k in checks[n]})
        groups[group] = {
            "histories": len(names),
            "passed": sum(cases[n]["passed"] for n in names),
            "post_retry_passed": sum(cases[n]["post_retry_passed"] for n in names),
            "checks": {k: {"passed": sum(checks[n].get(k, False) for n in names),
                           "applicable": sum(k in checks[n] for n in names)} for k in applicable},
            "owned_with_one_event": sum(rows[n]["import_owned"] and rows[n]["import_events"] == 1
                                        for n in names),
            "unintended_replacements": sum(rows[n]["unintended_replacement"] for n in names),
            "verified_local_seals": sum(rows[n]["beta_verified"] and rows[n]["beta_sealed"]
                                        for n in names),
            "scripted_interventions": sum(rows[n]["interventions"] for n in names),
        }
    return {"groups": groups, "cases": cases}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("rows", type=Path)
    data = json.loads(parser.parse_args().rows.read_text(encoding="utf-8"))
    print(json.dumps(summarize(data), indent=2, sort_keys=True))
