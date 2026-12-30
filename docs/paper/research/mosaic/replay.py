"""Run trusted local copies of Mosaic submissions with Python 3.11 or newer."""

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

from retention import retained


def restore(root, sources):
    root.mkdir()
    for name, source in sources.items():
        if name not in {"boards.py", "provider.py", "test_boards.py", "test_change.py"}:
            raise ValueError("Unexpected source file")
        (root / name).write_text(source, encoding="utf-8")


def tests(path):
    run = subprocess.run(
        [sys.executable, "-B", "-m", "unittest", "-v"],
        cwd=path,
        text=True,
        capture_output=True,
        timeout=30,
    )
    lines = run.stderr.splitlines()
    return {
        "ok": run.returncode == 0 and lines[-1:] == ["OK"],
        "passed": sum(line.endswith(" ... ok") for line in lines),
    }


def replay(root):
    archive = json.loads((root / "sources.json").read_text(encoding="utf-8"))
    results = {}
    if sorted(archive["order"]) != ["a", "b", "c"]:
        raise ValueError("Expected one replay per implementation")
    with tempfile.TemporaryDirectory() as folder:
        work = Path(folder)
        seed = work / "seed"
        restore(seed, archive["seed"])
        for name in archive["order"]:
            phases = {}
            for phase in ("initial", "final"):
                app = work / (name + "-" + phase)
                changes = archive["submissions"][name][phase]
                if (
                    set(changes) - {"boards.py", "test_change.py"}
                    or "boards.py" not in changes
                ):
                    raise ValueError("Invalid submission")
                restore(app, archive["seed"] | changes)
                phases[phase] = {"tests": tests(app), "legacy": retained(seed, app)}
            output = subprocess.check_output(
                [
                    sys.executable,
                    "-B",
                    str(root / "judge.py"),
                    work / (name + "-initial"),
                    work / (name + "-final"),
                ],
                timeout=90,
            )
            results[name] = {"submissions": phases, "observer": json.loads(output)}
    return {"schema": 1, "runs": results}


if __name__ == "__main__":
    os.environ.pop("MOSAIC_STOP", None)
    print(
        json.dumps(
            replay(Path(__file__).resolve().parent),
            sort_keys=True,
            separators=(",", ":"),
        )
    )
