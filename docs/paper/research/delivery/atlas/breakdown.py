"""Descriptive breakdown of the frozen score. No new submission execution."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
DESKS = ("route", "grid", "job", "load", "path")


def describe():
    result = json.loads((HERE / "results.json").read_text())
    table = {}
    for name, arm in result["arms"].items():
        record = json.loads((HERE / "records" / (name + ".json")).read_text())
        rows = []
        for event in record["commits"]:
            score = result["scores"][event["snapshot"]]
            names = score["reports"]
            counts = {d: sum(n.startswith(d + "_") for n in names) for d in DESKS}
            assert sum(counts.values()) == len(names)
            rows.append(dict(elapsed_ms=round(event["ns"] / 1e6), first_window=event["ns"] <= 240*10**9,
                             desks=counts, total=len(names), tests=score["test_count"],
                             withdrawal=len(score["corrections"]), eligible=score["eligible"]))
        table[name] = dict(commits=rows, release_ms=round(record["release_ns"] / 1e6),
                           max_gap_ms=round(record["max_gap_ns"] / 1e6),
                           lost=arm["lost"], retained=arm["retained"])
    return {"schema": 1, "arms": table}


if __name__ == "__main__":
    print(json.dumps(describe(), indent=2, sort_keys=True))
