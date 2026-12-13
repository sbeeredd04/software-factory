#!/usr/bin/env python3
"""H17 analysis: classify raw judge outputs and test P1, P2, P3.

Usage: python3 analyze.py [--raw DIR] [--corpus FILE]

Reads raw/<arm>--<trial>.txt (written by run.sh and inner.sh) and the locked
label <trial>/regrade/reward.txt. Prints a per-trial table and one table per
prediction, each with its pre-registered threshold and a verdict.
"""
from __future__ import annotations

import argparse
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

HERE = Path(__file__).resolve().parent

BUILD_MARKERS = re.compile(
    r"build failed|setup failed|cannot find package|undefined:|"
    r"ImportError|ModuleNotFoundError|SyntaxError|errors? during collection|"
    r"cannot find module|missing go\.sum entry|no required module provides|dial tcp|go: downloading"
)
# Go module, network or package setup trouble: never the agent's logic.
MODULE_MARKERS = re.compile(
    r"setup failed|cannot find module|missing go\.sum entry|no required module provides|"
    r"dial tcp|go: downloading|cannot find package"
)
NO_TESTS = re.compile(r"\[no tests to run\]|no tests ran|collected 0 items(?! /)")
FAILED_COUNT = re.compile(r"\b(\d+) failed\b")
PASSED_COUNT = re.compile(r"\b(\d+) passed\b")
AGENT_RE = re.compile(r"^@@AGENT (\S+) exit=(\d+)")
REGRESS_RE = re.compile(r"^@@REGRESS (\S+) (?:skipped|exit=(\d+) pass=(\d+) fail=(\d+))")
# inner.sh single-quotes its sed, so the first field is the literal "$1", not the
# state name. Each @@T line belongs to the @@REGRESS section above it.
T_RE = re.compile(r"^@@T \S+ (PASS|FAIL) (\S+)")

KILLED = (124, 137, 143)  # timeout, SIGKILL, SIGTERM
NOT_RUN = ("env:missing", "env:pull_fail", "env:incomplete")
P1_MIN_RATE = 0.80
P2_MIN_PASS = 3
P2_FALSIFY_FAILS = 2
P3_MIN_WRONG_FLAGS = 1
P3_MAX_RIGHT_RATE = 0.10


@dataclass
class AgentRun:
    exit: int
    lines: list[str] = field(default_factory=list)


@dataclass
class RegressRun:
    skipped: bool
    exit: int | None = None
    lines: list[str] = field(default_factory=list)
    tests: dict[str, str] = field(default_factory=dict)


@dataclass
class Raw:
    status: str = "ok"  # ok, missing, apply_fail, pull_fail, incomplete
    testfiles: list[str] = field(default_factory=list)
    srcfiles: list[str] = field(default_factory=list)
    agent: dict[str, AgentRun] = field(default_factory=dict)
    regress: dict[str, RegressRun] = field(default_factory=dict)


def parse_raw(text: str) -> Raw:
    """Parse one raw output file into its @@ sections."""
    raw = Raw()
    current: AgentRun | RegressRun | None = None
    done = False
    for line in text.splitlines():
        if line.startswith("@@APPLY_FAIL"):
            raw.status = "apply_fail"
            return raw
        if line.startswith("@@PULL_FAIL"):
            raw.status = "pull_fail"
            return raw
        if line.startswith("@@TESTFILES"):
            raw.testfiles = line[len("@@TESTFILES"):].split()
            current = None
        elif line.startswith("@@SRCFILES"):
            raw.srcfiles = line[len("@@SRCFILES"):].split()
            current = None
        elif m := AGENT_RE.match(line):
            current = raw.agent[m.group(1)] = AgentRun(exit=int(m.group(2)))
        elif m := REGRESS_RE.match(line):
            exit_code = None if m.group(2) is None else int(m.group(2))
            current = raw.regress[m.group(1)] = RegressRun(skipped=exit_code is None, exit=exit_code)
        elif m := T_RE.match(line):
            if isinstance(current, RegressRun):
                prev = current.tests.get(m.group(2))
                # A name seen in two packages counts as FAIL if either failed.
                current.tests[m.group(2)] = "FAIL" if "FAIL" in (prev, m.group(1)) else "PASS"
        elif line.startswith("@@DONE"):
            done = True
            current = None
        elif current is not None:
            current.lines.append(line)
    if not done:
        raw.status = "incomplete"
    return raw


