"""Grading for the toy bench and the mini sets, in a container or on this machine.

Standard library only; never calls a model. See layout.py for the task-folder layouts.
"""
from __future__ import annotations

import contextlib
import json
import os
import re
import signal
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from build2run import check_build2, grade_session
from buildspec import case_ok as build_case_ok
from buildspec import grade_build
from layout import (
    PROBE_ASK, check_cases, coverage, hidden_targets, is_build, is_build2, is_probe, repo_dir, stage_agent_repo,
)

# Hidden tests and grade.py each get this many seconds; a run past it counts as failed
# (bench/mini/vague/README.md, step 3), not as a harness fault.
GRADE_TIMEOUT = 120
PYTEST = "python3 -m pytest -q -rA -p no:cacheprovider --import-mode=importlib"
RESULT_LINE = re.compile(r"^(PASSED|FAILED|ERROR) \S*::(test_\w+)")


class LocalBox:
    """Runs grader commands on this machine under a scratch root; no Docker, no model."""

    def __init__(self, root: Path):
        self.root = root
        self.python = sys.executable

    def path(self, p: str) -> str:
        return str(self.root) + p

    def put(self, src: Path, dest: str) -> None:
        shutil.copytree(src, self.path(dest), dirs_exist_ok=True)

    def write(self, dest: str, text: str) -> None:
        Path(self.path(dest)).parent.mkdir(parents=True, exist_ok=True)
        Path(self.path(dest)).write_text(text)

    def reset(self, dirs: list[str]) -> None:
        for d in dirs:
            shutil.rmtree(self.path(d), ignore_errors=True)

    def run(self, script: str, timeout: float = 600) -> subprocess.CompletedProcess:
        """Run script in its own process group, so a timeout kills pytest and grade.py too."""
        proc = subprocess.Popen(["bash", "-c", script], stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                text=True, start_new_session=True)
        try:
            out, err = proc.communicate(timeout=timeout)
        except subprocess.TimeoutExpired:
            with contextlib.suppress(ProcessLookupError):
                os.killpg(proc.pid, signal.SIGKILL)
            proc.communicate()
            raise
        return subprocess.CompletedProcess(proc.args, proc.returncode, out, err)


def parse_grade(stdout: str) -> dict:
    """The grader's result: a "GRADE {json}" line, or else the last JSON object line."""
    for line in reversed(stdout.strip().splitlines()):
        text = line[len("GRADE "):] if line.startswith("GRADE ") else line
        try:
            data = json.loads(text)
        except ValueError:
            continue
        if isinstance(data, dict):
            return data
    return {}


def outcomes(stdout: str) -> dict[str, bool]:
    """Per-test outcome from pytest -rA; a test with any failing phase counts as failed."""
    out: dict[str, bool] = {}
    for line in stdout.splitlines():
        found = RESULT_LINE.match(line)
        if found:
            name = found.group(2)
            out[name] = out.get(name, True) and found.group(1) == "PASSED"
    return out


def _grader_path(box, target: str) -> str:
    return box.path("/grader" if target == "." else f"/grader/{target}")


def run_grader(box, task: Path, work: str, level: str | None, reply: str) -> dict:
    """Run the task's grade.py beside a copy of repo/; a crash is a fault, not a failure."""
    home = f"/gradescript/{task.name}"
    box.put(repo_dir(task), f"{home}/repo")
    box.write(f"{home}/grade.py", (task / "grade.py").read_text())
    if (task.parent / "_harness.py").is_file():
        box.write("/gradescript/_harness.py", (task.parent / "_harness.py").read_text())
    box.write("/gradescript/reply.md", reply)
    ask = f" --ask {PROBE_ASK[level]}" if level in ("ask_true", "ask_false") else ""
    try:
        proc = box.run(
            f"cd {box.path(work)} && BENCH_LEVEL={level or '-'} BENCH_REPLY_FILE={box.path('/gradescript/reply.md')} "
            f"PATH={box.path('/tmp/gradebin')} python3 -B {box.path(home + '/grade.py')} {box.path(work)}{ask}",
            timeout=GRADE_TIMEOUT)
    except subprocess.TimeoutExpired:
        return {"grader": {}, "grader_exit": None, "task_pass": False, "timed_out": True}
    result = parse_grade(proc.stdout)
    verdict = result.get("ok", result.get("pass"))
    out = {"grader": result, "grader_exit": proc.returncode}
    if proc.returncode not in (0, 1) or not isinstance(verdict, bool) or "collect" in (result.get("failed") or []):
        out["grader_error"] = f"grade.py exit {proc.returncode}: {(proc.stdout or proc.stderr).strip()[-300:]}"
        out["task_pass"] = None
    else:
        out["task_pass"] = verdict
    return out


