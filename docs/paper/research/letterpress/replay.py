"""Replay saved observations and reassemble the exact original plugin in a temporary copy."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
PY = sys.executable


def check_files():
    checked = set()
    for manifest in ("FROZEN", "SUPPLEMENT", "PRIOR", "CANDIDATE", "TRANSFERCHECK", "FINAL", "REPAIRCHECK", "INTEGRATED", "STATUS", "OBSERVED"):
        for line in (HERE / manifest).read_text().splitlines():
            digest, name = line.split("  ", 1)
            target = HERE / "review/original_tests.py" if name == "project/tests/test_queue_revision.py" else HERE / name
            if hashlib.sha256(target.read_bytes()).hexdigest() != digest:
                raise ValueError(name)
            checked.add(name)
    print(len(checked), "distinct files match the manifests")


def study():
    for variant in (HERE, HERE / "rerun"):
        with tempfile.TemporaryDirectory() as folder:
            dest = Path(folder)
            shutil.copytree(HERE / "design", dest / "design")
            for filename in ("score.py", "base.json", "base-committed.json"):
                shutil.copyfile(HERE / filename, dest / filename)
            for filename in ("candidate.json", "candidate-committed.json"):
                shutil.copyfile(variant / filename, dest / filename)
            calculated = subprocess.check_output([PY, "-B", "score.py"], cwd=dest)
            if calculated != (variant / "scores.json").read_bytes():
                raise ValueError("scoring mismatch")
            arms = json.loads(calculated)["arms"]
            for name, arm in arms.items():
                if not arm["clocks_seconds"]["within_limit"]:
                    raise ValueError(name)
                print(variant.name, name, arm["counts"]["probes_all_checks"],
                      "of 8, committed recovery", arm["additional_control"]["checks"]["corrected_restart"])
    for wave, labels in (("holdout", ("base", "candidate")), ("transfer", ("first", "final")), ("review", ("control", "repair"))):
        start = int((HERE / ("launch-" + wave)).read_text())
        stop = int((HERE / ("join-" + wave)).read_text())
        launches = []
        for label in labels:
            data = json.loads((HERE / "blind" / (label + ".json")).read_text())["cases"]
            left, right = map(int, (HERE / "blind" / (label + ".time")).read_text().split())
            if not start <= left < right <= stop or right - left > 300_000_000_000:
                raise ValueError("invalid clock")
            launches.append(left)
            checks = [all(v["checks"].values()) for v in data.values()]
            if checks != [v["passed"] for v in data.values()]:
                raise ValueError(label)
            print(wave, label, sum(checks), "of", len(checks), "seconds", round((right-left)/1e9, 3))
        print("stagger", round((launches[1]-launches[0])/1e9, 3), "wave", round((stop-start)/1e9, 3))


def kernel():
    # Apply the recorded delta only to a disposable copy. No Git repository is required.
    with tempfile.TemporaryDirectory() as temp:
        dest = Path(temp) / "plugins/factory"
        shutil.copytree(ROOT / "plugins/factory", dest, ignore=shutil.ignore_patterns("__pycache__"))
        # The status fix is incremental. All earlier plugin patches start at the original kernel.
        status = str(HERE / "status.patch")
        subprocess.run(["git", "apply", "--reverse", status], cwd=temp, check=True)
        subprocess.run(["git", "apply", "--check", status], cwd=temp, check=True)
        for patch in ("integrated.patch", "repaired.patch", "final.patch", "change.patch"):
            if patch == "integrated.patch":
                subprocess.run(["git", "apply", "--reverse", str(HERE / patch)], cwd=temp, check=True)
                subprocess.run([PY, "-B", str(HERE.parent / "expectations/verify_snapshot.py"), str(dest)], check=True)
                old = HERE.parent / "staffing/switchyard"
                for script, output in (("assess.py", "result.json"), ("swap.py", "swap.json")):
                    if subprocess.check_output([PY, "-B", script, str(dest)], cwd=old) != (old / output).read_bytes():
                        raise ValueError(output)
            subprocess.run(["git", "apply", "--check", str(HERE / patch)], cwd=temp, check=True)
        print("original kernel, prior observer scores, status delta and four cumulative patches checked for applicability")


if __name__ == "__main__":
    check_files()
    study()
    kernel()
