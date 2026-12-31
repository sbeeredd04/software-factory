"""Recount the adjacent records.csv. Only recorded counts and timings are checked here."""
import csv
import math
from pathlib import Path
from statistics import median

STAGES = "cut prep edit first repair second land".split()
GRADES = "baseline inherited later defect fixed delivered after-refusal".split()
ROUTES = ("normal", "direct")
PAIRS = {"ferry": (4, 16), "rail": (12,)}


def require(ok, message):
    if not ok:
        raise SystemExit(f"Invalid records.csv — {message}")


def threshold(seconds, fraction):
    return seconds >= 0.250 and fraction >= 0.10


with Path(__file__).with_name("records.csv").open(newline="", encoding="utf-8") as stream:
    data = list(csv.DictReader(stream))
rows = {r["name"]: r for r in data}
require(len(rows) == len(data), "duplicate run")
expected = {"small": ("ferry", 4), "large": ("ferry", 16), "reference": ("ferry", 16)}
rail = any(name.startswith("rail-") for name in rows)
for app, sizes in PAIRS.items():
    if app == "ferry" or rail:
        for n in sizes:
            for i in (1, 2):
                for route in ROUTES:
                    expected[f"{app}-{n}-{i}-{route}"] = app, n
require(rows.keys() == expected.keys(), f"missing or unexpected runs {sorted(rows.keys() ^ expected.keys())}")

delivery = {}
for name, (app, n) in expected.items():
    r = rows[name]
    traced = name in ("small", "large")
    require((r["app"], int(r["inherited"]), r["mode"]) == (app, n, "traced" if traced else "clean"), name)
    for grade in GRADES:
        require(int(r[grade+"_ok"]) == (184 if grade == "defect" else 192), f"{name} {grade}")
    require((r["first_verdict"], r["second_verdict"], r["retry"]) == ("fail", "pass", "not_claimed")
            and int(r["merge_checks"]) == n + 3, f"{name} verdicts, retry or merge checks")
    times = [float(r[s+"_s"]) for s in STAGES]
    delivery[name] = float(r["delivery_s"])
    # Seven stages and their sum were independently rounded to seven decimal places.
    require(all(t > 0 and math.isfinite(t) for t in times)
            and abs(sum(times) - delivery[name]) <= 4.01e-7, f"{name} delivery")
    if traced:
        cost = 0.0
        for phase in ("first", "second"):
            elapsed = float(r[phase+"_ancestry"])
            require(int(r[phase+"_queries"]) == n + 2 and
                    0 < elapsed <= float(r[phase+"_selector"]) <= float(r[phase+"_s"]), f"{name} {phase}")
            cost += elapsed
        share = cost / delivery[name]
        print(f"{name}  {delivery[name]:.4f} s  ancestry {cost:.4f} s ({share:.2%})")
        if name == "large":
            print(f"Ancestry meets both thresholds = {threshold(cost, share)}")
print(f"Clean reference  {delivery['reference']:.4f} s")


def recount(app):
    differences, shares = [], []
    for n in PAIRS[app]:
        orders = set()
        for i in (1, 2):
            pair = f"{app}-{n}-{i}"
            normal, direct = (delivery[f"{pair}-{route}"] for route in ROUTES)
            first = min(ROUTES, key=lambda route: list(rows).index(f"{pair}-{route}"))
            orders.add(first)
            delta = normal - direct
            differences.append(delta)
            shares.append(delta / normal)
            print(f"{pair}  {first} first  normal {normal:.4f} s  direct {direct:.4f} s"
                  f"  saved {delta:+.4f} s ({delta/normal:+.2%})")
        require(orders == set(ROUTES), f"{app}-{n} lacks both orders")
    seconds, fraction = median(differences), median(shares)
    faster = min(differences) > 0
    passed = faster and threshold(seconds, fraction)
    print(f"{app}  paired medians {seconds:+.4f} s and {fraction:+.2%}"
          f"  faster in every pair = {faster}  timing screen passed = {passed}")
    return passed


ferry_passed = recount("ferry")
if rail:
    require(ferry_passed, "rail included before ferry qualified")
    recount("rail")
else:
    print("No rail records supplied.")
