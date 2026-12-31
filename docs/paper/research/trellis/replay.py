"""Replay the Trellis offers on temporary copies with Python 3.11 or later."""

import csv
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parents[3] / "plugins/factory"))
from factory_cli import feature_select

SITES = {"pine": "cart", "oak": "inbox"}


def load(file):
    return json.loads((ROOT / file).read_text(encoding="utf-8"))


def rows(file):
    with (ROOT / file).open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def selection():
    graph = {item["id"]: dict(reads=[], writes=[]) | item for item in load("map.json")}
    paths = ["racks.py"]
    chosen = feature_select.select(graph, paths)
    assert chosen["selected"] == ["picking"]
    gaps = feature_select.coverage_gaps(graph, chosen["reasons"])
    assert {"changed": paths, **chosen, "coverage_gaps": gaps} == load("preview.json")
    for worker in SITES:
        files = paths + [p.stem for p in (ROOT / (worker + "-orders")).glob("*.py.src")]
        features = feature_select.select(graph, files)["selected"]
        recorded = [r["check"].split()[1] for r in rows("checks.csv")
                    if r["worker"] == worker and r["project"] == "orders"
                    and r["check"].startswith("feature ") and r["result"] == "pass"]
        assert sorted(features) == sorted(recorded)


def materialize(folder, *layers):
    folder.mkdir()
    for layer in layers:
        for src in (ROOT / layer).glob("*.py.src"):
            shutil.copyfile(src, folder / src.stem)


def suite(folder, count, pattern="test*.py", failure=None):
    result = subprocess.run(
        [sys.executable, "-IB", "-m", "unittest", "discover", "-s", ".", "-p", pattern, "-q"],
        cwd=folder, capture_output=True, text=True, timeout=20,
    )
    assert f"Ran {count} test" in result.stderr, result.stderr
    assert result.returncode == int(bool(failure)), result.stderr
    if failure:
        assert failure in result.stderr, result.stderr


def example(folder, name, error=None):
    test = "test_reserved_" + name + ".py"
    shutil.copyfile(ROOT / "examples" / (test + ".src"), folder / test)
    suite(folder, 1, test, error)
    (folder / test).unlink()


def grade(folder, job):
    return json.loads(subprocess.check_output(
        [sys.executable, "-IB", ROOT / "check.py", job, folder], timeout=20, text=True,
    ))


def evaluate(worker, source, tmp):
    counts = []
    layers = {"fork": [], "proposal": ["proposal"], "tip": ["main"],
              "combined": ["main", "proposal"], "offer": ["main", "proposal", worker + "-orders"]}
    for version, extras in layers.items():
        folder = tmp / version
        materialize(folder, "orders", *extras)
        if "main" in extras:
            feed = folder / "feed.py"
            original = feed.read_text(encoding="utf-8")
            assert original.count('SOURCE = "cart"') == 1
            feed.write_text(original.replace('SOURCE = "cart"', f'SOURCE = "{source}"'), encoding="utf-8")
        suite(folder, 7 if version == "offer" else 6)
        if version == "tip":
            example(folder, "cart", "AssertionError")
        if version in ("combined", "offer"):
            example(folder, "cart")
        if version == "combined":
            suite(folder, 3, "test_racks.py")
        scores = grade(folder, "orders")
        counts.append([worker, source, version] + [str(scores[k]) for k in ("cases", "rack", "desk", "unchanged")])
        expected = scores["cases"]
        assert scores["unchanged"] == expected == 154
        assert scores["rack" if "proposal" in extras else "arrival"] == expected
        fault = source == "cart" and version == "combined"
        assert scores["desk"] == (28 if fault else expected)
        assert scores["example_desk"] == (["P7", "Z4", "B2"] if fault else ["B2", "Z4", "P7"])
    for author, test in (("pine", "test_desk.py"), ("oak", "test_racks.py")):
        probe = tmp / ("probe-" + author)
        shutil.copytree(tmp / "combined", probe)
        shutil.copyfile(ROOT / (author + "-orders") / (test + ".src"), probe / test)
        witness = ("test_counter_keeps_arrival_order_when_cart_visits_lower_racks_first"
                   if author == "pine" else "test_route_differs_from_counter_service_order")
        suite(probe, 7, failure="FAIL: " + witness if source == "cart" else None)
    for changed in (False, True):
        folder = tmp / ("new" if changed else "old")
        materialize(folder, "pots", *([worker + "-pots"] if changed else []))
        suite(folder, 7 if changed else 4)
        example(folder, "sleeve", None if changed else "TypeError")
        assert grade(folder, "pots") == dict(legacy=True, validation=True, short=changed)
    return counts


def clocks():
    markers = {r["event"]: int(r["us"]) for r in rows("events.csv")}
    calls = rows("calls.csv")
    assert all(int(r["status"]) == 0 for r in calls)
    notes = load("notes.json")
    assert all(r["mode"] == "observe" and not r["signals"] and not r["advice"] for r in notes)
    for worker in SITES:
        launch = markers[worker + " launch"]
        join = markers[worker + " join"]
        group = [r for r in calls if r["stage"] == worker]
        passes = [r for r in group if r["action"].startswith("verify ")]
        assert [r["project"] for r in passes] == ["orders", "pots"]
        first = next(r for r in notes if r["worker"] == worker)
        assert first["outcome"] == ("observed" if worker == "pine" else "refuted")
        assert launch < first["us"] < int(passes[0]["start_us"]) < join
        assert not any(r["action"].startswith("feature ") for r in group)
        assert all(launch <= int(r["start_us"]) <= int(r["end_us"]) <= join for r in group)
        print(worker, "us to passes", *(int(r["end_us"]) - launch for r in passes), "join", join - launch)


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without optimization to check assertions.")
    selection()
    clocks()
    observations = []
    for worker, source in SITES.items():
        with TemporaryDirectory() as folder:
            observations.extend(evaluate(worker, source, Path(folder)))
    assert observations == [list(row.values()) for row in rows("scores.csv")]
    print("Trellis checked 10 order states, 4 test transfers, 4 sleeve states and 3 map previews.")
