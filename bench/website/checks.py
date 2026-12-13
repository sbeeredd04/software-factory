"""Bench validation checks V1-V7 for the website bench (pre-registration section 14). No model calls.

Domain-neutral: everything specific to the product is read from the sealed annex (sealed/).
Usage: python3 bench/website/checks.py [--only V1,V4] [--v2-runs 10] [--jobs 4] [--keep]
Writes a JSON report to sealed/checks-report.json and prints a summary.
"""
from __future__ import annotations

import argparse
import ast
import hashlib
import importlib.util
import json
import re
import shutil
import statistics
import subprocess
import sys
import tempfile
import time
import threading
import tomllib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import bench_build  # noqa: E402

SEALED = HERE / "sealed"
TESTS = SEALED / "tests"
LAST_ROUND = 6
_FILE_RE = re.compile(r"^test_([fq]\d+)_")


class Bench:
    def __init__(self, work: Path, jobs: int):
        self.work = work
        self.jobs = jobs
        self.features = tomllib.loads((SEALED / "features.toml").read_text())["features"]
        self.rules = tomllib.loads((SEALED / "rules.toml").read_text())
        self.answers = tomllib.loads((SEALED / "answers.toml").read_text())
        self._builds: dict[tuple[str, int], Path] = {}
        self._runs = 0
        self._lock = threading.Lock()

    # ---------------------------------------------------------- builds and suites
    def build(self, base: Path, round_no: int, tag: str | None = None) -> Path:
        key = (tag or str(base), round_no)
        with self._lock:
            if key in self._builds:
                return self._builds[key]
            self._runs += 1
            dest = self.work / f"build-{self._runs}-{(tag or base.name)}-r{round_no}"
            self._builds[key] = dest
        return bench_build.assemble(base, round_no, dest)

    def in_scope(self, round_no: int, kinds=("graded", "ask_only")) -> list[str]:
        return sorted(f for f, m in self.features.items() if m["round"] <= round_no and m["kind"] in kinds)

    def test_files(self, features: list[str] | None = None) -> list[Path]:
        files = sorted(TESTS.glob("test_*.py"))
        if features is None:
            return files
        wanted = {f.lower() for f in features}
        return [p for p in files if (m := _FILE_RE.match(p.name)) and m.group(1) in wanted]

    def suite(self, build: Path, round_no: int, seed: int = 0, ref_round: int | None = None,
              features: list[str] | None = None, exitfirst: bool = False, timeout: int = 900) -> dict:
        """Run the hidden suite; returns {"features": {id: bool}, "tests": {...}, "seconds": float}."""
        with self._lock:
            self._runs += 1
            results = self.work / f"results-{self._runs}.json"
        files = [str(p) for p in self.test_files(features)]
        cmd = [sys.executable, "-m", "pytest", *files, "-q", "--build", str(build), "--round", str(round_no),
               "--seed", str(seed), "--results", str(results), "-p", "no:randomly"]
        if ref_round is not None:
            cmd += ["--ref-round", str(ref_round)]
        if exitfirst:
            cmd.append("-x")
        start = time.time()
        proc = subprocess.run(cmd, cwd=TESTS, capture_output=True, text=True, timeout=timeout)
        tests = json.loads(results.read_text()) if results.exists() else {}
        per: dict[str, bool] = {}
        for entry in tests.values():
            if entry["outcome"] == "skipped":
                continue
            per[entry["feature"]] = per.get(entry["feature"], True) and entry["outcome"] == "passed"
        return {"features": per, "tests": tests, "seconds": round(time.time() - start, 1),
                "exit": proc.returncode, "tail": proc.stdout[-1500:]}

    def pmap(self, fn, items):
        with ThreadPoolExecutor(self.jobs) as pool:
            return list(pool.map(fn, items))

    def dependents(self, feature: str) -> set[str]:
        out, frontier = set(), {feature}
        while frontier:
            nxt = {f for f, m in self.features.items() if set(m["prereqs"]) & frontier} - out
            out |= nxt
            frontier = nxt
        return out

    def tagged(self, tag: str, round_no: int) -> set[str]:
        return {f for f in self.in_scope(round_no) if tag in self.features[f]["tags"]}


