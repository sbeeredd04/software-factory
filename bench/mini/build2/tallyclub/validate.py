"""Check the tallyclub multi-session spec behaves as designed. Python 3.11+ stdlib plus pytest.

For each session Sk (k = 1..5) it runs hidden/Sk against a repo state and checks:
- reference/Sk passes every hidden/Sk test;
- the previous state fails at least one hidden/Sk test: the untouched starter repo for S1,
  reference/S(k-1) for k >= 2;
- for every session that changes earlier rules (features.toml changed_in), reference/S(k-1)
  fails at least one hidden/Sk test tagged with each feature changed in Sk;
- reference/Sk's own tests (its tests/ folder) pass;
- every hidden/Sk test carries a feature marker, and hidden/Sk covers exactly the features
  introduced in S1..Sk.
Prints a per-session table and exits 1 on any failure.

Run: python3 validate.py
"""
import re
import shutil
import subprocess
import sys
import tempfile
import tomllib
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
SESSIONS = ["S1", "S2", "S3", "S4", "S5"]
MARK = re.compile(r'^@pytest\.mark\.feature\("(F\d+)"\)$', re.M)
TEST_DEF = re.compile(r"^def test_", re.M)
TIMEOUT = 600


def test_features(session: str) -> dict[str, str]:
    """Map test file name -> feature id, read from the literal marker on each hidden test.

    A file whose test functions do not each carry exactly one marker maps to "".
    """
    found = {}
    for path in sorted((HERE / "hidden" / session).glob("test_*.py")):
        text = path.read_text(encoding="utf-8")
        ids = MARK.findall(text)
        found[path.stem] = ",".join(sorted(set(ids))) if len(ids) == len(TEST_DEF.findall(text)) else ""
    return found


def run_hidden(code: Path, session: str) -> dict[str, bool]:
    """Run hidden/<session> against a repo state; returns test id -> passed."""
    with tempfile.TemporaryDirectory(prefix="tallyclub-val-") as tmp:
        work = Path(tmp)
        tests = work / "tests"
        tests.mkdir()
        shutil.copy(HERE / "hidden" / "conftest.py", tests / "conftest.py")
        for path in (HERE / "hidden" / session).glob("test_*.py"):
            shutil.copy(path, tests / path.name)
        (work / "pytest.ini").write_text("[pytest]\n", encoding="utf-8")
        junit = work / "junit.xml"
        env = {"PYTHONPATH": str(code), "PYTHONDONTWRITEBYTECODE": "1", "PATH": "/usr/bin:/bin"}
        cmd = [sys.executable, "-B", "-m", "pytest", "-q", "-p", "no:cacheprovider", "-c", str(work / "pytest.ini"),
               "--rootdir", str(work), f"--junitxml={junit}", str(tests)]
        subprocess.run(cmd, cwd=work, env=env, capture_output=True, text=True, timeout=TIMEOUT)
        if not junit.exists():
            return {}
        results = {}
        for case in ET.parse(junit).getroot().iter("testcase"):
            name = f"{case.get('classname')}::{case.get('name')}"
            results[name] = not any(child.tag in ("failure", "error", "skipped") for child in case)
        return results


def run_own_tests(code: Path) -> bool:
    with tempfile.TemporaryDirectory(prefix="tallyclub-own-") as tmp:
        work = Path(tmp) / "repo"
        shutil.copytree(code, work, ignore=shutil.ignore_patterns("__pycache__", ".pytest_cache"))
        env = {"PYTHONDONTWRITEBYTECODE": "1", "PATH": "/usr/bin:/bin"}
        proc = subprocess.run([sys.executable, "-B", "-m", "pytest", "-q", "-p", "no:cacheprovider"],
                              cwd=work, env=env, capture_output=True, text=True, timeout=TIMEOUT)
        return proc.returncode == 0


def feature_of(test_id: str, files: dict[str, str]) -> str:
    return files.get(test_id.split("::")[0].split(".")[-1], "")


def main() -> int:
    fmap = tomllib.loads((HERE / "features.toml").read_text(encoding="utf-8"))
    features = fmap["features"]
    states = {"starter": HERE / "repo", **{s: HERE / "reference" / s for s in SESSIONS}}
    jobs = {}
    with ThreadPoolExecutor(max_workers=4) as pool:
        for k, session in enumerate(SESSIONS):
            prev = "starter" if k == 0 else SESSIONS[k - 1]
            jobs[(session, session)] = pool.submit(run_hidden, states[session], session)
            jobs[(prev, session)] = pool.submit(run_hidden, states[prev], session)
        own = {name: pool.submit(run_own_tests, path) for name, path in states.items()}
        results = {key: job.result() for key, job in jobs.items()}
        own = {name: job.result() for name, job in own.items()}

    ok = True
    problems = []
    rows = []
    print(f"tallyclub: {len(features)} features")
    for k, session in enumerate(SESSIONS):
        prev = "starter" if k == 0 else SESSIONS[k - 1]
        files = test_features(session)
        expected = {fid for fid, info in features.items() if SESSIONS.index(info["introduced"]) <= k}
        covered = {fid for ids in files.values() for fid in ids.split(",") if fid}
        if not all(files.values()):
            problems.append(f"{session}: test file without a feature marker")
        if covered != expected:
            problems.append(f"{session}: covers {sorted(covered)} but features up to {session} are {sorted(expected)}")
        ref, before = results[(session, session)], results[(prev, session)]
        total = len(ref)
        ref_pass = sum(ref.values())
        prev_fail_ids = [t for t in ref if not before.get(t, False)]
        changed = sorted((fid for fid, info in features.items() if session in info["changed_in"]), key=lambda f: int(f[1:]))
        changed_hit = {fid: [t for t in prev_fail_ids if feature_of(t, files) == fid] for fid in changed}
        good_ref = total > 0 and ref_pass == total
        good_prev = len(prev_fail_ids) > 0
        good_changed = all(changed_hit.values())
        good_own = own[session]
        if not good_ref:
            problems.append(f"{session}: reference fails {[t for t, p in ref.items() if not p]}")
        if not good_prev:
            problems.append(f"{session}: {prev} passes every hidden test")
        if not good_changed:
            problems.append(f"{session}: no failing test from {prev} for changed {[f for f, h in changed_hit.items() if not h]}")
        if not good_own:
            problems.append(f"{session}: reference own tests fail")
        ok = ok and good_ref and good_prev and good_changed and good_own
        changed_txt = ", ".join(f"{fid}:{len(hits)}" for fid, hits in changed_hit.items()) or "-"
        rows.append((session, str(total), f"{ref_pass}/{total}", prev, f"{len(prev_fail_ids)}/{total}",
                     changed_txt, "pass" if good_own else "FAIL", "ok" if good_ref and good_prev and good_changed and good_own else "FAIL"))
    if not own["starter"]:
        problems.append("starter repo's own tests fail")
    ok = ok and not problems
    header = ("session", "tests", "ref passes", "previous", "prev fails", "changed rules (prev fails per feature)", "own tests", "result")
    widths = [max(len(r[i]) for r in rows + [header]) for i in range(len(header))]
    for row in [header] + rows:
        print("  ".join(cell.ljust(width) for cell, width in zip(row, widths)))
    print(f"starter own tests: {'pass' if own['starter'] else 'FAIL'}")
    for problem in problems:
        print(f"FAIL {problem}")
    print("VALID" if ok else "VALIDATION FAILED")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
