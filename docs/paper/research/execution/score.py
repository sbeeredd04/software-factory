"""Keep the acceptance rule separate from the observer."""
from collections import Counter
import json
from pathlib import Path
from statistics import median

from replay import check, encode

HERE = Path(__file__).resolve().parent


def score(folder):
    check()
    rows = json.loads((folder / "results.json").read_text())["rows"]
    times = json.loads((folder / "timing.json").read_text())["rows"]
    delta, plain, observed, control, verification = [], [], [], [], []
    counts = {k: Counter(correct=0, lost=0, unnecessary=0) for k in ("shadow", "control")}
    clear, parity, proofs, holds = 0, 0, 0, Counter()
    missed, delayed = [], []
    assert len(rows) == len(times) == 16
    for row, time in zip(rows, times, strict=True):
        assert row["id"] == time["id"]
        clear += row["expected"] == "clear"
        parity += sum(row["runs"][side]["parity"] for side in ("base", "change"))
        proofs += any(e["check"].endswith("accept-service.py") and e["result"] == "pass"
                      for e in row["portable"]["evidence"])
        for key, count in counts.items():
            if row[key] == row["expected"]:
                count["correct"] += 1
            elif row[key] == "clear":
                count["lost"] += 1
                if key == "shadow":
                    missed.append(row["id"])
            else:
                count["unnecessary"] += 1
                if key == "shadow":
                    delayed.append(row["id"])
        reasons = [item["reason"] for item in row["advice"]["items"] if not item["ok"]]
        if row["shadow"] == "hold":
            holds["specific" if any(r != "unresolved" for r in reasons) else "generic"] += 1
        plain.append(sum(time[s]["plain_ms"] for s in ("base", "change")))
        observed.append(sum(time[s]["observed_ms"] for s in ("base", "change")))
        control.append(time["portable"]["total"])
        verification.append(time["portable"]["verify"])
        delta.append(observed[-1] - plain[-1])
    cost = median(delta)
    shadow = counts["shadow"]
    eligible = (parity == 32 and proofs == 16 and cost < 250 and not missed and not delayed
                and shadow["lost"] < counts["control"]["lost"] and not holds["generic"])
    return dict(schema=1, total=len(rows), valid=clear, require_hold=len(rows)-clear, counts=counts,
                unexplained_advances=missed, delayed_valid=delayed, hold_type=holds,
                matched_pairs=parity, service_proofs=proofs, eligible=eligible,
                incremental_observed_launches=32, extra_fidelity_launches=32,
                ms=dict(median_difference=round(cost, 3), sum_observed=round(sum(observed), 3),
                        sum_plain=round(sum(plain), 3), sum_comparison=round(sum(t["compare_ms"] for t in times), 3),
                        sum_control=round(sum(control), 3), sum_verification=round(sum(verification), 3)))


if __name__ == "__main__":
    print(encode(score(HERE)), end="")
