"""Extract only run events needed to distinguish local checks from snapshot scores."""
from datetime import datetime
import json
from pathlib import Path
import sys


def summarize(run, epoch_ns):
    moves = []
    for event in run["history"]:
        name = event["event"]
        if name not in ("frozen", "unfrozen", "verdict", "report"):
            continue
        detail = event["detail"]
        timestamp = datetime.fromisoformat(event["at"]).timestamp()
        row = {"event": name, "approx_elapsed_s": round(timestamp - epoch_ns / 1e9, 1)}
        if name == "frozen":
            row["baseline_recorded"] = bool(detail.get("base_sha") and detail.get("lock"))
            row["lock"] = detail.get("lock")
        if name in ("verdict", "report"):
            row["verdict"] = detail.get("verdict")
        if name == "verdict":
            row["checks"] = [{"check": "example" if "examples/" in x["check"] else x["check"],
                              "result": x["result"]} for x in detail["evidence"]]
        moves.append(row)
    return {"phase": run["phase"], "events": moves}


def capture(root):
    output = {"schema": 1, "arms": {}}
    for key, arm in [("B", "candidate"), ("C", "prior")]:
        base = root / key
        epoch_ns = int((base / "epoch").read_text())
        runs = [json.loads(p.read_text()) for p in (base / "repo/.factory/runs").glob("*.json")]
        ordered = sorted(runs, key=lambda r: r["history"][0]["at"])
        output["arms"][arm] = [summarize(record, epoch_ns) for record in ordered]
    return output


if __name__ == "__main__":
    print(json.dumps(capture(Path(sys.argv[1])), sort_keys=True, indent=2))
