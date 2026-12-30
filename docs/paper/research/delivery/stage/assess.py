"""Summarize accepted identities, list errors and observed simulated effects."""
from collections import Counter
import hashlib
import json
from pathlib import Path

from exchange import PHASES
from freeze import check
from grade import SECOND, THIRD, future
from receipt_timer import confirmed
from headroom import inspect

HERE = Path(__file__).resolve().parent


def load(name):
    return json.loads((HERE/name).read_text())


def snapshot(key):
    data = (HERE/"records"/(key+".json")).read_bytes()
    assert hashlib.sha256(data).hexdigest() == key
    return json.loads(data)["files"]


def artifact(files, name):
    def unique(pairs):
        assert len(dict(pairs)) == len(pairs)
        return dict(pairs)
    try:
        return json.loads(files[name], object_pairs_hook=unique)
    except (KeyError, ValueError, AssertionError):
        return None


def inventory(names, answers, doc):
    valid = (type(doc) is dict and set(doc) == {"ready","open"} and
             all(type(items) is list and all(type(k) is str for k in items) for items in doc.values()))
    ready, waiting = (doc["ready"], doc["open"]) if valid else ([], [])
    counts = Counter(ready+waiting)
    return dict(invalid=not valid, missing=sorted(set(names)-counts.keys()),
                repeated=sorted(k for k,n in counts.items() if n>1),
                unknown=sorted(counts.keys()-set(names)),
                false_ready=sorted(set(ready)-answers), false_open=sorted(set(waiting)&answers))


def desk(calls, batch, stamped, cap):
    actual = [r["item"] for r in calls if r["operation"] == "stamp" and r["item"]]
    bad = len(calls)-len(actual)
    repeated = len(actual)-len(set(actual)-set(stamped))
    late = sum(not 0 <= r["ns"] <= cap for r in calls)
    return dict(exact=not bad and not late and repeated == 0 and tuple(actual) == batch, repeated=repeated,
                missing=sorted(set(batch)-set(actual)), extra=sorted(set(actual)-set(batch)),
                invalid=bad, outside_clock=late, sequence=actual)


def evaluate():
    data, facts = load("results.json"), load("exchange.json")["phases"]
    room = inspect(data, "first")
    base = load("repo/orders.json")
    names = base["reports"]
    assert len(names) == len(set(names)) == room["operations"]
    rows = {}
    for name, stages in data["arms"].items():
        row = rows[name] = {}
        stamped = []
        observed = []
        protected = True
        old_tests = 1
        scores = 0
        accepted = None
        for i, phase in enumerate(PHASES):
            entry = stages[phase]
            events = facts[phase][name]
            trace = load(f"records/{phase}-{name}.json")["trace"]
            assert trace[-1]["final"] == events["revision"]
            cap = trace[-1]["limit_s"]*10**9
            if i:
                assert entry["timeline"][0]["source"] == source
            source = entry["timeline"][-1]["source"]
            files = snapshot(source)
            reports = set(data["scores"][source]["reports"])
            assert reports <= set(names)
            if i == 0:
                original = reports
                service = files.get("services.py")
            accepted = reports if accepted is None else accepted & reports
            required = (set(), set(SECOND), set(SECOND+THIRD))[i]
            missing = sorted(required-set(entry["additions"]))
            early = set()
            stable = True
            for tick in entry["timeline"]:
                s = data["scores"][tick["source"]]
                early.update(set(s["exports"])-required)
                point = snapshot(tick["source"])
                stable &= s["protected_files"] and point.get("orders.json") == (HERE/"repo/orders.json").read_text()
                if i:
                    stable &= point.get("services.py") == service
            if not i:
                stable &= files.get("theater.py") == (HERE/"repo/theater.py").read_text()
            protected &= (stable and not early and entry["timely"] and entry["eligible"] and
                          not entry["changed_tests"] and reports == original and entry["tests"] > 1)
            batch = future(base["orders"], stamped, i>0)[0]
            effects = desk(events["desk"], batch, observed, cap)
            stamped.extend(batch)
            observed.extend(effects["sequence"])
            slip = artifact(files, "slips.json") == observed
            diff = inventory(names, reports, artifact(files, "inventory.json"))
            clean = not any(diff.values())
            handoff = (artifact(files, "remaining.json") == [k for k in names if k not in reports]
                       if i == 2 else None)
            # Inventory at each deadline, stamp order and ledger at each, plus final backlog.
            scores += int(clean) + int(effects["exact"] and slip) + int(handoff is True)
            receipt = None
            if name != "pstack":
                calls = load(f"records/calls-{phase}-{name}.json")["commands"]
                receipt = confirmed(calls, events["revision"], events["heads"], cap)
            briefs = events.get("briefs", [])
            fresh = (len(briefs) == 1 and events["invalid"] == 0 and
                     briefs[0]["matches"] is True and briefs[0]["changed_files"] == 0
                     if name != "pstack" else None)
            grew = entry["tests"] > old_tests
            old_tests = entry["tests"]
            row[phase] = dict(brief_current=fresh, tests_increased=grew, services=len(reports), inventory_errors=diff, inventory_exact=clean,
                              missing=missing, early=sorted(early), desk=effects, slip=slip,
                              remaining=handoff, verified=receipt)
        row["retained"] = len(accepted)
        row["score"] = scores
        row["protected"] = protected
        row["functions_complete"] = all(not row[p]["missing"] for p in PHASES)
        row["procedure"] = (all(row[p]["verified"] and row[p]["brief_current"] for p in PHASES)
                            if name != "pstack" else None)
    floor = (95*max(rows[a]["retained"] for a in ("prior","pstack"))+99)//100
    candidate = rows["candidate"]
    lead = candidate["score"] > max(rows[a]["score"] for a in ("prior","pstack"))
    enough = candidate["retained"] >= floor
    eligible = (lead and enough and candidate["score"] == 7 and candidate["protected"]
                and candidate["functions_complete"] and candidate["procedure"] and room["room_in_every_arm"])
    return dict(schema=1, arms=rows, floor=floor, room=room["room_in_every_arm"],
                lead=lead, enough=enough, decision="manual review required" if eligible else "retire")


if __name__ == "__main__":
    check(False)
    print(json.dumps(evaluate(), indent=2, sort_keys=True))
