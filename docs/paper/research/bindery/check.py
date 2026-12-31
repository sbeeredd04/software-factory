"""Offline black-box check. Run python3 -IB check.py PROJECT_ROOT."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from time import monotonic

# wrap, atlas, guide, review. Pocket is fixed.
FINAL = (2, 9, 10, 9)
TRANSFER = (
    ((0, 10, 20, 10), 1),
    ((1, 10, 20, 10), 5),
    ((4, 16, 6, 26), 6),
    ((4, 29, 27, 29), 40),
    ((3, 1, 1, 1), 13),
)
SETTINGS = ("wrap", "atlas", "guide", "review")


def cases(settings, copies):
    wrap, atlas, guide, review = settings
    for product, pages in (("atlas", atlas), ("guide", guide),
                           ("review", review), ("pocket", 5)):
        sheets = ((pages + wrap + 9) // 10) * copies
        for report, number in (
            ("pages", pages), ("wrap", wrap), ("sheets", sheets),
            ("cost", 7 * sheets), ("crates", (sheets + 4) // 5),
            ("rush", (copies + 3) // 4),
        ):
            yield (product, report, str(copies)), f"{number}\n"


def ignore(directory, names):
    return [n for n in names if n in {".git", "__pycache__", ".venv"}
            or n.endswith(".pyc") or (Path(directory) / n).is_symlink()]


def grade(source, result):
    deadline = monotonic() + 60
    env = {k: v for k, v in os.environ.items() if not k.startswith("PYTHON")}
    env["PYTHONNOUSERSITE"] = "1"

    def check(root, phase, args, expected):
        kind = "stamp" if len(args) == 1 else "rush" if args[1] == "rush" else "core"
        bucket = result["counts"][phase][kind]
        left = deadline - monotonic()
        if left <= 0:
            raise TimeoutError("60 second suite limit")
        evidence = {"phase": phase, "args": args, "expected": expected}
        if phase == "transfer":
            evidence["settings"] = dict(zip(SETTINGS, settings))
        try:
            process = subprocess.run(
                [sys.executable, "-B", "app.py", *args], cwd=root, env=env,
                stdin=subprocess.DEVNULL, capture_output=True, timeout=min(2, left),
            )
            if process.returncode == 0 and process.stdout == expected.encode():
                bucket["passed"] += 1
                return
            evidence.update(exit=process.returncode,
                            stdout=process.stdout[:300].decode(errors="replace"),
                            stderr=process.stderr[-300:].decode(errors="replace"))
        except subprocess.TimeoutExpired:
            evidence["error"] = "timeout"
        bucket["failed"] += 1
        result["mismatches"].append(evidence)

    if not (source / "app.py").is_file():
        raise ValueError("PROJECT_ROOT must contain app.py")
    with tempfile.TemporaryDirectory(prefix="bindery-grade-") as tmp:
        def fresh(name):
            return shutil.copytree(source, Path(tmp) / name, ignore=ignore)

        root = fresh("nominal")
        check(root, "nominal", ("stamp",), "Bindery\n")
        for copies in (3, 4):
            for args, expected in cases(FINAL, copies):
                check(root, "nominal", args, expected)
        for i, (settings, copies) in enumerate(TRANSFER):
            root = fresh(str(i))
            for key, value in zip(SETTINGS, settings):
                path = root / f"{key}.py"
                if not path.is_file():
                    raise ValueError(f"Missing {path.name}")
                path.write_text(f"{key.upper()} = {value}\n", encoding="ascii")
            for args, expected in cases(settings, copies):
                check(root, "transfer", args, expected)


def main():
    counts = {phase: {kind: {"passed": 0, "failed": 0} for kind in kinds}
              for phase, kinds in (("nominal", ("core", "rush", "stamp")),
                                   ("transfer", ("core", "rush")))}
    result = {"counts": counts, "mismatches": []}
    try:
        if len(sys.argv) != 2:
            raise ValueError("Usage: python3 -IB check.py PROJECT_ROOT")
        grade(Path(sys.argv[1]).resolve(), result)
    except (OSError, ValueError, shutil.Error) as error:
        result["error"] = str(error)
    result["passed"] = sum(b["passed"] for phase in counts.values() for b in phase.values())
    result["failed"] = len(result["mismatches"])
    result["unrun"] = 169 - result["passed"] - result["failed"]
    result["ok"] = "error" not in result and result["passed"] == 169
    print(json.dumps(result, sort_keys=True))
    return int(not result["ok"])


if __name__ == "__main__":
    sys.exit(main())
