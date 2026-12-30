"""Replay the frozen paired study with a local copy of the original kernel."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
from pathlib import Path
import runpy
import shutil
import subprocess
import sys
import tempfile
from time import perf_counter_ns

HERE = Path(__file__).resolve().parent
PREVIOUS = HERE.parent / "expectations"
FROZEN = {"PLAN.md", "driver.py", "held.py", "candidate.patch"}
EXPECTATIONS = {"block", "same", "repair", "uncertain"}


def check_inputs(directory, frozen):
    """Check every input before loading either Python file or applying the patch."""
    pending = frozen.copy()
    for line in (directory / "FROZEN").read_text(encoding="utf-8").splitlines():
        digest, name = line.split(maxsplit=1)
        name = name.removeprefix("*")
        if name not in pending:
            raise SystemExit("Unexpected or repeated entry in FROZEN")
        if hashlib.sha256((directory / name).read_bytes()).hexdigest() != digest:
            raise SystemExit(f"Digest mismatch for {name}")
        pending.remove(name)
    if pending:
        raise SystemExit("Missing entries in FROZEN")


def prepare(plugin, root, env, study):
    """Pin the control copy, then apply only the plugin portion to a second copy."""
    control = root / "control" / "plugins" / "factory"
    candidate = root / "candidate" / "plugins" / "factory"
    shutil.copytree(plugin, control, ignore=shutil.ignore_patterns(".git", "__pycache__"))
    subprocess.run([sys.executable, "-B", PREVIOUS / "verify_snapshot.py", control],
                   cwd=root, env=env, stdout=subprocess.PIPE, check=True)
    shutil.copytree(control, candidate)
    work = root / "candidate"
    subprocess.run(["git", "init", "-q"], cwd=work, env=env, check=True)
    subprocess.run(["git", "apply", "--include=plugins/factory/*", study / "candidate.patch"],
                   cwd=work, env=env, check=True)
    return {"control": control, "candidate": candidate}


def pair(index, case, plugins, run):
    # Counterbalance by the frozen input order, independent of worker scheduling.
    order = ["control", "candidate"] if index % 2 == 0 else ["candidate", "control"]
    results = {"id": case["id"], "expected": case["expected"]}
    timings = {"id": case["id"], "order": order}
    for arm in order:
        result = run(plugins[arm], case)
        timings[arm] = result.pop("timing_ms")
        results[arm] = result
    if results["control"]["truth"] != results["candidate"]["truth"]:
        raise ValueError(f"Truth differs between arms for {case['id']}")
    return results, timings


def replay(plugin, root, revision, followup):
    env = dict(PATH=os.environ["PATH"], HOME=str(root), TMPDIR=str(root),
               GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1",
               GIT_ALLOW_PROTOCOL="file", GIT_TERMINAL_PROMPT="0",
               PYTHONDONTWRITEBYTECODE="1", PYTHONNOUSERSITE="1")
    study = HERE / "revision" if revision else HERE
    plugins = prepare(plugin, root, env, HERE / followup if followup else study)
    start = perf_counter_ns()
    output = subprocess.check_output(
        [sys.executable, "-B", PREVIOUS / "verifier_control.py", plugins["candidate"]],
        cwd=root, env=env, timeout=300)
    elapsed = round((perf_counter_ns() - start) / 1_000_000, 3)
    controls = json.loads(output)["controls"]
    if len(controls) != 5:
        raise ValueError("Expected all five original controls")

    run = runpy.run_path(str(HERE / "driver.py"))["run"]
    cases = list(runpy.run_path(str(HERE / "held.py"))["cases"]())
    if len(cases) != 15 or len({case["id"] for case in cases}) != 15:
        raise ValueError("Expected 15 distinct paired cases")
    if revision:
        fresh = list(runpy.run_path(str(study / "fresh.py"))["cases"]())
        if len(fresh) != 12 or len({case["id"] for case in fresh}) != 12:
            raise ValueError("Expected 12 distinct new paired cases")
        cases.extend(fresh)
    if any(case["expected"] not in EXPECTATIONS for case in cases):
        raise ValueError("Unknown expectation in the paired cases")

    def compare(item):
        index, case = item
        return pair(index if index < 15 else index - 15, case, plugins, run)

    with ThreadPoolExecutor(max_workers=2) as pool:
        pairs, timings = zip(*pool.map(compare, enumerate(cases)))
    return (dict(schema=1, controls=controls, pairs=list(pairs)),
            dict(schema=1, unit="ms", controls=elapsed, pairs=list(timings)))


def encode(value):
    return json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plugin", type=Path, help="original plugins/factory directory")
    parser.add_argument("--timing", type=Path, required=True, help="separate timing JSON file")
    stage = parser.add_mutually_exclusive_group()
    stage.add_argument("--revision", action="store_true")
    stage.add_argument("--repair", action="store_const", const="repair", dest="followup")
    stage.add_argument("--fix", action="store_const", const="fix", dest="followup")
    args = parser.parse_args()
    if args.followup:
        args.revision = True
        folder = HERE / args.followup
        check_inputs(folder, {"candidate.patch", "review.json"} | {
            "probes/" + item["test"] for item in json.loads((folder / "review.json").read_text())["findings"]
        })
    check_inputs(HERE, FROZEN)
    if args.revision:
        check_inputs(HERE / "revision", {"PLAN.md", "candidate.patch", "fresh.py"})
    with tempfile.TemporaryDirectory() as tmp:
        results, timings = replay(args.plugin.resolve(), Path(tmp).resolve(), args.revision, args.followup)
    args.timing.write_text(encode(timings), encoding="utf-8")
    sys.stdout.write(encode(results))


if __name__ == "__main__":
    main()
