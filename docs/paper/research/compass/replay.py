"""Recount saved deliveries and separate observed probes from passing software."""

import json
import statistics as stats
from pathlib import Path


def read():
    return json.loads(Path(__file__).with_name("outcomes.json").read_text())


def require(condition):
    if not condition:
        raise ValueError("inconsistent study record")


def green(candidate):
    h = candidate["hidden"]
    counts = list(h["categories"].values())
    require(h["total"] == sum(v["total"] for v in counts))
    require(h["passed"] == sum(v["passed"] for v in counts))
    require(len(h["failed"]) == h["total"] - h["passed"])
    return candidate["visible"] == 0 and not h["failed"]


def recount(data):
    cells = {}
    arms = ("base", "draft")
    cases = {a + b for a in "ml" for b in "123"}
    for row in data["rows"]:
        key = case, arm = row["case"], row["arm"]
        require(key not in cells)
        area = "marsh" if case[0] == "m" else "loft"
        controls = data["controls"]
        ref = controls[area + "/reference.py"]
        bad = controls[f"{area}/{case}/app.py"]
        require(ref["passed"] == ref["total"] == bad["total"] > bad["passed"])
        start, stop = row["opened"], row["end"]
        require(row["dispatch"] <= start <= stop <= row["returned"] <= row["join"])
        events, edits = row["events"], row["edits"]
        require(edits and edits[-1]["sha"] == row["submitted"]["sha"])
        require(all(start <= e["t"] <= stop for e in events + edits))
        require(all(e["hidden"]["total"] == ref["total"] for e in [*edits, row["submitted"]]))
        qualifies = green(row["submitted"]) and row["protected"] and stop - start <= 180
        observed = row["observation"]["event"]
        seconds = None
        if observed is not None:
            require(1 <= observed <= len(events))
            event = events[observed - 1]
            require(event["kind"] == "probe" and event["sha"] == row["orig"] and event["t"] < edits[0]["t"])
            seconds = event["t"] - start
        passed = [green(e) for e in edits]
        visible = [e["t"] - start for e in events if e["kind"] == "check" and e["code"] == 0]
        cells[key] = {
            "accepted": qualifies, "observed": seconds is not None, "probe_s": seconds,
            "prepare_s": row["prep"], "startup_s": start - row["dispatch"], "submit_s": stop - start,
            "return_s": row["returned"] - row["dispatch"], "join_s": row["join"] - row["dispatch"],
            "visible_s": min(visible, default=None), "first_edit_s": edits[0]["t"] - start,
            "first_green_s": next((e["t"] - start for e, ok in zip(edits, passed) if ok), None),
            "edits": len(edits), "extra_edits": len(edits) - 1,
            "regressed": any(a and not b for a, b in zip(passed, passed[1:])),
            "questions": row["questions"], "help": row["help"], "words": row["words"],
            "checks": sum(e["kind"] == "check" for e in events),
            "probes": sum(e["kind"] == "probe" for e in events),
        }
    require(set(cells) == {(c, a) for c in cases for a in arms})
    require(len({r["id"] for r in data["rows"]}) == 12)
    for case in cases:
        require(len({r["orig"] for r in data["rows"] if r["case"] == case}) == 1)
    summary = {}
    for arm in arms:
        cohort = [cells[c, arm] for c in sorted(cases)]
        summary[arm] = {}
        for field in cohort[0]:
            values = [r[field] for r in cohort if r[field] is not None]
            if field.endswith("_s") or field == "words":
                summary[arm][field] = round(stats.median(values), 3) if values else None
            else:
                summary[arm][field] = sum(values)
    pairs = {}
    for case in sorted(cases):
        a, b = [cells[case, arm] for arm in arms]
        pairs[case] = [[v["accepted"], v["observed"], round(v["submit_s"], 2)] for v in (a, b)]
    summary["pairs"] = pairs
    for metric in ("submit_s", "probe_s"):
        gaps = [cells[c, "draft"][metric] - cells[c, "base"][metric] for c in cases
                if all(cells[c, a][metric] is not None for a in arms)]
        summary[metric] = {"pairs": len(gaps), "median_delta": round(stats.median(gaps), 3) if gaps else None}
    summary["lookup_us"] = {k: stats.median(v) / 1000 for k, v in data["lookup_ns"].items()}
    summary["wall_s"] = round(max(r["join"] for r in data["rows"]) - min(r["dispatch"] for r in data["rows"]), 2)
    return summary


if __name__ == "__main__":
    print(json.dumps(recount(read()), indent=2))

