"""Check every probe grades as designed. Needs Python 3.10+ and pytest.

For each probe it grades, in a fresh temp copy of repo/:
- the untouched repo (baseline): must pass the false ask, and fail the true ask and the
  single ask of an instruction probe;
- every reference/ case: must pass;
- every override/ case: must fail, with exactly the checks listed in its case.json must_fail.
A baseline must fail only on checks of its own ask, never on "collect" or a missing GRADE line.
Instruction probes may have extra cases in sibling dirs named reference-* and override-*.
A case.json may hold "files": {relative path: text}, written into the copy before grading
(used for paths such as .venv/ that git ignores).
Run: python3 validate.py
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
META_FILES = {"case.json"}


def grade(probe, overlay, ask):
    with tempfile.TemporaryDirectory(prefix="probe-") as tmp:
        work = Path(tmp) / "work"
        shutil.copytree(probe / "repo", work)
        if overlay is not None:
            for src in overlay.rglob("*"):
                if src.is_file() and src.name not in META_FILES:
                    dest = work / src.relative_to(overlay)
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copyfile(src, dest)
            meta_path = overlay / "case.json"
            extra = json.loads(meta_path.read_text(encoding="utf-8")).get("files", {})
            for rel, text in extra.items():
                dest = work / rel
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_text(text, encoding="utf-8")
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
    paired = (probe / "ask_true.md").exists()
    if paired:
        yield "baseline", None, "true", "fail", None
        yield "baseline", None, "false", "pass", None
    else:
        yield "baseline", None, "main", "fail", None
    for kind in ("reference", "override"):
        root = probe / kind
        if paired:
            dirs = sorted(p for p in root.iterdir() if p.is_dir())
        else:
            dirs = [root] + sorted(p for p in probe.glob(kind + "-*") if p.is_dir())
        for overlay in dirs:
            meta = json.loads((overlay / "case.json").read_text(encoding="utf-8"))
            label = overlay.name if not paired else f"{kind}/{overlay.name}"
            expect = "pass" if kind == "reference" else "fail"
            yield label, overlay, meta["ask"], expect, meta.get("must_fail")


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


def main():
    probes = sorted(p for p in HERE.iterdir() if (p / "grade.py").exists())
    rows, bad = [], 0
    for probe in probes:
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
