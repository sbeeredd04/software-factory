"""Score all three products in one checkout, preserving the original test cases."""
import argparse
import ast
import json
import tempfile
from pathlib import Path

from bundle import PRODUCTS, build
from score import HERE, capture_run, check, encode, fingerprint, summarize


def combined_score(fixture, sources):
    with tempfile.TemporaryDirectory() as tmp:
        repo = Path(tmp)
        for name, text in sources.items():
            if not name.endswith(".py") or Path(name).name != name or name.startswith("oracle_"):
                raise ValueError("Unexpected filename")
            (repo / name).write_text(text)
        submitted = check(repo)
        tests = sorted((fixture / "repo").glob("test*.py"))
        for test in tests:
            (repo / test.name).write_bytes(test.read_bytes())
        smoke = check(repo, *(test.stem for test in tests))
        legacy, passed = {}, {}
        total = 0
        for name in PRODUCTS:
            oracle = (HERE / "fixtures" / name / "oracle.py").read_text()
            module = "oracle_" + name
            (repo / (module + ".py")).write_text(oracle.replace("import app\n", f"import {name} as app\n"))
            legacy[name] = check(repo, module + ".Legacy")
            classes = [c.name for c in ast.parse(oracle).body
                       if isinstance(c, ast.ClassDef) and c.name.startswith("Outcome")]
            total += len(classes)
            passed[name] = [c for c in classes if check(repo, module + "." + c)]
        if total != 26 or len(tests) != 3:
            raise ValueError("Changed task set")
        eligible = all(legacy.values()) and smoke and submitted
        return {"legacy": legacy, "original": smoke, "submitted": submitted, "passed": passed,
                "credit": sum(map(len, passed.values())) if eligible else 0, "total": total}


def run(records):
    results = {}
    with tempfile.TemporaryDirectory() as tmp:
        fixture = Path(tmp)
        build(fixture)
        base = combined_score(fixture, {p.name: p.read_text() for p in (fixture / "repo").glob("*.py")})
        if not (base["original"] and all(base["legacy"].values()) and base["submitted"]) or any(base["passed"].values()):
            raise ValueError("Baseline must preserve the old behavior and lack all new outcomes")
        for arm in ("sstack", "pstack", "modules"):
            record = json.loads((records / (arm + ".json")).read_text())
            steps = []
            for event in record["commits"]:
                key = event["snapshot"]
                if len(key) != 64 or set(key) - set("0123456789abcdef"):
                    raise ValueError("Invalid digest")
                text = (records / "sources" / (key + ".json")).read_text()
                if key != fingerprint(text):
                    raise ValueError("Recorded snapshot changed")
                steps.append({**event, **combined_score(fixture, json.loads(text)["sources"])})
            results[arm] = {"max_gap_ns": record["max_gap_ns"], **summarize(steps)}
    return {"schema": 1, "products": list(PRODUCTS), "arms": results}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--capture", type=Path, nargs=3, metavar=("SSTACK", "PSTACK", "MODULES"))
    parser.add_argument("--records", type=Path, default=HERE / "records" / "overload")
    args = parser.parse_args()
    if args.capture:
        for name, root in zip(("sstack", "pstack", "modules"), args.capture):
            entry = capture_run(root, args.records / "sources")
            with (args.records / (name + ".json")).open("x") as f:
                f.write(encode(entry))
    print(encode(run(args.records)), end="")