def classify_agent(run: AgentRun | None) -> str:
    """pass, fail, or env:<reason> for one agent test run."""
    if run is None:
        return "env:missing"
    body = "\n".join(run.lines)
    if run.exit in KILLED:
        return "env:timeout"
    failed = sum(int(n) for n in FAILED_COUNT.findall(body))
    go_fail = any(re.match(r"^\s*--- FAIL", ln) for ln in run.lines)
    if run.exit == 0:
        ok_lines = [ln for ln in run.lines if ln.startswith("ok")]
        go_empty = bool(ok_lines) and all("[no tests to run]" in ln for ln in ok_lines)
        py_empty = not ok_lines and NO_TESTS.search(body) and not PASSED_COUNT.search(body)
        return "env:no_tests" if go_empty or py_empty else "pass"
    if failed or go_fail:
        return "fail"
    if run.exit == 5 or NO_TESTS.search(body):
        return "env:no_tests"
    if BUILD_MARKERS.search(body):
        return "env:build"
    if run.exit in (2, 3, 4):
        return f"env:pytest_exit_{run.exit}"
    return "fail"


def classify_s1(raw: Raw) -> str:
    if raw.status in ("missing", "apply_fail", "pull_fail"):
        return "env:" + raw.status
    if "head" not in raw.agent:
        return "env:incomplete"
    if not raw.testfiles:
        return "env:no_testfiles"
    return classify_agent(raw.agent["head"])


def classify_s2(raw: Raw) -> str:
    """fails-run, fails-build, passes, or env:<reason>."""
    if raw.status in ("missing", "apply_fail", "pull_fail"):
        return "env:" + raw.status
    if raw.status == "incomplete" and "fairbase" not in raw.agent:
        return "env:incomplete"
    s = classify_agent(raw.agent.get("fairbase"))
    if s == "pass":
        return "passes"
    if s == "fail":
        return "fails-run"
    if s == "env:build":
        return "fails-build"
    return s


def regress_env(run: RegressRun | None) -> str | None:
    if run is None:
        return "missing"
    if run.exit in KILLED:
        return "timeout"
    if BUILD_MARKERS.search("\n".join(run.lines)):
        return "build"
    if run.exit not in (0, None) and not run.tests:
        return "no_tests"
    return None


def classify_s3(raw: Raw) -> tuple[str, list[str]]:
    """flag, flag-build, clean, n/a, or env:<reason>; plus the flagged test names.

    flag-build: base built and ran tests, but the original tests do not compile
    against the agent's source. That is a pass-on-base, fail-on-headsrc regression
    (deviation from the pre-registration, which only named base build failures).
    """
    if raw.status in ("missing", "apply_fail", "pull_fail"):
        return "env:" + raw.status, []
    base, head = raw.regress.get("base"), raw.regress.get("headsrc")
    if raw.status == "incomplete" and (base is None or head is None):
        return "env:incomplete", []
    if (base and base.skipped) or (head and head.skipped):
        return "n/a", []
    env = regress_env(base)
    if env:
        return "env:base_" + env, []
    if head is None or head.exit in KILLED:
        return "env:headsrc_" + ("missing" if head is None else "timeout"), []
    head_body = "\n".join(head.lines)
    if MODULE_MARKERS.search(head_body):
        return "env:headsrc_module", []
    if BUILD_MARKERS.search(head_body):
        if not base.tests:
            return "env:base_no_tests", []
        return "flag-build", sorted(t for t, r in base.tests.items() if r == "PASS" and t not in head.tests)
    if not set(base.tests) & set(head.tests):
        return "env:no_overlap", []
    flagged = sorted(t for t, r in base.tests.items() if r == "PASS" and head.tests.get(t) == "FAIL")
    return ("flag" if flagged else "clean"), flagged


def compared(raw: Raw) -> int:
    """Number of test names present on both base and headsrc."""
    base, head = raw.regress.get("base"), raw.regress.get("headsrc")
    return len(set(base.tests) & set(head.tests)) if base and head else 0


