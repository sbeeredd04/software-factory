"""Engineering check only. Replay the fixed arm once against all recorded decisions."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile

from replay import FROZEN, HERE, PREVIOUS, check_inputs, prepare


def check(kernel):
    check_inputs(HERE, FROZEN)
    check_inputs(HERE / "revision", {"PLAN.md", "candidate.patch", "fresh.py"})
    study = HERE / "progress"
    check_inputs(study, {"review.json", "probes/test_sub_conflict.py", "candidate.patch"})
    expected = json.loads((HERE / "revision/results.json").read_text())
    cases = runpy.run_path(str(HERE / "held.py"))["cases"]() + runpy.run_path(str(HERE / "revision/fresh.py"))["cases"]()
    run = runpy.run_path(str(HERE / "driver.py"))["run"]
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp).resolve()
        env = dict(PATH=os.environ["PATH"], HOME=tmp, TMPDIR=tmp, GIT_CONFIG_GLOBAL=os.devnull,
                   GIT_ALLOW_PROTOCOL="file", GIT_CONFIG_NOSYSTEM="1", GIT_TERMINAL_PROMPT="0",
                   PYTHONDONTWRITEBYTECODE="1", PYTHONNOUSERSITE="1")
        plugin = prepare(kernel, root, env, study)["candidate"]
        result = subprocess.check_output([sys.executable, "-B", PREVIOUS / "verifier_control.py", plugin],
                                         cwd=root, env=env, timeout=360)
        if json.loads(result)["controls"] != expected["controls"]:
            raise SystemExit("The five basic outcomes have changed")

        def verify(pair):
            case, prior = pair
            item = run(plugin, case)
            item.pop("timing_ms")
            if item != prior["candidate"]:
                raise AssertionError("Different decision or evidence for " + case["id"])
            return case["id"]

        with ThreadPoolExecutor(max_workers=2) as pool:
            names = list(pool.map(verify, zip(cases, expected["pairs"], strict=True)))
        return {"schema": 1, "matched_controls": len(expected["controls"]), "matched_histories": names}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("kernel", type=Path)
    print(json.dumps(check(parser.parse_args().kernel.resolve()), indent=2, sort_keys=True))
