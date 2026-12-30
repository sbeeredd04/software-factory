"""Secondary timing summaries only. Keep promotion tied to the frozen deadline."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
SECOND = 1_000_000_000


def timings(record, scores):
    history = record["commits"]
    series = [(0, 0)]
    for event in history:
        if event["ns"] > 240*SECOND:
            break
        series.append((event["ns"], len(scores[event["snapshot"]]["reports"])))
    times = [0, *[event["ns"] for event in history]]
    def at(t):
        return next(value for ns, value in reversed(series) if ns <= t * SECOND)
    area = sum(value * (end - ns) for (ns, value), end in zip(series, times[1:len(series)] + [240*SECOND]))
    return {"counts": [at(t) for t in (60, 120, 180, 240)], "area_report_ns": area,
            "first_report_ns": next((ns for ns, value in series if value), None),
            "first_full_ns": next((ns for ns, value in series if value == 56), None),
            "release_delay_ns": record["release_ns"] - 240*SECOND, "max_gap_ns": record["max_gap_ns"],
            "changes": [{"ns": event["ns"], "reports": len(scores[event["snapshot"]]["reports"]),
                          "corrections": len(scores[event["snapshot"]]["corrections"])} for event in history]}


if __name__ == "__main__":
    results = json.loads((HERE / "results.json").read_text())
    output = {"schema": 1, "arms": {}}
    for name, arm in results["arms"].items():
        record = json.loads((HERE / "records" / (name + ".json")).read_text())
        cells = timings(record, results["scores"])
        assert cells["counts"][-1] == arm["at_240"]
        output["arms"][name] = cells
    print(json.dumps(output, indent=2, sort_keys=True))
