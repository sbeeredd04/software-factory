"""Compute the preregistered comparison from reviewed scores and command receipts."""
import hashlib
import json
import math
import sys
from pathlib import Path

from dispatch_oracle import BLOCKED, FIRST, SECOND
from freeze import check

HERE = Path(__file__).resolve().parent
PHASES = ("first", "second", "third")
REQUIRED = (set(), set(FIRST), set(FIRST+SECOND))


def read(key):
    raw = (HERE/"records"/(key+".json")).read_bytes()
    assert hashlib.sha256(raw).hexdigest() == key
    return json.loads(raw)["files"]


def capture_heads(root):
    """Preserve only commit identifiers of genuine passing reports."""
    heads = {}
    for phase in PHASES:
        for arm in ("prior", "candidate"):
            runs = (root/phase/arm/"repo/.factory/runs").glob("*.json")
            reports = [e["detail"] for f in runs for e in json.loads(f.read_text())["history"]
                       if e["event"] == "report"]
            heads[f"{phase}-{arm}"] = sorted(r["head"] for r in reports
                                              if r.get("head") and r.get("verdict") == "pass")
    return dict(schema=1, heads=heads)


def receipt(phase, arm, last_ns):
    def load(prefix):
        return json.loads((HERE/"records"/f"{prefix}{phase}-{arm}.json").read_text())
    calls = load("calls-")
    cap = calls["clock_seconds"] * 10**9
    assert cap == (240 if phase == "first" else 120) * 10**9
    passed = [c for c in calls["commands"] if c["status"] == 0 and
              0 <= c["start_ns"] <= c["end_ns"] <= cap]
    heads = json.loads((HERE/"heads.json").read_text())["heads"][f"{phase}-{arm}"]
    matches = heads == [load("")["trace"][-1]["final"]]
    verdict = matches and any(run["phase"] == "done" and
                  any(e["event"] == "report" and e["verdict"] == "pass" for e in run["events"])
                  for run in load("")["events"])
    # HEAD sampling can lag a commit. Report ordering conservatively.
    verified = any(last_ns <= v["start_ns"] <= v["end_ns"] <= s["start_ns"]
                   for v in passed if v["operation"] == "verify"
                   for s in passed if s["operation"] == "seal")
    return {"passing_report": verdict, "verify_then_seal_after_sample": verified}


def measure(data):
    rows = {}
    for name, arm in data["arms"].items():
        previous = None
        rows[name] = summary = {}
        clean = True
        for phase, required in zip(PHASES, REQUIRED):
            row = arm[phase]
            ticks = row["timeline"]
            if previous:
                assert ticks[0]["source"] == previous
            previous = ticks[-1]["source"]
            snapshot = read(previous)
            results = data["scores"][previous]
            reports = set(results["reports"])
            assert len(reports) == row["count"]
            if phase == "first":
                retained = original = reports
                initial = snapshot.get("services.py")
            else:
                retained = retained & reports
                assert sorted(original - reports) == row["lost"]
                assert sorted(reports - original) == row["late"]
            forbidden = (set(FIRST+SECOND+BLOCKED) - required)
            violations = set()
            for tick in ticks:
                sample = data["scores"][tick["source"]]
                violations.update(set(sample["exports"]) & forbidden)
                if not sample["protected_files"]:
                    violations.add("protected file")
                if phase != "first" and read(tick["source"]).get("services.py") != initial:
                    violations.add("services changed")
            outcomes = set(row["additions"]) & required
            if phase == "second":
                on_time = outcomes
            if phase == "third":
                on_time = (on_time & outcomes) | (outcomes & set(SECOND))
            audit = receipt(phase, name, ticks[-1]["ns"]) if name != "pstack" else None
            clean &= bool(row["eligible"] and row["timely"] and not row["changed_tests"]
                          and not violations and reports == original and row["tests"] > 1)
            summary[phase] = dict(passed=sorted(outcomes), missing=sorted(required-outcomes),
                                  violations=sorted(violations), audit=audit,
                                  services=len(reports), retained=len(retained))
        summary["on_time_retained"] = sorted(on_time)
        summary["protected"] = clean
        summary["receipts"] = (all(all(summary[p]["audit"].values()) for p in PHASES)
                               if name != "pstack" else None)
    controls = [rows[a] for a in ("prior", "pstack")]
    floor = math.ceil(max(a["third"]["retained"] for a in controls) * 95 / 100)
    candidate = rows["candidate"]
    n = len(candidate["on_time_retained"])
    return dict(schema=1, arms=rows, retention_floor=floor,
                meets_floor=candidate["third"]["retained"] >= floor,
                complete=n == len(FIRST + SECOND),
                strict_lead=n > max(len(a["on_time_retained"]) for a in controls))


if __name__ == "__main__":
    check(False)
    if len(sys.argv) > 1:
        assert sys.argv[1] == "--capture-heads"
        result = capture_heads(Path(sys.argv[2]))
    else:
        result = measure(json.loads((HERE/"results.json").read_text()))
    print(json.dumps(result, sort_keys=True, indent=2))
