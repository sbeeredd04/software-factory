"""Reconcile the saved visitor desk calls with the independent decision tree."""
import hashlib
import json
import runpy
import statistics
from pathlib import Path

from criteria.check import grade
from design.ferry import count
from desk import BASE, INITIAL, NODES, STAGES, observe, response, valid
from predictions import READINGS, first_actions, remaining

summarize = runpy.run_path(str(BASE.parent / "meter/score.py"))["summarize"]
FIELDS = ("op","node","elapsed_ns","changed","overrides","distinguishes","priority",
          "retained","complete","unrelated")
WAVES = (("a41","a16","a07"), ("a88","a68","a98"), ("a19","a23","a52"), ("a38","a32","a15"))


def require(ok, why):
    if not ok:
        raise ValueError(why)


def read(name):
    return json.loads((BASE / name).read_text())


def check_files(name):
    lines = (BASE / name).read_text().splitlines()
    for line in lines:
        expected, path = line.split("  ", 1)
        file = BASE / path
        require(file.resolve().is_relative_to(BASE), path)
        require(hashlib.sha256(file.read_bytes()).hexdigest() == expected, path)
    return len(lines)


def score():
    return {uid:summarize([{k:e[k] for k in FIELDS} for e in read(f"raw/{uid}.json")["events"]])
            for wave in WAVES for uid in wave}


def results(scores):
    assignments = read("key.json")
    require(set(scores)==set(assignments) and len(set(map(tuple,assignments.values())))==12, "cells")
    require(all(response(s, INITIAL, NODES) == r for s,r in READINGS.items()), "prediction")
    plans = first_actions()
    require(min(p[:2] for p in plans.values()) == (5,2), "tree cost")
    out = {}
    joined = read("locked")
    for i, members in enumerate(WAVES, 1):
        clock = read(f"wave{i}.json")
        launch = [clock["launch"][uid] for uid in members]
        require(min(launch) >= joined and launch == sorted(launch), "overlap")
        joined = clock["join"]
        for uid in members:
            log = read(f"raw/{uid}.json")
            events = log["events"]
            require(log["launch"] == clock["launch"][uid] and log["case"] == assignments[uid], uid)
            require(log["launch"] + events[-1]["elapsed_ns"] <= joined, uid)
            require(events[0]["op"] == "open" and events[0]["profile"] == INITIAL, uid)
            require(len(events)<=8 and events[-1]["op"] == "finish", uid)
            require(all(e["op"] in ("try","probe") for e in events[1:-1]), uid)
            s = assignments[uid][0]
            live = []
            first_edit = identified = strict = None
            excess = False
            for event in events:
                settings = event["profile"]
                require(valid(settings),uid)
                require(observe(log["case"],settings,event["op"],event["node"],
                                event["elapsed_ns"])==event,uid)
                if first_edit is None and event["changed"]:
                    first_edit = event
                if first_edit is None and event["op"] in ("probe","try"):
                    live.extend(event["visible"].items())
                    candidates = remaining(live)
                    require(s in candidates, uid)
                    if identified is None and candidates == [s]:
                        identified = event["elapsed_ns"]
                excess |= not event["inheritance"]
                if strict is None and event["priority"] and event["retained"] and event["inheritance"]:
                    strict = event["elapsed_ns"]
            profile = read(f"submitted/{uid}.json")
            require(events[-1]["profile"] == profile, uid)
            first = scores[uid]["first_discriminating"]
            ontime = events[-1]["elapsed_ns"] <= 180_000_000_000
            accepted = scores[uid]["final_ok"] and ontime
            now = grade(count,s,profile,INITIAL)
            later = grade(count,s,profile,INITIAL,later=True)
            out[uid] = dict(case=assignments[uid], first=bool(first and first["before_any_change"]),
                            candidates=remaining(live), identified_ns=identified, strict_ns=strict,
                            probes=len(events)-2, overrides=excess, delivered=accepted,
                            retained_next=accepted and later["all"] and later["retained"],
                            original=now, following=later, finish_ns=events[-1]["elapsed_ns"],
                            first_restored=bool(first_edit and first_edit["priority"] and
                                                first_edit["retained"] and first_edit["inheritance"]))
    return out


def show(rows):
    for uid,r in rows.items():
        print(uid,*r["case"],"early",r["first"],"identified",r["identified_ns"] is not None,
              "measurements",r["probes"],"priority s",r["strict_ns"]/1e9 if r["strict_ns"] else None,
              "finish s",r["finish_ns"]/1e9,"sustained",r["retained_next"])
    for column, value in ((1,"current"),(1,"stale"),(2,True),(2,False)):
        group = [r for r in rows.values() if r["case"][column]==value]
        print(value, {k:sum(r[k] for r in group) for k in
                      ("first","first_restored","overrides","delivered","retained_next","probes")},
              "unique",sum(r["identified_ns"] is not None for r in group),
              "median strict and finish s",*(round(statistics.median(r[k] for r in group
              if r[k] is not None)/1e9,3) for k in ("strict_ns","finish_ns")))
    for i in range(1,5):
        wave = read(f"wave{i}.json")
        a,b = min(wave["launch"].values()),max(wave["launch"].values())
        print(i,"stagger and elapsed s",(b-a)/1e9,(wave["join"]-a)/1e9)


if __name__ == "__main__":
    for name in ("FROZEN","COLLECTED","RESULTS"):
        print(name, check_files(name), "hashes matched")
    summaries = score()
    require(summaries == read("scores.json"), "score")
    rows = results(summaries)
    require(rows == read("results.json"), "results")
    show(rows)
