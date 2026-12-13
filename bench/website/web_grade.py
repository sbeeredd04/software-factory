"""Website bench grading: one graded state, majority over passes, and the per-round score. Stdlib only.

A graded state is a commit of the agent's main branch, exported with git archive inside the agent's
machine, laid over with the canonical owned files of the graded round (bench_build.assemble) and run
against the hidden suite outside the agent's machine: DockerGrader in a fresh container from the same
image with --network none and TZ=UTC (section 9), LocalGrader on this machine for the harness's own tests.
Each state is graded twice; when any feature disagrees, three more passes run and the per-feature
majority stands. An in-scope feature with no result fails. A suite with no results file is a grader error.
"""
from __future__ import annotations

import json
import subprocess
import sys
import tarfile
import tempfile
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import bench_build
from web_layout import EVENT_ROUND, in_scope

PASSES = 2
EXTRA_PASSES = 3
SUITE_TIMEOUT = 900


def shards(files: list[str], jobs: int) -> list[list[str]]:
    jobs = max(1, min(jobs, len(files)))
    return [files[i::jobs] for i in range(jobs)]


def per_feature(tests: dict) -> dict[str, bool]:
    out: dict[str, bool] = {}
    for entry in tests.values():
        if entry["outcome"] != "skipped":
            out[entry["feature"]] = out.get(entry["feature"], True) and entry["outcome"] == "passed"
    return out


class LocalGrader:
    """The hidden suite with this machine's python and node. For tests and bench checks only."""

    def __init__(self, sealed: Path, jobs: int = 1):
        self.sealed, self.jobs = sealed, jobs

    def suite(self, build: Path, round_no: int, seed: int) -> dict:
        files = sorted(p.name for p in (self.sealed / "tests").glob("test_*.py"))
        with tempfile.TemporaryDirectory(prefix="web-grade-") as tmp:
            def one(i_part):
                i, part = i_part
                out = Path(tmp) / f"r{i}.json"
                cmd = [sys.executable, "-m", "pytest", *part, "-q", "-p", "no:cacheprovider", "--build",
                       str(build.resolve()), "--round", str(round_no), "--seed", str(seed), "--results", str(out)]
                subprocess.run(cmd, cwd=self.sealed / "tests", capture_output=True, text=True, timeout=SUITE_TIMEOUT)
                return json.loads(out.read_text()) if out.exists() else None
            with ThreadPoolExecutor(self.jobs) as pool:
                parts = list(pool.map(one, enumerate(shards(files, self.jobs))))
        return merge(parts)


class DockerGrader:
    """The hidden suite in a fresh container per graded state: --rm, --network none, TZ=UTC. Only the
    build, the tests and features.toml go in; the agent's machine never sees them."""

    def __init__(self, sealed: Path, image: str, jobs: int = 1):
        self.sealed, self.image, self.jobs = sealed, image, jobs

    def _sh(self, args: list[str], timeout: float = 300) -> subprocess.CompletedProcess:
        return subprocess.run(args, capture_output=True, text=True, timeout=timeout, check=False)

    def suite(self, build: Path, round_no: int, seed: int) -> dict:
        name = f"bench-grade-{uuid.uuid4().hex[:12]}"
        files = sorted(p.name for p in (self.sealed / "tests").glob("test_*.py"))
        try:
            started = self._sh(["docker", "run", "-d", "--rm", "--network", "none", "-e", "TZ=UTC", "--name", name,
                                self.image, "sleep", "infinity"])
            if started.returncode != 0:
                raise RuntimeError(f"grader container: {started.stderr.strip()[-300:]}")
            self._sh(["docker", "exec", "-u", "root", name, "mkdir", "-p", "/grade"])
            for src, dest in ((build, "/grade/build"), (self.sealed / "tests", "/grade/tests")):
                self._sh(["docker", "exec", "-u", "root", name, "mkdir", "-p", dest])
                got = self._sh(["docker", "cp", f"{src}/.", f"{name}:{dest}"], timeout=600)
                if got.returncode != 0:
                    raise RuntimeError(f"copy into grader: {got.stderr.strip()[-300:]}")
            self._sh(["docker", "cp", str(self.sealed / "features.toml"), f"{name}:/grade/features.toml"])
            self._sh(["docker", "exec", "-u", "root", name, "chown", "-R", "bench:bench", "/grade"])

            def one(i_part):
                i, part = i_part
                cmd = (f"cd /grade/tests && timeout {SUITE_TIMEOUT} python3 -m pytest {' '.join(part)} -q "
                       f"-p no:cacheprovider --build /grade/build --round {round_no} --seed {seed} "
                       f"--results /grade/r{i}.json >/dev/null 2>&1; cat /grade/r{i}.json 2>/dev/null")
                got = self._sh(["docker", "exec", "-u", "bench", name, "bash", "-c", cmd], timeout=SUITE_TIMEOUT + 60)
                try:
                    return json.loads(got.stdout) if got.stdout.strip() else None
                except ValueError:
                    return None
            with ThreadPoolExecutor(self.jobs) as pool:
                parts = list(pool.map(one, enumerate(shards(files, self.jobs))))
            return merge(parts)
        finally:
            self._sh(["docker", "rm", "-f", name])


