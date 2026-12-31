"""Audit saved Aisle views and timing, then execute the archived programs."""

from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
ARCHIVE = {
    "comparison.jsonl": "8022641dfc9de26b8429b12c4c772a63152d2f49398a81f207f27a4c9506e714",
    "observations.jsonl": "8fa82c52b0cc1586d919072675dd2811d18d29bccb4fbceeeee5e8e467561ef0",
}


def require(condition, message):
    if not condition:
        raise SystemExit(message)


def read(name):
    data = (ROOT / name).read_bytes()
    require(sha256(data).hexdigest() == ARCHIVE[name], f"Changed record in {name}")
    return [json.loads(row) for row in data.splitlines()]


def captured(data, digest):
    stdout = (json.dumps(data, indent=2, sort_keys=True, ensure_ascii=False) + "\n").encode()
    require(sha256(stdout).hexdigest() == digest, "Capture digest mismatch")
    return stdout


def compare():
    pairs = read("comparison.jsonl")
    require([p["command"] for p in pairs] == ["work", "scope", "assignment", "intent"],
            "Missing comparison")
    for p in pairs:
        left = captured(p["allowed"], p["allowed_sha256"])
        right = captured(p["held"], p["held_sha256"])
        require((left != right) == (p["command"] == "intent"), "Unexpected order sensitivity")
        print(p["command"], len(left), len(right), "identical" if left == right else "different")
    return {key: pairs[-1][key]["active"][0]["text"] for key in ("allowed", "held")}


def audit(orders):
    rows = read("observations.jsonl")
    cases = {(r["arm"], r["wave"]): r for r in rows}
    require(len(rows) == len(cases) == 4, "Expected four distinct returns")
    for wave in ("first", "second"):
        ends = []
        for arm in ("fern", "birch"):
            row = cases[arm, wave]
            view = row["status"]
            captured(view, row["snapshot_sha256"])
            runs = {r["ticket"]: r for r in view["runs"]}
            pick, reason = (("standby", "review_required") if wave == "first"
                            else ("vouchers", "pr_green"))
            cue = runs["vouchers"]["wait" if wave == "first" else "attention"]
            require(view["selection"]["ticket"] == pick and cue["pr"] == 7 and
                    cue["reason"] == reason, "Wrong selection or wait")
            require(0 < row["status_end"] < row["order_end"] <= row["join"] <= 360 and
                    row["offset"] >= 0, "Unexpected clock order")
            ends.append(row["offset"] + row["join"])
            edits = row["first_edits"]
            starts = row["formal_starts"]
            require(all(0 < t < row["join"] for t in row["manual_suite_starts"]), "Invalid probe time")
            if row["verify_end"] is not None:
                require(row["order_end"] < row["verify_end"] < row["join"], "Invalid verify time")
            if row["verification"] == "pass":
                require(set(edits) == {"desk.py", "test_desk.py"} and len(starts) == 8 and
                        row["order_end"] < edits["test_desk.py"] <=
                        edits["desk.py"] < min(starts) <= max(starts) <= row["verify_end"] < row["join"],
                        "Missing or misplaced work")
            else:
                require(not edits and not starts and view["revision"] == row["local_head"],
                        "Unexpected edits or formal starts")
            print(arm, wave, pick, row["order_id"], row["verification"], row["local_head"][:8])
        print(f"{wave} launch through last join: {max(ends):.3f} s")
    a, b = cases["fern", "first"], cases["birch", "first"]
    c, d = cases["fern", "second"], cases["birch", "second"]
    require([r["verification"] for r in (a, b, c, d)] == ["pass", "none", "wrong_phase", "pass"],
            "Wrong verification sequence")
    require(a["order"] == c["order"] == orders["allowed"] and b["order"] == orders["held"]
            and d["order_id"] == "I2" and d["order"] not in orders.values(), "Incorrect release orders")
    require(a["local_head"] != d["local_head"] and
            a["local_head"] == c["local_head"] and b["local_head"] == d["status"]["revision"]
            and b["local_head"] != d["local_head"], "Incorrect continuation")


if __name__ == "__main__":
    audit(compare())
    sys.stdout.flush()
    sys.exit(subprocess.call([sys.executable, "-IB", ROOT / "product/product.py"]))
