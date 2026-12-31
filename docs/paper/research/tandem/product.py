"""Replay the two product fixtures offline with Python 3.11 or later."""

import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parent
MANIFEST = "e3863bfd44c0acaec986a72c3b80114d7aac77692039b027c304fd3d5714dab1"
ENV = {key: value for key, value in os.environ.items() if not key.startswith("PYTHON")}
ENV["PYTHONNOUSERSITE"] = "1"


def verified(path, digest):
    data = (ROOT / path).read_bytes()
    if hashlib.sha256(data).hexdigest() != digest:
        raise SystemExit(f"Digest mismatch for {path}")
    return data


def states(app):
    # The fixture directories name the edits. Yard lands them in reverse order.
    first, second = "LR" if app == "hall" else "RL"
    return {
        "initial": "",
        "first": first,
        "second alone": second,
        "sibling alone": "S",
        "broken": "",
        "combined": "LR",
        "sibling on first": first + "S",
        "repaired": "LRS",
    }


def errors(app, state):
    """Predict every differing row, including both output bytes and line endings."""
    if state not in ("broken", "combined"):
        return {}
    broken = state == "broken"
    result = {}
    for n in range(1, 21):
        if app == "hall":
            report = "total"
            actual, expected = (7 * n // 2, 7 * n) if broken else (3 * n, 5 * n)
        else:
            report = "trips"
            limit = 5 if broken else 4
            actual = -(-n // limit)
            expected = -(-n // (limit - 1))
        if actual != expected:
            result[f"{report} {n}"] = (f"{actual}\n", f"{expected}\n")
    return result


def replay(inputs, app, state, flags):
    edits = {"L": "first", "R": "second", "S": "sibling"}
    layers = ["base", *(edits[flag] for flag in flags)]
    if state in ("broken", "repaired"):
        layers.append("broken" if state == "broken" else "repair")
    with TemporaryDirectory() as tmp:
        project = Path(tmp)
        for layer in layers:
            for path, data in inputs.items():
                if path.parent == Path("fixture", app, layer):
                    (project / path.name).write_bytes(data)
        grader = project / "full.py"
        grader.write_bytes(inputs[Path("blind/full.py")])

        def run(*args):
            return subprocess.run(
                [sys.executable, *args], cwd=project, env=ENV,
                capture_output=True, text=True, timeout=120,
            )

        guard = run("-B", "-m", "unittest", "-q", "contract")
        grade = run("-IB", grader, project, app, flags)

    wanted = errors(app, state)
    if not grade.stdout:
        raise SystemExit(f"{app} {state} no grade returned\n{grade.stderr}")
    outcome = json.loads(grade.stdout)
    rows = outcome["checks"]
    differences = {r["label"]: (r["observed"], r["expected"]) for r in rows if not r["verdict"]}
    if (
        len(rows) != 80 or len({r["label"] for r in rows}) != 80
        or any(r["exit"] != 0 for r in rows) or differences != wanted
        or outcome["passed"] != (not wanted) or grade.returncode != int(bool(wanted))
    ):
        raise SystemExit(f"{app} {state} unexpected grade {differences!r}")
    if wanted:
        key = "total 10" if app == "hall" else "trips 10"
        actual, expected = wanted[key]
        detail = f"{actual.encode()!r} != {expected.encode()!r}"
        valid = guard.returncode == 1 and detail in guard.stderr and "FAILED (failures=1)" in guard.stderr
    else:
        valid = guard.returncode == 0 and guard.stderr.strip().endswith("OK")
    if not valid or "Ran 1 test" not in guard.stderr:
        raise SystemExit(f"{app} {state} unexpected guard result\n{guard.stderr}")
    print(f"{app} {state}   guard exit {guard.returncode}   {len(differences)}/80 mismatches", flush=True)


def main():
    if sys.version_info < (3, 11):
        raise SystemExit("Use Python 3.11 or later to replay the product checks.")
    lines = verified("SHA256SUMS", MANIFEST).decode().splitlines()
    inputs = {Path(path): verified(path, digest) for digest, path in map(str.split, lines)}
    for app in ("hall", "yard"):
        for state, flags in states(app).items():
            replay(inputs, app, state, flags)
    print("All 16 guard outcomes and 1,280 product checks matched predictions.")


if __name__ == "__main__":
    main()