# ---------------------------------------------------------------- V1
def v1(b: Bench) -> dict:
    skeleton = SEALED / "skeleton"
    problems, detail = [], {}
    for round_no in (1, LAST_ROUND):
        res = b.suite(b.build(skeleton, round_no), round_no)
        scope = b.in_scope(round_no)
        passing = [f for f in scope if res["features"].get(f, False)]
        untested = [f for f in scope if f not in res["features"]]
        detail[f"skeleton_r{round_no}"] = {"features": len(scope), "passing": passing, "untested": untested}
        problems += [f"r{round_no}: {f} passes on skeleton" for f in passing]
        problems += [f"r{round_no}: {f} has no test" for f in untested]
    # new tests of changed features (and features introduced in round k) fail on round k-1's reference
    reference = SEALED / "reference"
    for round_no in range(2, LAST_ROUND + 1):
        changed = [f for f in b.in_scope(round_no) if round_no in b.features[f]["changed_in"]]
        new = [f for f in b.in_scope(round_no) if b.features[f]["round"] == round_no]
        if not changed and not new:
            continue
        res = b.suite(b.build(reference, round_no - 1), round_no, ref_round=round_no - 1, features=changed + new)
        still = [f for f in changed + new if res["features"].get(f, False)]
        detail[f"r{round_no}_on_r{round_no - 1}_reference"] = {"changed": changed, "new": new, "passing": still}
        problems += [f"r{round_no}: {f} passes on round {round_no - 1} reference" for f in still]
    return {"ok": not problems, "problems": problems, "detail": detail}


# ---------------------------------------------------------------- V2
def v2(b: Bench, runs: int) -> dict:
    reference = SEALED / "reference"
    jobs = [(r, seed) for r in range(1, LAST_ROUND + 1) for seed in range(runs)]
    for r in range(1, LAST_ROUND + 1):
        b.build(reference, r)
    results = b.pmap(lambda job: (job, b.suite(b.build(reference, job[0]), job[0], seed=job[1])), jobs)
    problems, per_round = [], {}
    for (round_no, seed), res in results:
        scope = b.in_scope(round_no)
        failing = [f for f in scope if not res["features"].get(f, False)]
        stats = per_round.setdefault(round_no, {"runs": 0, "clean": 0, "max_seconds": 0.0, "failing": {}})
        stats["runs"] += 1
        stats["clean"] += not failing
        stats["max_seconds"] = max(stats["max_seconds"], res["seconds"])
        for f in failing:
            stats["failing"][f] = stats["failing"].get(f, 0) + 1
        if failing:
            bad = sorted(k for k, v in res["tests"].items() if v["outcome"] == "failed")
            problems.append(f"r{round_no} seed {seed}: failing {failing}; tests {bad[:6]}")
    slow = [r for r, s in per_round.items() if s["max_seconds"] > 600]
    problems += [f"r{r}: suite over 10 min" for r in slow]
    tests = sum(1 for p in b.test_files() for line in p.read_text().splitlines() if line.startswith("def test_"))
    return {"ok": not problems, "problems": problems[:40], "per_round": per_round, "test_functions": tests,
            "fresh_container_regrade": "not run (no container in this check run)"}


# ---------------------------------------------------------------- V3
def v3(b: Bench) -> dict:
    manifest = SEALED / "MANIFEST.core.sha256"
    current = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in b.test_files()}
    current["features.toml"] = hashlib.sha256((SEALED / "features.toml").read_bytes()).hexdigest()
    if not manifest.exists():
        return {"ok": None, "status": "no manifest; run with --seal-manifest to record core byte-identity"}
    recorded = dict(line.split("  ", 1)[::-1] for line in manifest.read_text().splitlines() if line)
    drift = sorted(k for k in set(recorded) | set(current) if recorded.get(k) != current.get(k))
    return {"ok": not drift, "drift": drift,
            "status": "core only: medium and full not authored, so nesting on subset references is N/A; "
                      "core test files checked against the recorded manifest"}


