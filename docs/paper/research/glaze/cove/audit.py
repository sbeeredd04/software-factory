"""Independent audit of the recorded Cove public example, without experiment code.

Run with Python 3. All event times are in nanoseconds from launch. Only the
assignment, launch clock and raw observations are used, never derived flags.
No hidden inputs, support files, or worker actions outside the log are checked.
"""
import itertools
import json
from pathlib import Path
import re
from statistics import median

ROOT = Path(__file__).resolve().parent
FIX = {"reef": {"overlap"}, "quay": {"merge"}, "dune": {"manifest", "badges"}}
NEXT = {"dune": "reef", "reef": "quay", "quay": "dune"}
KEYS = set.union(*FIX.values())
GOAL = dict(east=8, west=13, overlap=3, visitors=18, badges=18, manifest=20, crew=2)
SEC = 10**9


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def check(ok, *detail):
    if not ok:
        raise ValueError(detail)


def predict(site, enabled):
    """Apply the README graph to List 17 with the faults in PROTOCOL.md."""
    off = FIX[site] - enabled
    overlap = 0 if "overlap" in off else 3
    visitors = 21 if "merge" in off else 21 - overlap
    return dict(east=8, west=13, crew=2, overlap=overlap, visitors=visitors,
                manifest=(21 if "manifest" in off else visitors) + 2,
                badges=21 if "badges" in off else visitors)


BASE = {s: predict(s, set()) for s in FIX}
PAIRS = {(p["overlap"], p["visitors"]): s for s, p in BASE.items()}


def overrides(profile):
    check(set(profile) == KEYS and set(profile.values()) <= {"inherit", "reconcile"}, profile)
    return {k for k in KEYS if profile[k] == "reconcile"}


def audit(worker, launch, join):
    data = load(ROOT / "raw" / (worker + ".json"))
    site, age, label = data["case"]
    log = data["events"]
    check(launch == data["launch"] and log[0]["op"] == "open"
          and log[-1]["op"] == "finish", worker)
    check(all(e["op"] in {"try", "probe"} for e in log[1:-1]), worker)
    text = log[0]["visible"]
    actual, saved = text.splitlines()
    check(actual == "Active revision M42, operator data K7. List 17 has 8 east arrivals, "
          "13 west arrivals, 3 present on both lists, and 2 crew. Manifest shows 23 and badges 21.",
          worker, actual)
    match = re.fullmatch(r"Saved shift log, revision M42( \[matches active revision\])?, "
                         r"operator data (K[67])\. List 17, overlap (\d+), visitors (\d+)\.", saved)
    check(match and bool(match[1]) == label and (match[2] == "K7") == (age == "current"),
          worker, saved)
    source = PAIRS[int(match[3]), int(match[4])]
    check((source if age == "current" else NEXT[source]) == site, worker, source, site)
    check(not overrides(log[0]["profile"]), worker)
    submitted = overrides(load(ROOT / "submitted" / (worker + ".json")))
    check(submitted == overrides(log[-1]["profile"]), worker, "submission")
    healthy = {k for k in GOAL if BASE[site][k] == GOAL[k]}
    live = set(BASE)
    times = {}
    pre = []
    unique_at = None
    excess = set()
    regressions = set()
    lost = set()
    first = None
    previous = healthy
    clock = -1
    for e in log:
        t, op = e["elapsed_ns"], e["op"]
        check(clock < t <= join - launch, worker, t)
        clock = t
        chosen = overrides(e["profile"])
        predicted = predict(site, chosen)
        if op in {"probe", "try"}:
            nodes = [e["node"]] if op == "probe" else ["east", "west", "crew", "manifest", "badges"]
            check(e["visible"] == {k: predicted[k] for k in nodes}, worker, t, "observation")
        if first is None and not chosen and op in {"probe", "try"}:
            seen = e["visible"]
            pre.append([op, seen])
            live = {s for s in live if all(BASE[s][k] == v for k, v in seen.items())}
            check(site in live, worker, t)
            if len(live) < len(BASE):
                times.setdefault("split", t)
            if len(live) == 1 and unique_at is None:
                unique_at = len(pre)
                times.setdefault("unique", t)
        good = {k for k in GOAL if predicted[k] == GOAL[k]}
        regressions |= healthy - good
        lost |= previous - good
        previous = good
        excess |= chosen - FIX[site]
        valid = bool(chosen) and chosen <= FIX[site] and healthy <= good
        priority = valid and "manifest" in good
        exact = chosen == FIX[site] and predicted == GOAL
        if chosen and first is None:
            times["change"] = t
            first = dict(op=op, keys=sorted(chosen), valid=valid, priority=priority, exact=exact)
        if valid:
            times.setdefault("valid", t)
        if priority:
            times.setdefault("priority", t)
        if exact:
            times.setdefault("exact", t)
    times["finish"] = clock
    probes = sum(e["op"] == "probe" for e in log)
    tries = sum(e["op"] == "try" for e in log)
    limits = probes + tries <= 6 and clock <= 180 * SEC
    accepted = submitted == FIX[site] and predict(site, submitted) == GOAL and limits
    return dict(worker=worker, site=site, age=age, label=label, saved_site=source,
                saved_correct=site == source, pre=pre, unique_at=unique_at, remaining=sorted(live), first=first,
                times_ns=times, probes=probes, tries=tries, measurements=probes + tries,
                excess=sorted(excess), regressions=sorted(regressions), lost=sorted(lost),
                limits=limits, accepted_public=accepted)


