"""Recount the saved wall-clock observations without invoking a host or model."""
import json
from pathlib import Path
from statistics import median, quantiles

rows = [json.loads(line) for line in Path(__file__).with_name("starts.jsonl").read_text().splitlines()]
names = ["help", "usage", "error", "next", "work", "brief"]
if sorted((r["case"], r["n"]) for r in rows) != sorted((k, n) for k in names for n in range(-2, 24)):
    raise ValueError("expected two warmup pairs and 24 measured pairs per command")

for name in [*names, "all"]:
    measured = [r for r in rows if r["n"] >= 0 and name in (r["case"], "all")]
    gains = [r["old"] - r["new"] for r in measured]
    pct = median(100 * delta / r["old"] for delta, r in zip(gains, measured))
    p90 = [quantiles([r[k] for r in measured], n=10, method="inclusive")[8] for k in ("old", "new")]
    wins = sum(x > 0 for x in gains)
    print(f"{name:5}  faster {wins:3}/{len(gains)}  median saving {median(gains):5.2f} ms ({pct:5.2f}%)"
          f"  p90 {p90[0]:6.2f} -> {p90[1]:6.2f} ms")
