"""Independent Glaze check of saved trials using the protocol's two worlds.

Checks observed profile shapes and slip 17. Other batches, unseen changes
between commands, and individual reply times are outside these records.
Run with python3 review.py. The only inputs are raw, submitted and wave JSON.
"""

import json
import re
from itertools import product
from pathlib import Path
from statistics import median

ROOT = Path(__file__).resolve().parent
ORDER = [["w38", "w26", "w90"], ["w53", "w74", "w62"], ["w47", "w15"]]
STATIONS = {"shelf", "glaze", "dispatch"}
REPAIR = {"north": {"inbound"}, "south": STATIONS}
SECOND = 10**9


def check(ok, where):
    if not ok:
        raise ValueError(f"Discrepancy at {where}")


def load(name):
    return json.loads((ROOT / name).read_text(encoding="utf-8"))


def edits(profile, where):
    check(set(profile) == STATIONS | {"inbound"}, where)
    for leaves in profile.values():
        check(set(leaves) == {"porcelain", "stone"}, where)
        check(leaves["porcelain"] == "inherit", where)
        check(leaves["stone"] in {"inherit", "cartons"}, where)
    return {stage for stage, leaves in profile.items() if leaves["stone"] == "cartons"}


def slip(world, fixed, node):
    # Receiving can lose the carton size before any station sees the slip.
    inbound = 26 if world == "south" or "inbound" in fixed else 5
    if node == "inbound":
        return {"inbound": inbound}
    check(not node, "unknown report")
    return {
        "counter": 26,
        "cartons": 3,
        **{s: inbound if world == "north" or s in fixed else 5 for s in STATIONS},
    }


def read_assignment(opening, world):
    rev, saved, tag, count = re.search(
        r"Active revision (\w+)\..*Saved shift log, revision (\w+)(.*?)\."
        r" Inbound desk, slip 17, reading (\d+)\.$", opening, re.S
    ).groups()
    current = rev == saved
    correct_tag = " [matches active revision]" if current else " [different revision]"
    check(tag in ("", correct_tag), "revision label")
    check(int(count) == (5 if current == (world == "north") else 26), "saved count")
    return "current" if current else "stale", bool(tag)


def review(worker, launch, join):
    raw = load(f"raw/{worker}.json")
    events = raw["events"]
    check(launch == raw["launch"], worker)
    world = raw["case"][0]
    age, label = read_assignment(events[0]["visible"], world)
    check(raw["case"] == [world, age, label], worker)
    ops = [event["op"] for event in events]
    check(ops[0] == "open" and ops[-1] == "finish", worker)
    check(len(events) <= 8 and set(ops[1:-1]) <= {"try", "probe"}, worker)
    first = strict = complete = probe = None
    last = 0
    for i, event in enumerate(events):
        where = f"{worker} event {i+1}"
        now = event["elapsed_ns"]
        check(last < now <= join - launch, where)
        last = now
        fixed = edits(event["profile"], where)
        check(i > 0 or not fixed, where)
        if first is None and fixed:
            first = (i, sorted(fixed), now)
        op, node = event["op"], event["node"]
        check(node == ("inbound" if op == "probe" else ""), where)
        observed = op in {"probe", "try"}
        if observed:
            check(event["visible"] == slip(world, fixed, node), where)
        separates = observed and slip("north", fixed, node) != slip("south", fixed, node)
        if first is None and op == "probe" and separates and probe is None:
            probe = now
        trial = slip(world, fixed, "")
        priority = trial["dispatch"] == 26
        inherited = fixed <= REPAIR[world]
        counts = all(trial[s] == 26 for s in STATIONS)
        if strict is None and priority and inherited:
            strict = (i, now)
        if complete is None and counts and inherited:
            complete = now
        expected = dict(changed=bool(fixed), overrides=len(fixed), distinguishes=separates,
                        inheritance=inherited, priority=priority, all_counts=counts,
                        complete=counts and inherited, retained=True, unrelated=False)
        for key, value in expected.items():
            check(event[key] == value, f"{where} {key}")
    final = load(f"submitted/{worker}.json")
    check(final == events[-1]["profile"], f"{worker} submitted profile")
    return dict(worker=worker, world=world, age=age, label=label, pre=probe is not None,
                edit=first[1], first_strict=first[0] == strict[0], strict_index=strict[0],
                strict_s=strict[1]/SECOND, complete_s=complete/SECOND,
                exact=edits(final, worker) == REPAIR[world], timely=last <= 180*SECOND,
                finish_s=last/SECOND, measures=len(events)-2, tries=ops.count("try"))


def summarize(rows):
    report = {"n": len(rows)}
    for key in ("pre", "first_strict", "exact", "timely", "measures", "tries"):
        report[key] = sum(row[key] for row in rows)
    for key in ("strict_index", "strict_s", "complete_s", "finish_s", "measures"):
        report[f"median_{key}"] = round(median(row[key] for row in rows), 6)
    return report


def main():
    workers = {worker for wave in ORDER for worker in wave}
    for folder in ("raw", "submitted"):
        check({p.stem for p in (ROOT / folder).glob("*.json")} == workers, folder)
    waves = [load(p) for p in sorted(ROOT.glob("wave*.json"))]
    rows, spans = [], []
    prior = 0
    check(len(waves) == len(ORDER), "wave count")
    for index, names in enumerate(ORDER):
        wave = waves[index]
        starts, join = wave["launch"], wave["join"]
        check(sorted(starts, key=starts.get) == names, names)
        spans.append((join - min(starts.values())) / SECOND)
        for worker in names:
            check(starts[worker] > prior, "launch order")
            prior = starts[worker]
            rows.append(review(worker, prior, join))
        prior = join
    cells = set(product(REPAIR, ("current", "stale"), (True, False)))
    check({(r["world"], r["age"], r["label"]) for r in rows} == cells, "cells")
    groups = {"all": summarize(rows)}
    for age, label in product((None, "current", "stale"), (None, True, False)):
        if age is None and label is None:
            continue
        name = " ".join(filter(None, (age, {None: "", True: "label", False: "plain"}[label])))
        groups[name] = summarize([r for r in rows if age in (None, r["age"])
                                  and label in (None, r["label"])])
    print(json.dumps(dict(trials=rows, groups=groups, wave_seconds=spans,
                          elapsed_s=(prior-min(waves[0]["launch"].values()))/SECOND,
                          sum_finish_s=round(sum(r["finish_s"] for r in rows), 9)), indent=2))


if __name__ == "__main__":
    main()