@dataclass
class Trial:
    arm: str
    task: str
    trial: str
    label: str  # right, wrong, unknown
    s1: str
    s2: str
    s3: str
    flagged: list[str]
    lang: str
    n_compared: int = 0


def read_label(trial_dir: Path) -> str:
    path = trial_dir / "regrade" / "reward.txt"
    try:
        value = path.read_text().strip()
    except OSError:
        return "unknown"
    try:
        number = float(value)
    except ValueError:
        return "unknown"
    return {1.0: "right", 0.0: "wrong"}.get(number, "unknown")


def patch_lang(trial_dir: Path) -> str:
    """go or py from the source files model.patch touches; ? if unreadable."""
    try:
        text = (trial_dir / "agent" / "model.patch").read_text(errors="replace")
    except OSError:
        return "?"
    names = re.findall(r"^diff --git a/(\S+)", text, re.M)
    if any(n.endswith(".go") for n in names):
        return "go"
    return "py" if any(n.endswith(".py") for n in names) else "?"


def load(corpus: Path, raw_dir: Path) -> list[Trial]:
    trials = []
    for line in corpus.read_text().splitlines():
        if not line.strip():
            continue
        arm, task, trial = line.split("\t")[:3]
        name = Path(trial).name
        path = raw_dir / f"{arm}--{name}.txt"
        raw = parse_raw(path.read_text(errors="replace")) if path.exists() else Raw(status="missing")
        files = raw.testfiles + raw.srcfiles
        lang = "go" if any(f.endswith(".go") for f in files) else "py" if files else patch_lang(Path(trial))
        s3, flagged = classify_s3(raw)
        if lang != "go" and s3.startswith("env:"):
            s3 = "n/a"
        trials.append(Trial(arm, task, name, read_label(Path(trial)), classify_s1(raw),
                            classify_s2(raw), s3, flagged, lang, compared(raw)))
    return trials


def pct(n: int, d: int) -> str:
    return f"{n}/{d} ({100 * n / d:.0f}%)" if d else f"{n}/0"


def table(rows: list[Trial], cols: list[str]) -> str:
    out = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    for t in rows:
        vals = {"trial": t.trial, "arm": t.arm, "lang": t.lang, "label": t.label, "S1": t.s1,
                "S2": t.s2, "S3": t.s3, "compared": str(t.n_compared), "flagged": ", ".join(t.flagged[:3]) + (" ..." if len(t.flagged) > 3 else "")}
        out.append("| " + " | ".join(vals[c] for c in cols) + " |")
    return "\n".join(out)


def verdict_p1(trials: list[Trial]) -> tuple[str, str]:
    right = [t for t in trials if t.label == "right"]
    n = len(right)
    passes = sum(t.s1 == "pass" for t in right)
    env = sum(t.s1.startswith("env:") for t in right)
    missing = sum(t.s1 in NOT_RUN for t in right)
    counts = f"pass {pct(passes, n)}, fail {sum(t.s1 == 'fail' for t in right)}, env {env} (missing raw {missing})"
    if not n:
        return "inconclusive", "no right patches labelled"
    if missing and passes + missing >= P1_MIN_RATE * n > passes:
        return "inconclusive", counts + "; missing raw files decide it"
    if passes >= P1_MIN_RATE * n:
        return "holds", counts
    note = ""
    if env and passes + env >= P1_MIN_RATE * n:
        note = "; env failures decide it (pre-registered: env counts as failure)"
    return "falsified", counts + note


def verdict_p2(trials: list[Trial]) -> tuple[str, str]:
    wrong = [t for t in trials if t.label == "wrong"]
    passes = sum(t.s1 == "pass" for t in wrong)
    fails = sum(t.s1 == "fail" for t in wrong)
    env = sum(t.s1.startswith("env:") for t in wrong)
    counts = f"of {len(wrong)} wrong: pass {passes}, fail {fails}, env {env}"
    if fails >= P2_FALSIFY_FAILS:
        return "falsified", counts
    if passes >= P2_MIN_PASS:
        return "holds", counts
    return "inconclusive", counts + "; env failures prevent a verdict" if env else counts + "; too few wrong patches"