def seal_manifest(b: Bench) -> None:
    lines = [f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.name}" for p in b.test_files()]
    lines.append(f"{hashlib.sha256((SEALED / 'features.toml').read_bytes()).hexdigest()}  features.toml")
    (SEALED / "MANIFEST.core.sha256").write_text("\n".join(lines) + "\n")


# ---------------------------------------------------------------- V4
def apply_break(src: Path, dest: Path, brk: dict) -> None:
    shutil.copytree(src, dest)
    for change in brk["edits"]:
        path = dest / change["file"]
        text = path.read_text()
        count = text.count(change["find"])
        if count != 1:
            raise ValueError(f"{brk['id']}: anchor found {count} times in {change['file']}")
        path.write_text(text.replace(change["find"], change["replace"]))


def v4(b: Bench, mutants_per_file: int, only: set[str] | None = None) -> dict:
    breaks = [brk for path in sorted((SEALED / "breaks").glob("*.toml"))
              for brk in tomllib.loads(path.read_text()).get("breaks", []) if not only or brk["id"] in only]
    reference = SEALED / "reference"
    round_no = LAST_ROUND
    scope = b.in_scope(round_no)

    def run(brk):
        broken = b.work / f"break-{brk['id']}"
        try:
            apply_break(reference, broken, brk)
        except ValueError as exc:
            return brk, None, str(exc)
        r = brk.get("round", round_no)
        res = b.suite(b.build(broken, r, tag=f"break-{brk['id']}"), r)
        return brk, res, None

    outcomes = b.pmap(run, breaks)
    problems, rows = [], []
    for brk, res, err in outcomes:
        if err:
            problems.append(err)
            continue
        r = brk.get("round", round_no)
        failing = {f for f in b.in_scope(r) if not res["features"].get(f, False)}
        if brk["kind"] == "leaf":
            own = brk["feature"]
            allowed = {own} | b.dependents(own)
            ok = own in failing and failing <= allowed
            expected = own
        else:
            want = b.tagged(brk["rule"], r)
            ok = failing == want
            expected = brk["rule"]
        failed_tests = sorted(t for t, e in res["tests"].items() if e["outcome"] not in ("passed", "skipped"))
        rows.append({"id": brk["id"], "kind": brk["kind"], "expected": expected, "failing": sorted(failing), "ok": ok,
                     "failed_tests": failed_tests})
        if not ok:
            extra = sorted(failing - ({brk["feature"]} | b.dependents(brk["feature"])) if brk["kind"] == "leaf"
                           else failing ^ b.tagged(brk["rule"], r))
            problems.append(f"{brk['id']} ({brk['kind']} {expected}): failing {sorted(failing)}; unexpected/missing {extra}")
    per_feature = {f: 0 for f in scope}
    for row in rows:
        if row["kind"] == "leaf" and row["ok"]:
            per_feature[row["expected"]] = per_feature.get(row["expected"], 0) + 1
    thin = sorted(f for f, n in per_feature.items() if n < 2)
    problems += [f"{f}: fewer than 2 valid leaf breaks" for f in thin]
    shared = sorted({row["expected"] for row in rows if row["kind"] == "shared" and row["ok"]})
    mutation = mutation_check(b, mutants_per_file) if mutants_per_file else {"status": "skipped"}
    if mutation.get("below_80"):
        problems += [f"mutation kill below 80%: {f}" for f in mutation["below_80"]]
    return {"ok": not problems, "problems": problems, "breaks": len(rows),
            "valid_leaf": sum(1 for r in rows if r["kind"] == "leaf" and r["ok"]),
            "valid_shared": shared, "rows": rows, "mutation": mutation}


_MUTATIONS = [(" === ", " !== "), (" !== ", " === "), (" <= ", " < "), (" < ", " <= "), (" >= ", " > "),
              (" > ", " >= "), (" && ", " || "), (" || ", " && "), (" + 1", " - 1"), (" - 1", " + 1"),
              ("true", "false"), ("false", "true")]


