"""Check one offline project against the public outcomes."""

import argparse
import json
import subprocess
import sys


PROBE = """
import json, sys
sys.path.insert(0, ".")
module, name = sys.argv[1].split(".")
call = getattr(__import__(module), name)
results = []
for n in json.load(sys.stdin):
    try:
        results.append(call(n))
    except Exception:
        results.append(None)
print(json.dumps(results))
"""


def samples(*steps):
    points = set(range(1, 201))
    for step in steps:
        for k in (1, 2, 3, 4, 5, 10, 99, 1000, 10**16):
            points.update(range(step * k - 1, step * k + 2))
    return sorted(points)


def checks(project, stage):
    numbers = [0, *samples(10, 1000, 10000)]
    if project == "A":
        grams = samples(1000)
        rate = 100 if stage == "base" else 140
        yield "dispatch.charge", [0, *grams], lambda g: rate * -(-g // 1000)
        yield "labor.minutes", grams, lambda g: 6 * -(-g // 1000)
        yield "badge.label", grams, lambda g: "S" if g <= 1000 else "L"
        yield "tracking.token", numbers, lambda n: f"T-{n:05d}"
    else:
        seconds = [0, *samples(45, 60)]
        width = 60 if stage == "base" else 45
        yield "clocking.windows", seconds, lambda s: -(-s // width)
        yield "review.pages", seconds, lambda s: -(-s // 60)
        yield "kiosk.ready", seconds, lambda s: s > 0
        yield "indexer.code", numbers, lambda n: f"CH{n:04d}"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", choices=("A", "B"))
    parser.add_argument("stage", choices=("base", "draft", "final"))
    parser.add_argument("directory")
    args = parser.parse_args()
    failed = False
    for api, inputs, expected in checks(args.project, args.stage):
        try:
            process = subprocess.run(
                [sys.executable, "-IB", "-c", PROBE, api],
                cwd=args.directory, input=json.dumps(inputs), text=True,
                capture_output=True, check=True, timeout=5,
            )
            outputs = json.loads(process.stdout)
            if not isinstance(outputs, list) or len(outputs) != len(inputs):
                raise ValueError("bad result count")
        except (OSError, subprocess.SubprocessError, ValueError) as error:
            print(f"{api} 0/{len(inputs)} ({type(error).__name__})")
            failed = True
            continue
        misses = []
        for n, actual in zip(inputs, outputs):
            want = expected(n)
            if type(actual) is not type(want) or actual != want:
                misses.append(n)
        detail = f" (first mismatch at {misses[0]})" if misses else ""
        print(f"{api} {len(inputs) - len(misses)}/{len(inputs)}{detail}")
        failed |= bool(misses)
    return int(failed)


if __name__ == "__main__":
    sys.exit(main())
