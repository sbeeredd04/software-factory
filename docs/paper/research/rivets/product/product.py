"""Replay the archived Rivet starter and the common release from all three clones."""

import json
import subprocess
import sys
import tempfile
from hashlib import sha256
from pathlib import Path

ROOT = Path(__file__).resolve().parent
# Frozen inputs and the two approved file digests shared by the three releases.
FILES = {
    "check.py": "cfa3d52a3fb6fadfb5cc89c48c4f8dc34f2778627ff7dc3f436d62d8258e16a6",
    "rivet.py": "3bb4d30649705a38132d8ef154790f23bce365e27497a5a462951a7b3caf95f4",
    "starter/bins.py": "eb87d211845731050730c7a7a521f5238e96a4ad77bfa0e4e45be704ce2a73f5",
    "starter/test_app.py": "b9f7621ad79077f2e1210667cba42884fa1ae8cf3584c99d5ec265178fc8d53a",
    "release/bins.py": "3b5dc9dffdbb580e93e00ef2a65bbb9b04b6561822a7ecf7ee2cf3671e2fac76",
    "release/test_app.py": "a358df635a7922ab4a2d0d563314c694d101cefd88e1dfd000226e9d6dfdb5e4",
}
# SHA-256 of the complete recorded grader output, including the trailing LF.
GRADES = {
    "starter": "3d44a5a875aac7ab9243ec24b03e7258b38235a7f5cab820de87c3d429aece53",
    "release": "e69c865a80aa275ce673aed0658a76eb55e8c112549221078dcd3567f317436b",
}


def verified(name):
    path = ROOT / name
    if path.is_symlink() or path.parent.is_symlink() or not path.is_file():
        raise SystemExit(f"Expected a regular file for {name}")
    data = path.read_bytes()
    if sha256(data).hexdigest() != FILES[name]:
        raise SystemExit(f"Digest mismatch for {name}")
    return data


def replay(label, tests, files):
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        (work / "check.py").write_bytes(files["check.py"])
        app = work / label
        app.mkdir()
        for name in ("rivet.py", f"{label}/bins.py", f"{label}/test_app.py"):
            (app / Path(name).name).write_bytes(files[name])

        def run(*args):
            return subprocess.run(
                [sys.executable, *args], cwd=app, stdin=subprocess.DEVNULL,
                env={"TMPDIR": tmp, "PYTHONNOUSERSITE": "1", "PYTHONUTF8": "1"},
                capture_output=True, timeout=60,
            )

        suite = run("-B", "-m", "unittest", "-q", "test_app")
        if suite.returncode or f"Ran {tests} tests ".encode() not in suite.stderr:
            raise SystemExit(f"{label} did not pass the {tests}-test suite")
        grade = run("-IB", work / "check.py", app)
        if grade.returncode != int(label == "starter") or sha256(grade.stdout).hexdigest() != GRADES[label]:
            raise SystemExit(f"{label} did not reproduce the archived blind grade")
        checks = json.loads(grade.stdout)["checks"]
        failed = [item["name"] for item in checks if not item["passed"]]
        detail = f" (expected failures in {', '.join(failed)})" if failed else ""
        print(f"{label} suite {tests}/{tests}, blind {len(checks)-len(failed)}/{len(checks)}{detail}")


if __name__ == "__main__":
    try:
        inputs = {name: verified(name) for name in FILES}
        replay("starter", 3, inputs)
        replay("release", 5, inputs)
        print("Both approved release digests match")
    except (OSError, subprocess.TimeoutExpired) as exc:
        sys.exit(f"Product replay failed ({type(exc).__name__})")
