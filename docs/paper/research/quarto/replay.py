"""Reconstruct the earlier release, both offers and the checks they retained."""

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

SCOPES = {"linen": "both", "cedar": "price"}


def read(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


def rows(path):
    with (ROOT / path).open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def restore(folder, *layers):
    folder.mkdir()
    for layer in layers:
        for source in (ROOT / layer).glob("*.py.src"):
            shutil.copyfile(source, folder / source.stem)
    return folder


def suite(folder, count, pattern="test*.py", error=None):
    proc = subprocess.run(
        [sys.executable, "-IB", "-m", "unittest", "discover", "-s", ".", "-p", pattern, "-q"],
        cwd=folder, capture_output=True, text=True, timeout=20,
    )
    assert f"Ran {count} test" in proc.stderr, proc.stderr
    assert proc.returncode == int(bool(error)), proc.stderr
    if error:
        assert error in proc.stderr, proc.stderr


def example(folder, ticket, error=None):
    name = "test_reserved_" + ticket + ".py"
    shutil.copyfile(ROOT / "examples" / (name + ".src"), folder / name)
    suite(folder, 1, name, error)
    (folder / name).unlink()


def run(script, *args):
    return json.loads(subprocess.check_output([sys.executable, "-IB", ROOT / script, *args],
                                              timeout=45, text=True))


def records():
    graph = {r["id"]: dict(reads=[], writes=[]) | r for r in read("map.json")}
    paths = ["quote.py"]
    chosen = feature_select.select(graph, paths)
    gaps = feature_select.coverage_gaps(graph, chosen["reasons"])
    assert {"changed": paths, **chosen, "coverage_gaps": gaps} == read("preview.json")
    assert chosen["selected"] == ["quotes"]
    events = {r["event"]: int(r["us"]) for r in rows("events.csv")}
    calls = rows("calls.csv")
    assert all(int(r["status"]) == 0 for r in calls)
    notes = read("notes.json")
    assert all(r["mode"] == "observe" and not r["advice"] and not r["signals"] for r in notes)
    offers = rows("offers.csv")
    assert len(offers) == 4 and all(r["verdict"] == "pass" and r["released"] == "1" for r in offers)
    assert len({r["base"] for r in offers if r["project"] == "press"}) == 1
    for name, scope in SCOPES.items():
        start = events[name + " launch"]
        history = [r for r in calls if r["stage"] == name]
        first = next(n["us"] for n in notes if n["worker"] == name)
        revise = next(int(r["end_us"]) for r in history if r["action"] == "assignment summary record revise")
        passes = [int(r["end_us"]) for r in history if r["action"].startswith("verify ")]
        assert events["common join"] < start < first < revise < min(passes) <= max(passes) < events[name + " join"]
        assert any(r["stale"] == "True" and r["execution"] == "owned" for r in history)
        (press,) = [r for r in offers if r["worker"] == name and r["project"] == "press"]
        assert read("updated.json")[name]["revision"] == press["head"] and press["scope"] == scope
        print(name, "first scope note, verification and return in us",
              first - start, *(p - start for p in passes), events[name + " join"] - start)


def mutations(name, press, bind):
    results = run("controls.py", press, bind, SCOPES[name])
    saved = read(name + "-controls.json")
    assert set(results) == set(saved) == {"baseline_bind", "baseline_press", "total", "summary", "stock", "reverse"}
    for key, report in results.items():
        expected = saved[key]
        assert not report["errors"] and report["tests"] == expected["tests"]
        assert report["exit"] == expected["exit"] == int(not key.startswith("baseline"))
        assert report["outputs"] == expected["outputs"]
        assert [f["test"] for f in report["failures"]] == [f["test"] for f in expected["failures"]]
        if report["exit"]:
            assert report["failures"] and all(f["detail"].startswith("AssertionError") for f in report["failures"])
            normal = results["baseline_bind" if key == "reverse" else "baseline_press"]["outputs"]
            assert [k for k, value in report["outputs"].items() if normal[k] != value] == [key]


def products(tmp):
    scores = read("scores.json")
    base = restore(tmp / "initial", "press")
    release = restore(tmp / "release", "press", "release")
    old_bind = restore(tmp / "original", "bind")
    suite(base, 4)
    suite(release, 8)
    suite(old_bind, 4)
    example(base, "stock", "ModuleNotFoundError")
    example(release, "stock")
    example(release, "summary", "AttributeError")
    example(old_bind, "stamp", "TypeError")
    assert run("check.py", "press", release) == scores["stock"]
    assert run("check.py", "bind", old_bind) == scores["bind"]
    assert scores["stock"]["pull"]["old"] == [11, 11]
    for name, scope in SCOPES.items():
        press = restore(tmp / (name + "-press"), "press", "release", name + "-press")
        bind = restore(tmp / (name + "-bind"), "bind", name + "-bind")
        example(press, "stock")
        example(press, "summary")
        example(bind, "stamp")
        assert run("check.py", "press", press) == scores[name]["press"]
        assert run("check.py", "bind", bind) == scores[name]["bind"]
        for key in ("total", "summary", "pull"):
            metric = scores[name]["press"][key]
            assert metric["present"] and metric["validation"] == [18, 18]
            assert metric["unchanged"][0] == metric["unchanged"][1]
            if key == "pull":
                assert metric["old" if scope == "price" else "new"] == [11, 11]
            else:
                assert metric["new"] == [7, 7]
        assert all(v[0] == v[1] for k, v in scores[name]["bind"]["mark"].items() if k != "present")
        mutations(name, press, bind)

    for name, other in (("linen", "cedar"), ("cedar", "linen")):
        probe = tmp / (name + "-swap")
        shutil.copytree(tmp / (name + "-press"), probe)
        source = tmp / (other + "-press")
        shutil.copyfile(source / "stock.py", probe / "stock.py")
        if (source / "booklet.py").exists():
            shutil.copyfile(source / "booklet.py", probe / "booklet.py")
        example(probe, "stock")
        example(probe, "summary")
        suite(probe, 5, "test_stock.py", "FAILED (failures=1)")
        result = run("check.py", "press", probe)
        assert result["pull"] == scores[other]["press"]["pull"]
        assert result["total"] == scores[name]["press"]["total"]


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without optimization to check assertions.")
    records()
    with TemporaryDirectory() as tmp:
        products(Path(tmp))
    print("Quarto checked the earlier release, four offers, eight faults and both policy swaps.")
