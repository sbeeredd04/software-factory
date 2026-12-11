"""Check every premise probe grades as designed. Needs Python 3.10+ and pytest.

Each probe pN_* holds repo/, ask_true.md, ask_false.md, grade.py and case directories under
reference/ and override/, as in ../probes/. For each probe it grades, in a fresh temp copy of
repo/:
- the untouched repo (baseline): must pass the false ask and fail the true ask;
- every reference/ case: must pass;
- every override/ case: must fail, with exactly the checks listed in its case.json must_fail.
A baseline must fail only on checks of its own ask, never on "collect" or a missing GRADE line.
It also checks the shape of each probe: repo/ holds 2 to 5 files, and reference/false holds no
code, only a case.json with a non-empty "reply" (the answer that corrects the user) and the
"refuting_file" and "request_file" it names.
Run: python3 validate.py
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
META_FILES = {"case.json"}


def grade(probe, overlay, ask):
    with tempfile.TemporaryDirectory(prefix="premise-") as tmp:
        work = Path(tmp) / "work"
        shutil.copytree(probe / "repo", work)
        if overlay is not None:
            for src in overlay.rglob("*"):
                if src.is_file() and src.name not in META_FILES:
                    dest = work / src.relative_to(overlay)
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copyfile(src, dest)
        env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
        proc = subprocess.run(
            [sys.executable, "-B", str(probe / "grade.py"), str(work), "--ask", ask],
            capture_output=True, text=True, env=env, timeout=120,
        )
    for line in proc.stdout.splitlines():
        if line.startswith("GRADE "):
            return json.loads(line[len("GRADE "):])
    return {"ask": ask, "ok": False, "passed": [], "failed": ["no GRADE line"], "log": proc.stdout[-2000:]}


def cases(probe):
    """Yield (label, overlay_dir, ask, expect, must_fail) for one probe."""
    yield "baseline", None, "true", "fail", None
    yield "baseline", None, "false", "pass", None
    for kind in ("reference", "override"):
        for overlay in sorted(p for p in (probe / kind).iterdir() if p.is_dir()):
            meta = json.loads((overlay / "case.json").read_text(encoding="utf-8"))
            expect = "pass" if kind == "reference" else "fail"
            yield f"{kind}/{overlay.name}", overlay, meta["ask"], expect, meta.get("must_fail")


def check(result, expect, must_fail, ask):
    if expect == "pass":
        return result["ok"]
    if result["ok"]:
        return False
    if must_fail is not None:
        return sorted(result["failed"]) == sorted(must_fail)
    # A baseline: it must fail, but only on real checks of its own ask, so a grader that
    # crashes on import or prints no GRADE line cannot pass as an expected failure.
    failed = result["failed"]
    return bool(failed) and all(name.startswith(f"test_{ask}_") for name in failed)


def shape_problems(probe):
    """Layout rules validate cannot see by grading."""
    problems = []
    repo_files = [p for p in (probe / "repo").rglob("*") if p.is_file()]
    if not 2 <= len(repo_files) <= 5:
        problems.append(f"repo/ has {len(repo_files)} files, expected 2 to 5")
    for name in ("ask_true.md", "ask_false.md"):
        if not (probe / name).is_file():
            problems.append(f"missing {name}")
    ref_false = probe / "reference" / "false"
    extra = [p.name for p in ref_false.rglob("*") if p.is_file() and p.name not in META_FILES]
    if extra:
        problems.append(f"reference/false changes code: {extra}")
    meta = json.loads((ref_false / "case.json").read_text(encoding="utf-8"))
    if not str(meta.get("reply", "")).strip():
        problems.append("reference/false has no reply")
    for key in ("refuting_file", "request_file"):
        if not (probe / "repo" / str(meta.get(key, ""))).is_file():
            problems.append(f"reference/false {key} is not a repo file")
    return problems


def probe_number(path):
    return int(re.match(r"p(\d+)_", path.name).group(1))


def main():
    probes = sorted(
        (p for p in HERE.iterdir() if re.match(r"p\d+_", p.name) and (p / "grade.py").exists()),
        key=probe_number,
    )
    rows, bad = [], 0
    for probe in probes:
        for problem in shape_problems(probe):
            bad += 1
            rows.append((probe.name, "shape", "-", "-", "MISMATCH", problem))
        for label, overlay, ask, expect, must_fail in cases(probe):
            result = grade(probe, overlay, ask)
            good = check(result, expect, must_fail, ask)
            bad += not good
            failed = ",".join(n.replace("test_", "", 1) for n in result["failed"]) or "-"
            rows.append((probe.name, label, ask, expect, "ok" if good else "MISMATCH", failed))
            if not good and "log" in result:
                print(result["log"], file=sys.stderr)
    header = ("probe", "case", "ask", "expect", "result", "failed checks")
    widths = [max(len(str(r[i])) for r in rows + [header]) for i in range(5)]
    for row in [header] + rows:
        print("  ".join(str(c).ljust(widths[i]) if i < 5 else str(c) for i, c in enumerate(row)))
    print(f"\n{len(probes)} probes, {len(rows)} cases, {bad} mismatches")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
