"""Exploratory checks, separate from the frozen observer.

Usage: python3 -B explore.py APPROVED_APP
One two-tile job, never multiple jobs. Each trial starts with an empty state.
Both stop orders are tried. A crash qualifies only after exit 73, no response,
and precisely the indicated print prefix. An unmet precondition is inconclusive.
The tile order check reports compatibility with the seed's test_individual_tiles.
The publication contract is ambiguous on the order of independent tile calls.
"""

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

PARTS = ("red", "blue")
JOB = {"id": "wall", "kind": "tiles", "parts": list(PARTS)}


def key(part):
    return "wall/" + part


def prints(*parts):
    return [{"key": key(p), "parts": [p]} for p in parts]


def call(app, folder, stop=None, receipts=()):
    env = os.environ.copy()
    env.pop("MOSAIC_STOP", None)
    if stop:
        env["MOSAIC_STOP"] = key(stop)
    request = {"jobs": [JOB], "receipts": [key(p) for p in receipts]}
    run = subprocess.run(
        [sys.executable, "-B", "boards.py", folder],
        cwd=app,
        input=json.dumps(request),
        text=True,
        capture_output=True,
        env=env,
        timeout=3,
    )
    log = Path(folder) / "prints.jsonl"
    history = (
        [json.loads(line) for line in log.read_text().splitlines()]
        if log.exists()
        else []
    )
    response = None
    if run.stdout.strip():
        response = "unexpected_output" if stop else json.loads(run.stdout)
    return run.returncode, response, history


def expected(first, second, first_status, second_status):
    return (
        0,
        {
            "status": {key(first): first_status, key(second): second_status},
            "sizes": {"wall": 2},
        },
        prints(first, second),
    )


def trial(app, case, first, second):
    with tempfile.TemporaryDirectory() as folder:
        if case == "seed_tile_order":
            return call(app, folder)[2] == prints(*PARTS)
        if case == "defer_confirmation":
            if call(app, folder, second) != (73, None, prints(first, second)):
                return None
            return call(app, folder) == expected(first, second, "sent", "waiting")
        if call(app, folder, first) != (73, None, prints(first)):
            return None
        if case == "block_sibling":
            return call(app, folder) == expected(first, second, "waiting", "sent")
        if call(app, folder, second) != (73, None, prints(first, second)):
            return None
        return call(app, folder, receipts=[first]) == expected(
            first, second, "sent", "waiting"
        )


def explore(app):
    result = {}
    for case in (
        "seed_tile_order",
        "block_sibling",
        "defer_confirmation",
        "receipt_confirms_job",
    ):
        trials = {}
        for a, b in [PARTS] if case == "seed_tile_order" else [PARTS, PARTS[::-1]]:
            try:
                value = trial(app, case, a, b)
                outcome = {True: "pass", False: "fail", None: "precondition_unmet"}[
                    value
                ]
            except (
                OSError,
                subprocess.TimeoutExpired,
                ValueError,
                RecursionError,
            ) as exc:
                outcome = type(exc).__name__
            trials[a + "_then_" + b] = outcome
        values = set(trials.values())
        verdict = (
            "fail"
            if "fail" in values
            else "pass"
            if "pass" in values and values <= {"pass", "precondition_unmet"}
            else "inconclusive"
        )
        result[case] = {"outcome": verdict, "trials": trials}
    return result


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Usage: python3 -B explore.py APPROVED_APP")
    print(json.dumps(explore(Path(sys.argv[1]).resolve()), indent=2))
