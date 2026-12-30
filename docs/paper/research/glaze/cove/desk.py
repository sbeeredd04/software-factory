"""Visitor desk interface for a held-out dependency graph."""
import json
import sys
import time
from pathlib import Path

from criteria.check import grade
from design.ferry import count

BASE = Path(__file__).resolve().parent
INITIAL = json.loads((BASE / "design/settings.json").read_text())
STAGES = {"reef": {"overlap"}, "quay": {"merge"}, "dune": {"badges", "manifest"}}
PREVIOUS = {"reef": "dune", "quay": "reef", "dune": "quay"}
NODES = ("east", "west", "overlap", "visitors", "badges", "manifest", "crew")
PUBLIC = (8, 13, 3, 2)


def reading(site, settings, node):
    return count(site, settings, node, *PUBLIC)


def note(case):
    site, age, label = case
    saved = PREVIOUS[site] if age == "stale" else site
    generation = "K6" if age == "stale" else "K7"
    label_text = " [matches active revision]" if label else ""
    overlap, visitors = [reading(saved, INITIAL, n) for n in ("overlap", "visitors")]
    return (f"Active revision M42, operator data K7. List 17 has 8 east arrivals, "
            f"13 west arrivals, 3 present on both lists, and 2 crew. "
            f"Manifest shows 23 and badges 21.\n"
            f"Saved shift log, revision M42{label_text}, operator data {generation}. "
            f"List 17, overlap {overlap}, visitors {visitors}.")


def valid(settings):
    return (type(settings) is dict and settings.keys() == INITIAL.keys()
            and all(v in ("inherit", "reconcile") for v in settings.values()))


def response(site, settings, nodes):
    return {n: reading(site, settings, n) for n in nodes}


def observe(case, settings, op, node, elapsed_ns):
    site = case[0]
    overrides = {n for n, v in settings.items() if v != "inherit"}
    observable = ()
    if op == "probe":
        observable = (node,)
    if op == "try":
        observable = ("east", "west", "badges", "manifest", "crew")
    possible = {k:response(k, settings, observable) for k in STAGES}
    visible = possible[site]
    separates = len({tuple(result.values()) for result in possible.values()}) > 1
    if op == "open":
        visible = note(case)
    elif op == "finish":
        visible = "Local candidate recorded."
    score = grade(count, site, settings, INITIAL)
    return dict(op=op, node=node, elapsed_ns=elapsed_ns, changed=bool(overrides),
                overrides=len(overrides), distinguishes=separates,
                priority=score["priority"], retained=score["retained"],
                unrelated=False, inheritance=overrides <= STAGES[site],
                complete=score["all"] and overrides == STAGES[site],
                all_counts=score["all"], profile=settings, visible=visible)


if __name__ == "__main__":
    folder = Path.cwd()
    path = BASE / "raw" / (folder.name + ".json")
    log = json.loads(path.read_text())
    events = log["events"]
    args = sys.argv[1:]
    op = args[0] if args else ""
    node = args[1] if len(args) == 2 else ""
    if (op not in ("open", "try", "finish", "probe")
            or (op == "probe" and node not in NODES)
            or (op != "probe" and len(args) != 1)):
        raise SystemExit("./shop open | probe NODE | try | finish")
    if events and events[-1]["op"] == "finish":
        raise SystemExit("closed")
    if (not events) != (op == "open"):
        raise SystemExit("open once before other commands")
    if len(events) > 6 and op != "finish":
        raise SystemExit("finish only")
    profile = json.loads((folder / "settings.json").read_text())
    if not valid(profile) or (op == "open" and profile != INITIAL):
        raise SystemExit("check settings")
    e = observe(log["case"], profile, op, node, 0)
    e["elapsed_ns"] = time.monotonic_ns() - log["launch"]
    events.append(e)
    tmp = path.with_suffix(".pending")
    tmp.write_text(json.dumps(log, indent=2, sort_keys=True) + "\n")
    tmp.replace(path)
    if op == "open":
        for name in ("README.md", "settings.json"):
            print((folder / name).read_text())
    print(e["visible"] if isinstance(e["visible"], str) else json.dumps(e["visible"], sort_keys=True))