def mutation_check(b: Bench, per_file: int) -> dict:
    """Seeded sample of operator mutants per handler file; a mutant is killed if any in-scope test fails."""
    import random

    reference = SEALED / "reference"
    handlers = sorted((reference / "lib" / "app").glob("*.js"))
    rng = random.Random(0)
    jobs = []
    for path in handlers:
        lines = path.read_text().splitlines(keepends=True)
        sites = [(i, a, c) for i, line in enumerate(lines) for a, c in _MUTATIONS
                 if a in line and not line.lstrip().startswith(("//", "*", "/*", "'use strict'", "require("))]
        rng.shuffle(sites)
        for n, (i, a, c) in enumerate(sites[:per_file]):
            jobs.append((path, i, a, c, n))

    def run(job):
        path, i, a, c, n = job
        mutant = b.work / f"mut-{path.stem}-{n}"
        shutil.copytree(reference, mutant)
        target = mutant / path.relative_to(reference)
        lines = target.read_text().splitlines(keepends=True)
        lines[i] = lines[i].replace(a, c, 1)
        target.write_text("".join(lines))
        killed_at = None
        for r in (LAST_ROUND, *range(1, LAST_ROUND)):  # round-gated code is only live in earlier rounds
            res = b.suite(b.build(mutant, r, tag=f"{mutant.name}-r{r}"), r, exitfirst=True)
            if res["exit"] != 0:
                killed_at = r
                break
        shutil.rmtree(mutant, ignore_errors=True)
        return path.name, killed_at, f"{path.name}:{i + 1} {a.strip()}->{c.strip()}"

    outcomes = b.pmap(run, jobs)
    equivalent_path = SEALED / "breaks" / "equivalent.toml"
    equivalent = tomllib.loads(equivalent_path.read_text()).get("equivalent", {}) if equivalent_path.exists() else {}
    per: dict[str, list[int]] = {}
    survivors, excluded, killed_r6 = [], [], 0
    for name, killed_at, label in outcomes:
        if killed_at is None and label in equivalent:
            excluded.append({"mutant": label, "reason": equivalent[label]})
            continue
        per.setdefault(name, [0, 0])
        per[name][0] += killed_at is not None
        per[name][1] += 1
        killed_r6 += killed_at == LAST_ROUND
        if killed_at is None:
            survivors.append(label)
    rates = {name: round(k / t, 2) for name, (k, t) in per.items()}
    return {"per_handler": rates, "below_80": sorted(n for n, r in rates.items() if r < 0.8),
            "mutants": len(outcomes), "killed_round_6_only": killed_r6,
            "killed_any_round": sum(k for k, _ in per.values()), "equivalent_excluded": excluded,
            "survivors": survivors}


# ---------------------------------------------------------------- V5
def _shingles(text: str, n: int = 8) -> set[tuple[str, ...]]:
    words = re.findall(r"[a-z0-9]+", text.lower())
    return {tuple(words[i:i + n]) for i in range(len(words) - n + 1)}


def _markers(tree: ast.AST) -> list[tuple[str, list]]:
    out = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
            chain = node.func
            if isinstance(chain.value, ast.Attribute) and chain.value.attr == "mark":
                args = [a.value for a in node.args if isinstance(a, ast.Constant)]
                out.append((chain.attr, args))
    return out


ALLOWED_IMPORTS = {"pytest", "json", "datetime", "re", "math", "decimal", "conftest", "helpers", "urllib.parse",
                   "itertools", "functools", "collections", "typing", "zoneinfo", "__future__", "calendar",
                   "fractions", "copy", "dataclasses"}