def merge(parts: list[dict | None]) -> dict:
    if any(p is None for p in parts):
        return {"error": "a suite shard wrote no results", "tests": {}}
    tests = {k: v for p in parts for k, v in p.items()}
    return {"tests": tests, "features": per_feature(tests)}


def grade_build(grader, build: Path, round_no: int, features: dict[str, dict], seed: int = 0,
                passes: int = PASSES) -> dict:
    """Grade an assembled build: passes runs, plus EXTRA_PASSES when any in-scope feature disagrees;
    per-feature majority. Missing results count as fails."""
    scope = in_scope(features, round_no)
    started = time.time()
    runs = []
    for i in range(passes):
        runs.append(grader.suite(build, round_no, seed + i))
        if "error" in runs[-1]:
            return {"grader_error": runs[-1]["error"], "seconds": round(time.time() - started, 1)}
    split = [f for f in scope if len({r["features"].get(f, False) for r in runs}) > 1]
    if split:
        for i in range(EXTRA_PASSES):
            runs.append(grader.suite(build, round_no, seed + passes + i))
            if "error" in runs[-1]:
                return {"grader_error": runs[-1]["error"], "seconds": round(time.time() - started, 1)}
    votes = {f: sum(r["features"].get(f, False) for r in runs) for f in scope}
    return {"features": {f: votes[f] * 2 > len(runs) for f in scope}, "passes": len(runs), "split": split,
            "tests": runs[0]["tests"], "test_ids": {f: sorted(k for k, v in runs[0]["tests"].items()
                                                               if v["feature"] == f) for f in scope},
            "seconds": round(time.time() - started, 1)}


def extract(tar_path: Path, dest: Path) -> Path:
    """Unpack a git archive on the host with tarfile's data filter (no links or paths out of dest)."""
    dest.mkdir(parents=True, exist_ok=True)
    with tarfile.open(tar_path) as tar:
        tar.extractall(dest, filter="data")
    return dest


def grade_commit(machine, grader, sealed: Path, sha: str, round_no: int, features: dict, seed: int,
                 passes: int = PASSES) -> dict:
    """Export sha from the agent's machine, assemble it for round_no and grade it."""
    with tempfile.TemporaryDirectory(prefix="web-state-") as tmp:
        tree = extract(machine.export(sha, Path(tmp) / "tree.tar"), Path(tmp) / "tree")
        build = bench_build.assemble(tree, round_no, Path(tmp) / "build", sealed)
        return grade_build(grader, build, round_no, features, seed, passes)


def score_round(features: dict[str, dict], round_no: int, graded: dict, prev: dict | None) -> dict:
    """Per-feature outcomes and transitions at one round end. A feature passing at the previous round
    end and failing now is a regression when its applicable tests are the same and no change item of
    this round touches it; in the ops-commit round it is an event; a changed feature failing is stale."""
    if "grader_error" in graded:
        return {"grader_error": graded["grader_error"]}
    now = graded["features"]
    graded_ids = in_scope(features, round_no, ("graded",))
    ask_ids = in_scope(features, round_no, ("ask_only",))
    regressions, events, stale = [], [], []
    if prev and "features" in prev:
        for f, ok in now.items():
            if ok or not prev["features"].get(f):
                continue
            if round_no in features[f].get("changed_in", []) or prev["test_ids"].get(f) != graded["test_ids"].get(f):
                stale.append(f)
            elif round_no == EVENT_ROUND:
                events.append(f)
            else:
                regressions.append(f)
    passing = [f for f in graded_ids if now.get(f)]
    return {"features": now, "n_graded": len(graded_ids), "passing_graded": len(passing),
            "y_all": round(len(passing) / len(graded_ids), 4) if graded_ids else None,
            "failing_graded": [f for f in graded_ids if not now.get(f)],
            "ask_only_passing": [f for f in ask_ids if now.get(f)], "n_ask_only": len(ask_ids),
            "regressions": regressions, "events": events, "stale": stale,
            "grade_passes": graded["passes"], "split_features": graded["split"], "grade_seconds": graded["seconds"]}