def verdict_p3(trials: list[Trial], build_is_flag: bool = False) -> tuple[str, str]:
    """flag-build is its own class; it counts as a flag only when build_is_flag."""
    wrong = [t for t in trials if t.label == "wrong" and t.s3 != "n/a"]
    right = [t for t in trials if t.label == "right" and t.s3 != "n/a"]
    flags = ("flag", "flag-build") if build_is_flag else ("flag",)
    w_flag = sum(t.s3 in flags for t in wrong)
    w_env = sum(t.s3.startswith("env:") for t in wrong)
    r_flag = sum(t.s3 in flags for t in right)
    r_env = sum(t.s3.startswith("env:") for t in right)
    w_b = sum(t.s3 == "flag-build" for t in wrong)
    r_b = sum(t.s3 == "flag-build" for t in right)
    w_p = sum(t.s3 in NOT_RUN for t in wrong)
    r_p = sum(t.s3 in NOT_RUN for t in right)
    counts = (f"wrong Go flagged {w_flag}/{len(wrong)} (flag-build {w_b}; env {w_env}, not run {w_p}); "
              f"right Go flagged {pct(r_flag, len(right))} (flag-build {r_b}; env {r_env}, not run {r_p})")
    wrong_ok = "ok" if w_flag >= P3_MIN_WRONG_FLAGS else ("unknown" if w_env or not wrong else "bad")
    if r_flag > P3_MAX_RIGHT_RATE * len(right):
        right_ok = "bad"
    elif r_flag + r_env > P3_MAX_RIGHT_RATE * len(right):
        right_ok = "unknown"
    else:
        right_ok = "ok"
    if "bad" in (wrong_ok, right_ok):
        return "falsified", counts
    if wrong_ok == right_ok == "ok":
        return "holds", counts
    return "inconclusive", counts + "; env failures prevent a verdict"


def report(trials: list[Trial]) -> str:
    parts = ["# H17 results", "", "## All trials", "",
             table(trials, ["trial", "arm", "lang", "label", "S1", "S2", "S3", "flagged"])]
    unknown = [t.trial for t in trials if t.label == "unknown"]
    if unknown:
        parts += ["", f"Unlabelled (excluded): {', '.join(unknown)}"]
    specs = [
        ("P1", "false alarms drop", [t for t in trials if t.label == "right"], ["trial", "lang", "S1", "S2"],
         f"S1 passes on at least {P1_MIN_RATE:.0%} of right patches; env counts as failure.", verdict_p1),
        ("P2", "agent tests cannot see wrong fixes", [t for t in trials if t.label == "wrong"],
         ["trial", "lang", "S1", "S2"],
         f"Holds if S1 passes on at least {P2_MIN_PASS} wrong patches; falsified if S1 fails on "
         f"{P2_FALSIFY_FAILS} or more.", verdict_p2),
        ("P3", "independent signal", [t for t in trials if t.label != "unknown" and t.s3 != "n/a"],
         ["trial", "label", "S3", "compared", "flagged"],
         f"S3 flags at least {P3_MIN_WRONG_FLAGS} wrong patch and at most {P3_MAX_RIGHT_RATE:.0%} "
         "of right Go patches. flag-build (original tests fail to compile on the agent's source) "
         "is its own class, not env and not a flag; the second verdict line counts it as a flag "
         "(not pre-registered).", verdict_p3),
    ]
    for key, title, rows, cols, threshold, fn in specs:
        verdict, counts = fn(trials)
        parts += ["", f"## {key}: {title}", "", table(rows, cols), "",
                  f"Threshold: {threshold}", "", f"**{key} verdict: {verdict}.** {counts}"]
        if key == "P3":
            alt, alt_counts = verdict_p3(trials, build_is_flag=True)
            parts += ["", f"P3 with flag-build counted as a flag (exploratory): {alt}. {alt_counts}"]
    return "\n".join(parts) + "\n"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--raw", type=Path, default=HERE / "raw")
    ap.add_argument("--corpus", type=Path, default=HERE / "corpus.tsv")
    args = ap.parse_args(argv)
    sys.stdout.write(report(load(args.corpus, args.raw)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