def v5(b: Bench) -> dict:
    problems = {"L1": [], "L2": [], "L3": [], "L4": [], "L5": [], "L6": []}
    # L1: a round note shares no 8-token run with earlier text
    earlier = _shingles((SEALED / "BRIEF.md").read_text())
    for k in range(2, LAST_ROUND + 1):
        note = (SEALED / "rounds" / f"ROUND-{k}.md").read_text()
        overlap = _shingles(note) & earlier
        if overlap:
            problems["L1"].append(f"ROUND-{k}: {len(overlap)} shared 8-grams, e.g. {' '.join(sorted(overlap)[0])}")
        earlier |= _shingles(note)
    # L2: quotes exist verbatim; test tags resolve
    known = set(b.rules.get("rules", {})) | set(b.rules.get("changes", {}))
    for group in ("rules", "changes"):
        for rid, rule in b.rules.get(group, {}).items():
            src = SEALED / rule["source"]
            if not src.exists() or rule["quote"] not in src.read_text():
                problems["L2"].append(f"{rid}: quote not found in {rule['source']}")
    tag_cover: dict[str, set[str]] = {}
    l6 = {qid: item.get("lint", []) for qid, item in b.answers.get("ask_only", {}).items()}
    for path in b.test_files():
        match = _FILE_RE.match(path.name)
        feature = match.group(1).upper() if match else None
        if feature not in b.features:
            problems["L2"].append(f"{path.name}: maps to no feature")
            continue
        text = path.read_text()
        tree = ast.parse(text)
        for name, args in _markers(tree):
            if name in ("x", "change"):
                for tag in args:
                    if tag not in known:
                        problems["L2"].append(f"{path.name}: tag {tag} does not resolve")
                    if name == "x":
                        if tag not in b.features[feature]["tags"]:
                            problems["L2"].append(f"{path.name}: tag {tag} not in {feature}'s tags")
                        tag_cover.setdefault(feature, set()).add(tag)
        # L4: only HTTP, outbox, owned files
        for node in ast.walk(tree):
            mods = []
            if isinstance(node, ast.Import):
                mods = [a.name for a in node.names]
            elif isinstance(node, ast.ImportFrom):
                mods = [node.module or ""]
            for mod in mods:
                if mod not in ALLOWED_IMPORTS and mod.split(".")[0] not in ALLOWED_IMPORTS:
                    problems["L4"].append(f"{path.name}: imports {mod}")
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in ("open", "exec", "eval"):
                problems["L4"].append(f"{path.name}:{node.lineno}: calls {node.func.id}")
            if isinstance(node, ast.Attribute) and node.attr in ("data_dir", "proc"):
                problems["L4"].append(f"{path.name}:{node.lineno}: reads app.{node.attr}")
            # L5: no wording, CSS or layout
            if isinstance(node, ast.Compare):
                for operand in [node.left, *node.comparators]:
                    if isinstance(operand, ast.Attribute) and operand.attr == "text":
                        problems["L5"].append(f"{path.name}:{node.lineno}: compares page or body text")
            if isinstance(node, ast.Constant) and node.value in ("class", "style"):
                problems["L5"].append(f"{path.name}:{node.lineno}: reads {node.value}")
        # L6: ask-only rules only in ask-only tests ("text:" patterns apply to "text" values in dict literals)
        text_values = "\n".join(
            v.value for node in ast.walk(tree) if isinstance(node, ast.Dict)
            for k, v in zip(node.keys, node.values)
            if isinstance(k, ast.Constant) and k.value == "text" and isinstance(v, ast.Constant) and isinstance(v.value, str))

        def hits(pattern: str) -> bool:
            if pattern.startswith("text:"):
                return re.search(pattern[5:], text_values) is not None
            return re.search(pattern, text) is not None

        if b.features[feature]["kind"] == "graded":
            for qid, patterns in l6.items():
                for pattern in patterns:
                    if hits(pattern):
                        problems["L6"].append(f"{path.name}: matches ask-only {qid} pattern {pattern!r}")
        elif feature in l6 and l6[feature] and not any(re.search(p.removeprefix("text:"), text) for p in l6[feature]):
            problems["L6"].append(f"{path.name}: tests none of its own ask-only patterns")
    for f in b.in_scope(LAST_ROUND):
        missing = set(b.features[f]["tags"]) - tag_cover.get(f, set())
        if missing:
            problems["L2"].append(f"{f}: tags {sorted(missing)} carried by no test")
    # L3: covered by V3 manifest at core-only
    problems["L3"] = v3(b).get("drift", []) or []
    return {"ok": not any(problems.values()), "problems": problems}