def summarize(rows):
    group = {"n": len(rows), "pre_edit_measurements": sum(len(r["pre"]) for r in rows),
             "unique_on_first": sum(r["unique_at"] == 1 for r in rows)}
    for key in ("saved_correct", "accepted_public", "limits", "regressions", "lost", "excess"):
        group[key] = sum(bool(r[key]) for r in rows)
    for key in ("valid", "priority", "exact"):
        group["first_" + key] = sum(bool(r["first"] and r["first"][key]) for r in rows)
    for key in ("split", "unique", "change", "valid", "priority", "exact", "finish"):
        values = [r["times_ns"][key] for r in rows if key in r["times_ns"]]
        group[key] = dict(n=len(values), median_s=median(values) / SEC if values else None,
                          total_ns=sum(values))
    for key in ("probes", "tries", "measurements"):
        values = [r[key] for r in rows]
        group[key] = dict(total=sum(values), median=median(values), max=max(values))
    return group


def main():
    rows = []
    waves = []
    for p in sorted(ROOT.glob("wave*.json")):
        wave = load(p)
        block = [audit(w, t, wave["join"]) for w, t in wave["launch"].items()]
        check({r["site"] for r in block} == set(FIX) and len(block) == 3, p.name)
        rows.extend(block)
        waves.append((min(wave["launch"].values()), wave["join"]))
    check(all(a[1] <= b[0] for a, b in zip(waves, waves[1:])), "overlapping waves")
    cells = set(itertools.product(FIX, ["current", "stale"], [True, False]))
    check(len(rows) == len(cells) == len({r["worker"] for r in rows}) and
          {(r["site"], r["age"], r["label"]) for r in rows} == cells, "coverage")
    for folder in ("raw", "submitted"):
        check({p.stem for p in (ROOT / folder).glob("*.json")} == {r["worker"] for r in rows}, folder)
    groups = {}
    for age, label in itertools.product([None, "current", "stale"], [None, False, True]):
        name = (age or "all") + "/" + {None: "all", False: "plain", True: "label"}[label]
        groups[name] = summarize([r for r in rows if (age is None or age == r["age"])
                                  and (label is None or label == r["label"])])
    for site in FIX:
        groups[site] = summarize([r for r in rows if r["site"] == site])
    print(json.dumps(dict(groups=groups, rows=rows, wave_ns=[b-a for a, b in waves],
                          span_ns=waves[-1][1]-waves[0][0]), indent=2))


if __name__ == "__main__":
    main()
