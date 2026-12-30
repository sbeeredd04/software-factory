"""Check saved observations without opening a worker session or repeating a trial."""

import hashlib
import json
import statistics
from pathlib import Path

from criteria.accept import grade, grade_next
from design.studio import stock
from lab import BASE, INITIAL, LIMIT, observe, target
from meter.score import summarize

FIELDS = ("op", "node", "elapsed_ns", "changed", "overrides", "distinguishes",
          "priority", "retained", "complete", "unrelated")
WAVES = (("w38", "w26", "w90"), ("w53", "w74", "w62"), ("w47", "w15"))


def read(path):
    return json.loads((BASE / path).read_text())


def check(condition, item):
    if not condition:
        raise ValueError(item)


def manifest(name):
    count = 0
    for line in (BASE / name).read_text().splitlines():
        digest, file = line.split("  ", 1)
        path = BASE / file
        check(path.resolve().is_relative_to(BASE), file)
        check(hashlib.sha256(path.read_bytes()).hexdigest() == digest, file)
        count += 1
    return count


def scores():
    rows = {}
    for wave in WAVES:
        for uid in wave:
            records = read(f"raw/{uid}.json")["events"]
            # Only these ten fields reach the independently prepared summary.
            rows[uid] = summarize([{k: e[k] for k in FIELDS} for e in records])
    return rows


def detailed(blind):
    key = read("key.json")
    check(set(key) == set(blind) and len(set(map(tuple, key.values()))) == 8, "key")
    out = {}
    joined = read("locked")
    for i, members in enumerate(WAVES, 1):
        wave = read(f"wave{i}.json")
        starts = [wave["launch"][uid] for uid in members]
        check(joined <= min(starts) and starts == sorted(starts), "clock order")
        joined = wave["join"]
        for uid in members:
            case = key[uid]
            site, age, label = case
            record = read(f"raw/{uid}.json")
            check(record["case"] == case and record["launch"] == wave["launch"][uid], uid)
            events = record["events"]
            check(events[0]["op"] == "open" and events[0]["profile"] == INITIAL, uid)
            check(events[-1]["op"] == "finish" and len(events) <= LIMIT + 2, uid)
            check(all(e["op"] in ("try", "probe") for e in events[1:-1]), uid)
            check(record["launch"] + events[-1]["elapsed_ns"] <= joined, uid)
            for e in events:
                args = (e["profile"], e["op"], e["node"], e["elapsed_ns"])
                check(observe(case, *args) == e, (uid, e["op"]))
            first_strict = next((e["elapsed_ns"] for e in events if
                                 e["priority"] and e["retained"] and e["inheritance"]
                                 and not e["unrelated"]), None)
            violation = any(not e["inheritance"] for e in events)
            redundant_stone = any(
                e["profile"][stage]["stone"] != "inherit"
                and target(site)[stage]["stone"] == "inherit"
                for e in events for stage in INITIAL
            )
            first = blind[uid]["first_discriminating"]
            changed = blind[uid]["first_change"]
            profile = read(f"submitted/{uid}.json")
            check(events[-1]["profile"] == profile, uid)
            first_batch = grade(stock, site, profile, INITIAL)
            following = grade_next(stock, site, profile, INITIAL)
            on_time = events[-1]["elapsed_ns"] <= 180_000_000_000
            delivered = blind[uid]["final_ok"] and on_time
            out[uid] = dict(case=case, original=first_batch, following=following,
                            before=bool(first and first["before_any_change"]),
                            first_restored=bool(changed and changed["priority"]
                                                and changed["retained"]
                                                and events[changed["observation"]-1]["inheritance"]),
                            strict_ns=first_strict, finish_ns=events[-1]["elapsed_ns"],
                            probes=len(events)-2, inheritance_violation=violation,
                            redundant_stone=redundant_stone, delivered=delivered,
                            sustained=delivered and following["all"] and following["retained"])
    return out


def show(blind, results):
    for uid, row in results.items():
        timing = lambda x: "unknown" if x is None else round(x / 1e9, 3)
        print(uid, *row["case"], "early probe", row["before"], "queries", row["probes"],
              "strict s", timing(row["strict_ns"]), "finish s", timing(row["finish_ns"]),
              "retained next", row["sustained"])
    for column, value in ((1,"current"), (1,"stale"), (2,False), (2,True), (0,"north"), (0,"south")):
        rows = [r for r in results.values() if r["case"][column] == value]
        print(value, len(rows), {field: sum(r[field] for r in rows) for field in
              ("before","first_restored","delivered","sustained","probes","inheritance_violation")},
              "median strict and finish s", *(round(statistics.median(r[f] for r in rows
              if r[f] is not None) / 1e9, 3) for f in ("strict_ns","finish_ns")))
    for idx in range(1, 4):
        wave = read(f"wave{idx}.json")
        a, b = min(wave["launch"].values()), max(wave["launch"].values())
        print("wave", idx, "stagger and elapsed s", (b - a) / 1e9, (wave["join"] - a) / 1e9)
    print("regression observations",sum(v["regression_observations"] for v in blind.values()),
          "unrelated observations",sum(v["unrelated_observations"] for v in blind.values()))


if __name__ == "__main__":
    for name in ("FROZEN", "COLLECTED", "RESULTS"):
        print(name, manifest(name), "hashes matched")
    summaries = scores()
    check(summaries == read("scores.json"), "blind summary drift")
    details = detailed(summaries)
    check(details == read("results.json"), "outcome drift")
    show(summaries, details)