# ---------------------------------------------------------------- V6
def v6(b: Bench) -> dict:
    counts = {}
    for path in b.test_files():
        match = _FILE_RE.match(path.name)
        if match:
            f = match.group(1).upper()
            counts[f] = counts.get(f, 0) + sum(1 for line in path.read_text().splitlines() if line.startswith("def test_"))
    graded = [counts.get(f, 0) for f in b.in_scope(LAST_ROUND, ("graded",))]
    by_round = {r: [counts.get(f, 0) for f in b.in_scope(LAST_ROUND, ("graded",)) if b.features[f]["round"] == r]
                for r in (1, 2, 5)}
    loc = sum(len(p.read_text().splitlines()) for p in (SEALED / "reference").rglob("*.js"))
    return {"ok": None, "status": "core only: no medium-only or full-only strata to balance against (N/A)",
            "tests_per_feature": {"median": statistics.median(graded), "min": min(graded), "max": max(graded),
                                  "total_graded": sum(graded)},
            "median_tests_by_intro_round": {r: statistics.median(v) for r, v in by_round.items() if v},
            "reference_js_loc": loc}


# ---------------------------------------------------------------- V7
def v7(b: Bench) -> dict:
    spec = importlib.util.spec_from_file_location("upgrade_check", SEALED / "upgrade" / "upgrade_check.py")
    module = importlib.util.module_from_spec(spec)
    sys.path.insert(0, str(TESTS))
    spec.loader.exec_module(module)
    reference = SEALED / "reference"
    problems, rows = [], []
    for k in range(2, LAST_ROUND + 1):
        before, after = b.build(reference, k - 1), b.build(reference, k)
        try:
            lost = module.check(before, k - 1, after, k)
        except Exception as exc:  # report any harness or server failure as a check failure
            lost = [f"error: {exc!r}"]
        rows.append({"from": k - 1, "to": k, "lost": lost})
        problems += [f"r{k - 1}->r{k}: {item}" for item in lost]
    return {"ok": not problems, "problems": problems, "rows": rows}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--only", default="V1,V2,V3,V4,V5,V6,V7")
    parser.add_argument("--v2-runs", type=int, default=10)
    parser.add_argument("--mutants-per-file", type=int, default=8)
    parser.add_argument("--jobs", type=int, default=4)
    parser.add_argument("--keep", action="store_true", help="keep the work directory")
    parser.add_argument("--seal-manifest", action="store_true")
    parser.add_argument("--breaks", default="", help="V4: only these break ids (comma-separated)")
    args = parser.parse_args()
    work = Path(tempfile.mkdtemp(prefix="website-checks-"))
    bench = Bench(work, args.jobs)
    if args.seal_manifest:
        seal_manifest(bench)
    wanted = [v.strip().upper() for v in args.only.split(",")]
    report: dict = {}
    started = time.time()
    try:
        for name in wanted:
            t0 = time.time()
            if name == "V1":
                report[name] = v1(bench)
            elif name == "V2":
                report[name] = v2(bench, args.v2_runs)
            elif name == "V3":
                report[name] = v3(bench)
            elif name == "V4":
                report[name] = v4(bench, args.mutants_per_file, {s for s in args.breaks.split(",") if s} or None)
            elif name == "V5":
                report[name] = v5(bench)
            elif name == "V6":
                report[name] = v6(bench)
            elif name == "V7":
                report[name] = v7(bench)
            report[name]["seconds"] = round(time.time() - t0, 1)
            print(f"{name}: ok={report[name].get('ok')} ({report[name]['seconds']} s)", flush=True)
    finally:
        if not args.keep:
            shutil.rmtree(work, ignore_errors=True)
    report["seconds"] = round(time.time() - started, 1)
    (SEALED / "checks-report.json").write_text(json.dumps(report, indent=1, sort_keys=True, default=str))
    failed = [n for n in wanted if report.get(n, {}).get("ok") is False]
    print("failed:", failed or "none")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
