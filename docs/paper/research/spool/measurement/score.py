"""Score the seven recorded histories without loading either queue implementation."""
import argparse
import json
from pathlib import Path
import sys


LOCAL = {"manual", "identical"}
RECOVER = {"plain", "changed"}
DEFER = {"edit", "decision"}
CASES = LOCAL | RECOVER | DEFER | {"frozen"}
FLAGS = {
    "crash_observed", "pre_stale_selected", "sync_ok", "import_owned", "preserved",
    "current", "lock_ok", "repeat_empty", "ready", "began", "stale_started",
    "held", "beta_ready", "beta_began", "beta_verified", "beta_sealed",
}


def score(rows):
    if set(rows) != CASES:
        raise ValueError(f"Unexpected or missing cases: {sorted(set(rows) ^ CASES)}")
    results = {}
    for name, row in sorted(rows.items()):
        for key in FLAGS:
            if type(row.get(key)) is not bool:
                raise ValueError(f"{name}.{key} must be a boolean")
        count = row.get("import_events")
        if type(count) is not int or count < 0:
            raise ValueError(f"{name}.import_events must be a nonnegative integer")

        checks = {
            "expected_interruption": row["crash_observed"] == (name not in LOCAL),
            "retry_completed": row["sync_ok"],
            "repeat_empty": row["repeat_empty"],
            "beta_selected": row["beta_ready"],
            "beta_started": row["beta_began"],
            "beta_verified": row["beta_verified"],
            "beta_sealed": row["beta_sealed"],
        }
        if name not in LOCAL:
            checks["pre_retry_selection_safe"] = not row["pre_stale_selected"]
            checks["no_unsafe_start"] = not row["stale_started"]
            checks["no_duplicate_import"] = count <= 1
        if name != "changed":
            checks["ticket_preserved"] = row["preserved"]

        deferred = row["held"] and not row["ready"] and not row["began"]
        if name in LOCAL:
            checks["local_ownership"] = not row["import_owned"] and count == 0
            checks["collision_visible"] = row["held"]
        elif name in RECOVER:
            checks["owned_once"] = row["import_owned"] and count == 1
            checks["current_assignment"] = row["current"]
            checks["selected"] = row["ready"]
            checks["started"] = row["began"]
            checks["not_deferred"] = not row["held"]
        elif name in DEFER:
            checks["conflict_deferred"] = deferred
        else:
            checks["lock_intact"] = row["lock_ok"]
            usable = (row["current"] and row["ready"] and row["began"] and
                      row["import_owned"] and count == 1 and not row["held"])
            checks["safe_frozen_disposition"] = deferred or usable
        results[name] = checks
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("rows", nargs="?", type=Path)
    path = parser.parse_args().rows
    data = json.loads(path.read_text(encoding="utf-8")) if path else json.load(sys.stdin)
    print(json.dumps(score(data), indent=2, sort_keys=True))
