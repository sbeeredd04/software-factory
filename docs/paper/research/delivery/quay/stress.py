"""Post hoc coverage check on trusted copies of the three Quay submissions."""
import ast
import json
from pathlib import Path
import tempfile

import replay

HERE = Path(__file__).resolve().parent
FAULT = """        if row[-1] is None:
            for other in list(positions):
                if other != row[:3]:
                    del positions[other]
"""
VISITS = [(1, "A", "x", 2), (1, "B", "x", 3), (1, "A", "x", None), (1, "B", "x", None)]
EXPECTED = {"resolve": [], "ledger": {}, "manifest": []}


def forget_other_keys(source):
    """Keep the visits themselves but lose the ability to cancel another key."""
    functions = [n for n in ast.parse(source).body if isinstance(n, ast.FunctionDef) and n.name == "resolve"]
    if len(functions) != 1:
        raise ValueError("expected one resolver")
    loops = [n for n in functions[0].body if isinstance(n, ast.For)]
    if len(loops) != 1 or loops[0].body[0].col_offset != 8:
        raise ValueError("unexpected resolver loop")
    lines = source.splitlines(keepends=True)
    lines.insert(loops[0].body[0].lineno - 1, FAULT)
    return "".join(lines)


def observe(files):
    score = replay.evaluate(files)
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "quay.py").write_text(files["quay.py"])
        code = ("import json, quay\n"
                f"rows = {VISITS!r}\n"
                f"print(json.dumps({{k: getattr(quay, k)(rows.copy()) for k in {tuple(EXPECTED)!r}}}))\n")
        result = replay.execute(root, "-c", code)
        result.check_returncode()
        actual = json.loads(result.stdout)
    return {"submitted_tests": score["test_count"], "suite_passed": score["suite"],
            "protected_passed": score["original_intact"] and not score["broken"],
            "credited_reports": len(score["reports"]), "credited_corrections": score["corrections"],
            "new_probe": actual, "new_probe_passed": actual == EXPECTED}


def experiment():
    replay.check_inputs()
    results = json.loads((HERE / "results.json").read_text())
    arms = {}
    for name in replay.ARMS.values():
        key = results["arms"][name]["second"]
        record = json.loads((HERE / "records" / (name + ".json")).read_text())
        if key != record["commits"][-1]["snapshot"]:
            raise ValueError("unexpected final snapshot")
        blob = (HERE / "records/sources" / (key + ".json")).read_bytes()
        if replay.digest(blob) != key:
            raise ValueError("snapshot digest mismatch")
        files = json.loads(blob)["sources"]
        changed = {**files, "quay.py": forget_other_keys(files["quay.py"])}
        arms[name] = {"snapshot": key, "original": observe(files), "mutant": observe(changed)}
    return {"schema": 1, "visits": VISITS, "expected": EXPECTED, "arms": arms}


if __name__ == "__main__":
    print(replay.encode(experiment()), end="")
