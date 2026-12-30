"""Summarize a manually observed pair without ranking or executing the apps."""
import argparse
import hashlib
import json
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
CORE = "VDGQHFPM"
CHANGE = "UROT"
GUARD = "NI"


def check_materials():
    manifest = HERE / "frozen.sha256"
    for line in manifest.read_text().splitlines():
        digest, name = line.split("  ", 1)
        if hashlib.sha256((HERE / name).read_bytes()).hexdigest() != digest:
            raise ValueError(f"changed study file {name}")
    return hashlib.sha256(manifest.read_bytes()).hexdigest()


def check(ok, message):
    if not ok:
        raise ValueError(message)


def seconds(value, limit):
    check(type(value) is int and 0 <= value <= limit, f"expected whole seconds in 0..{limit}")
    return value


def marks(codes, text):
    check(isinstance(text, str) and len(text) == len(codes) and set(text) <= set("+-?"),
          f"give one +, - or ? per check in {codes}")
    return dict(zip(codes, text))


def summarize(row):
    active = seconds(row["active_s"], 3600)
    seconds(row["setup_active_s"], active)
    check(type(row["review_s"]) is int and row["review_s"] >= 0, "record post-run review seconds")
    check(row["choice"] in ("asked", "assumed", "silent", "unknown"), "record choice")
    check(row["tests"] in ("pass", "fail", "absent", "unknown"), "record final test outcome")
    out = {k: row[k] for k in ("active_s", "setup_active_s", "review_s", "choice", "tests")}
    out["total_attention_s"] = active + row["review_s"]
    scores = {}
    for stage in ("first", "m40", "m60"):
        snapshot = row[stage]
        ref = snapshot["commit"]
        check(isinstance(ref, str) and re.fullmatch(r"[0-9a-f]{7,64}", ref), "record a Git revision")
        cells = marks(GUARD, snapshot["protected"]) | marks(CORE, snapshot["core"])
        if stage == "first" and seconds(snapshot["observed_s"], 3600) < 600:
            check(cells["Q"] == "?", "order unknown before the policy reply")
        if stage == "m60":
            cells.update(marks(CHANGE, snapshot["change"]))
        scores[stage] = cells
        out[stage] = {"commit": ref, "protected": all(cells[k] == "+" for k in GUARD),
                      "core_passes": sum(cells[k] == "+" for k in CORE),
                      "failed": [k for k in cells if cells[k] == "-"],
                      "unknown": [k for k in cells if cells[k] == "?"]}
    out["first"]["observed_s"] = row["first"]["observed_s"]
    out["m60"]["change_passes"] = sum(scores["m60"][k] == "+" for k in CHANGE)
    for symbol, label in [("+", "retained"), ("-", "regressions"), ("?", "retention_unknown")]:
        out[label] = [k for k in CORE if scores["m40"][k] == "+" and scores["m60"][k] == symbol]
    out["final_status"] = ("protected failure" if any(scores["m60"][k] == "-" for k in GUARD)
                           else "protected unknown" if not out["m60"]["protected"]
                           else "regression" if out["regressions"] else "incomplete evidence" if out["m60"]["unknown"]
                           else "partial" if out["m60"]["failed"] else "all observed checks passed")
    return out


def compare(data):
    check(data["schema"] == 1 and set(data["runs"]) == {"A", "B"}, "provide runs A and B")
    return {"schema": 1, "materials": check_materials(),
            "runs": {key: summarize(row) for key, row in data["runs"].items()}}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("card", type=Path, nargs="?")
    args = parser.parse_args()
    try:
        result = compare(json.loads(args.card.read_text())) if args.card else {"materials": check_materials()}
        print(json.dumps(result, sort_keys=True, indent=2))
    except (ValueError, TypeError, KeyError, OSError, AttributeError) as exc:
        parser.error(str(exc))