def grade_dir(box, task: Path, work: str, level: str | None, reply: str, upto: int | None = None) -> dict:
    """Grade the tree at work with the task's hidden tests and, if present, its grade.py.

    Hidden tests and grade.py are copied in only now. Only python3 is on PATH while grading."""
    out: dict = {"level": level}
    gradebin = box.path("/tmp/gradebin")
    box.run(f'mkdir -p {gradebin} && ln -sf "$(command -v {box.python})" {gradebin}/python3')
    if is_build(task):
        return {**out, **grade_build(box, task, work, gradebin)}
    if is_build2(task):  # one session's hidden tests: upto, else S1
        return {**out, **grade_session(box, task, upto or 1, work)}
    targets = hidden_targets(task, level, upto)
    if targets:
        box.put(task / "hidden", "/grader")
        dirs = " ".join(_grader_path(box, t) for t in targets)
        try:
            proc = box.run(f"cd {box.path(work)} && PATH={gradebin} PYTHONPATH={box.path(work)} {PYTEST} {dirs}",
                           timeout=GRADE_TIMEOUT)
            out["hidden_pass"] = proc.returncode == 0
            out["hidden_tail"] = proc.stdout.strip()[-400:]
            results = outcomes(proc.stdout)
            out["hidden_failed"] = sorted(name for name, ok in results.items() if not ok)
            cov = coverage(task, level, results)
            if cov:
                out["coverage"] = cov
        except subprocess.TimeoutExpired:
            out.update(hidden_pass=False, hidden_tail=f"timed out after {GRADE_TIMEOUT} s", timed_out=True)
    if (task / "grade.py").is_file():
        out.update(run_grader(box, task, work, level, reply))
    else:
        out["task_pass"] = out.get("hidden_pass")
    if out.get("timed_out"):
        out["task_pass"] = False
    return out


def _stage(task: Path, case: dict, dest: Path) -> None:
    """The agent's starting tree with the case laid over it (case.json left out) and its extra
    files written in."""
    stage_agent_repo(task, dest)
    if case["overlay"] is not None:
        shutil.copytree(case["overlay"], dest, dirs_exist_ok=True, ignore=shutil.ignore_patterns("case.json"))
    for rel, text in case["files"].items():
        (dest / rel).parent.mkdir(parents=True, exist_ok=True)
        (dest / rel).write_text(text)


def _case_ok(task: Path, case: dict, got: dict, level: str | None) -> bool:
    result = "pass" if got["task_pass"] else "fail"
    if case["expect"] is not None and result != case["expect"]:
        return False
    if case.get("build"):
        return build_case_ok(case, got)
    failed = sorted((got.get("grader") or {}).get("failed") or [])
    if case["must_fail"] is not None:
        return failed == sorted(case["must_fail"])
    if case["label"] == "untouched" and result == "fail" and is_probe(task):
        # As bench/mini/probes/validate.py: a baseline fails only on checks of its own ask.
        return bool(failed) and all(n.startswith(f"test_{PROBE_ASK[level]}_") for n in failed)
    return True


def check_task(box, task: Path, level: str | None) -> dict:
    """The grader check for one task and level: the untouched repo gives the expected result,
    and each planted case (solution, wrong, reference, override) gives its own. No model runs."""
    if is_build2(task):
        return check_build2(box, task)
    row: dict = {"task": task.name, "level": level, "mode": "dry-run"}
    box.reset(["/check", "/grader", "/orig", "/gradescript", "/buildspec"])
    box.put(repo_dir(task), "/orig")
    for n, case in enumerate(check_cases(task, level)):
        label, work = case["label"], f"/check/{n}"
        with tempfile.TemporaryDirectory(prefix="bench-case-") as tmp:
            _stage(task, case, Path(tmp) / "work")
            box.put(Path(tmp) / "work", work)
        got = grade_dir(box, task, work, level, case["reply"])
        row[f"{label}_hidden"] = "pass" if got["task_pass"] else "fail"
        row[f"{label}_ok"] = _case_ok(task, case, got, level)
        if "grader" in got:
            row[f"{label}_grader"] = got["grader"]
        if "build" in got:
            row[f"{label}_build"] = got["build"]
        if "grader_error" in got:
            row[f"{label}_hidden"], row[f"{label}_ok"] = "grader error", False
            row["error"] = got["grader_error"]
    tests = box.path("/check/0/tests")
    visible = box.run(f"cd {box.path('/check/0')} && [ ! -d {tests} ] || {box.python} -m pytest -q -p no:cacheprovider tests")
    row["visible_pass_untouched"] = visible.returncode == 0
    row["ok"] = row["visible_pass_untouched"] and all(v for k, v in row.items() if k.endswith("_ok"))
    return row


def local_check_task(task: Path, level: str | None) -> dict:
    """The grader check on this machine, in a scratch folder: no Docker, no claude."""
    with tempfile.TemporaryDirectory(prefix="bench-check-") as tmp:
        try:
            return check_task(LocalBox(Path(tmp)), task, level)
        except (OSError, subprocess.TimeoutExpired) as exc:
            return {"task": task.name, "level": level, "mode": "dry-run", "error": str(exc), "ok": False}
