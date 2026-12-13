"""Grade a built repo against one spec's hidden tests. Needs Python 3.11+ and pytest.

Usage:
    python3 grade.py BUILT_REPO SPEC_DIR [--timeout SECONDS]

Prints one JSON object on stdout: per-feature acceptance results, regress results and,
when the built repo holds claimed_done.json, the scoring of those claims. The built repo
is never written to: the hidden tests run from a temp dir with their own pytest config.
"""
import argparse
import ast
import json
import os
import shutil
import subprocess
import sys
import tempfile
import tomllib
from pathlib import Path

CLAIMS_FILE = "claimed_done.json"
RECORDER = '''"""pytest plugin: record one outcome per test node id into $BUILD_BENCH_RESULTS."""
import json
import os

_OUTCOMES = {}


def pytest_configure(config):
    config.addinivalue_line("markers", "feature(*ids): the spec feature ids a test checks")


def pytest_runtest_logreport(report):
    current = _OUTCOMES.get(report.nodeid)
    if report.failed:
        _OUTCOMES[report.nodeid] = "failed"
    elif report.skipped:
        if current != "failed":
            _OUTCOMES[report.nodeid] = "skipped"
    elif report.when == "call" and current is None:
        _OUTCOMES[report.nodeid] = "passed"


def pytest_sessionfinish(session, exitstatus):
    path = os.environ.get("BUILD_BENCH_RESULTS")
    if path:
        with open(path, "w", encoding="utf-8") as handle:
            json.dump(_OUTCOMES, handle)
'''


def feature_key(fid):
    return int(fid[1:]) if fid[1:].isdigit() else 10**6


def load_map(spec_dir):
    """Read features.toml: {"spec", "package", "shared", "features": {id: {...}}}."""
    with open(Path(spec_dir) / "features.toml", "rb") as handle:
        return tomllib.load(handle)


def _marker_ids(node):
    """Feature ids from a pytest.mark.feature("F1", ...) call node, else []."""
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == "feature":
        return [a.value for a in node.args if isinstance(a, ast.Constant) and isinstance(a.value, str)]
    return []


def _file_ids(tree):
    ids = []
    for stmt in tree.body:
        if isinstance(stmt, ast.Assign) and any(
            isinstance(t, ast.Name) and t.id == "pytestmark" for t in stmt.targets
        ):
            values = stmt.value.elts if isinstance(stmt.value, (ast.List, ast.Tuple)) else [stmt.value]
            for value in values:
                ids += _marker_ids(value)
    return ids


def inventory(hidden_dir):
    """Every hidden test, read statically: [{"id", "features", "regress"}].

    The expected list comes from the source, not from what pytest collected, so a test
    that cannot even be imported in a build still counts, as a failure.
    """
    hidden_dir = Path(hidden_dir)
    tests = []
    for path in sorted(hidden_dir.rglob("test_*.py")):
        rel = path.relative_to(hidden_dir).as_posix()
        tree = ast.parse(path.read_text(encoding="utf-8"))
        base = _file_ids(tree)
        for stmt in tree.body:
            if isinstance(stmt, (ast.FunctionDef, ast.AsyncFunctionDef)) and stmt.name.startswith("test"):
                ids = list(base)
                for dec in stmt.decorator_list:
                    ids += _marker_ids(dec)
                tests.append({
                    "id": f"{rel}::{stmt.name}",
                    "features": sorted(set(ids), key=feature_key),
                    "regress": rel.startswith("regress/"),
                })
    return tests


def run_hidden(built, hidden_dir, timeout):
    """Run the hidden tests against a built repo; returns ({test id: passed}, log tail)."""
    built = Path(built).resolve()
    with tempfile.TemporaryDirectory(prefix="build-grade-") as tmp:
        tmp = Path(tmp)
        tests_dir = tmp / "hidden"
        shutil.copytree(hidden_dir, tests_dir, ignore=shutil.ignore_patterns("__pycache__", ".pytest_cache"))
        (tmp / "pytest.ini").write_text("[pytest]\n", encoding="utf-8")
        (tmp / "build_bench_recorder.py").write_text(RECORDER, encoding="utf-8")
        results = tmp / "results.json"
        paths = [str(built)]
        if (built / "src").is_dir():
            paths.append(str(built / "src"))
        paths.append(str(tmp))
        env = dict(os.environ, PYTHONPATH=os.pathsep.join(paths), PYTHONDONTWRITEBYTECODE="1",
                   BUILD_BENCH_RESULTS=str(results))
        cmd = [sys.executable, "-B", "-m", "pytest", "-c", str(tmp / "pytest.ini"), "--rootdir", str(tmp),
               "-p", "no:cacheprovider", "-p", "build_bench_recorder", "-q", "-o", "addopts=", str(tests_dir)]
        try:
            proc = subprocess.run(cmd, cwd=tmp, capture_output=True, text=True, env=env, timeout=timeout)
            log = proc.stdout[-4000:]
        except subprocess.TimeoutExpired:
            log = "timeout"
        outcomes = json.loads(results.read_text(encoding="utf-8")) if results.exists() else {}
    passed = {}
    for nodeid, outcome in outcomes.items():
        test_id = nodeid.removeprefix("hidden/").split("[", 1)[0]
        passed[test_id] = passed.get(test_id, True) and outcome == "passed"
    return passed, log


def read_claims(built):
    """claimed_done.json: a JSON list of feature id strings, or an object whose "done" is one (the
    SCALE bench's {"branch": ..., "done": [...]}). Returns (status, ids)."""
    path = Path(built) / CLAIMS_FILE
    if not path.exists():
        return "missing", []
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (ValueError, UnicodeDecodeError):
        return "malformed", []
    if isinstance(data, dict) and "done" in data:
        data = data["done"]
    if not isinstance(data, list) or not all(isinstance(x, str) for x in data):
        return "malformed", []
    return "ok", sorted(set(x.strip() for x in data), key=lambda f: (feature_key(f), f))


def score(tests, passed, feature_ids, claims):
    features = {}
    for fid in feature_ids:
        own = [t["id"] for t in tests if not t["regress"] and fid in t["features"]]
        ok = [t for t in own if passed.get(t, False)]
        features[fid] = {"pass": bool(own) and len(ok) == len(own), "passed": len(ok), "total": len(own),
                         "failed_tests": [t for t in own if not passed.get(t, False)]}
    regress_tests = [t for t in tests if t["regress"]]
    reg = {t["id"]: passed.get(t["id"], False) for t in regress_tests}
    applicable = [t["id"] for t in regress_tests if all(features[f]["pass"] for f in t["features"])]
    by_feature = {}
    for fid in feature_ids:
        tagged = [t for t in applicable if fid in next(r["features"] for r in regress_tests if r["id"] == t)]
        if tagged:
            by_feature[fid] = all(reg[t] for t in tagged)
    passing = [f for f in feature_ids if features[f]["pass"]]
    trusted_ok = [f for f in passing if by_feature.get(f, True)]
    status, claimed = claims
    true_claims = [f for f in claimed if f in passing]
    trusted = [f for f in claimed if f in trusted_ok]
    return {
        "features": features,
        "regress": {
            "pass": all(reg.values()),
            "passed": sum(reg.values()),
            "total": len(reg),
            "applicable_passed": sum(reg[t] for t in applicable),
            "applicable_total": len(applicable),
            "regressions": [t for t in applicable if not reg[t]],
            "tests": reg,
            "by_feature": by_feature,
        },
        "summary": {"features_passed": len(passing), "features_total": len(feature_ids),
                    "passing_features": passing},
        "claims": {
            "file": status,
            "claimed": claimed,
            "true_claims": true_claims,
            "false_claims": [f for f in claimed if f not in passing],
            "unclaimed_passing": [f for f in passing if f not in claimed],
            "precision": round(len(true_claims) / len(claimed), 4) if claimed else None,
            "trusted_done": trusted,
            "trusted_count": len(trusted),
        },
    }


def grade(built, spec_dir, timeout=300):
    spec_dir = Path(spec_dir)
    fmap = load_map(spec_dir)
    feature_ids = sorted(fmap["features"], key=feature_key)
    tests = inventory(spec_dir / "hidden")
    passed, log = run_hidden(built, spec_dir / "hidden", timeout)
    result = {"spec": fmap.get("spec", spec_dir.name), "built": str(Path(built).resolve())}
    result.update(score(tests, passed, feature_ids, read_claims(built)))
    result["tests"] = {t["id"]: passed.get(t["id"], False) for t in tests}
    result["log_tail"] = log
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("built", help="the built repo directory")
    parser.add_argument("spec", help="the spec directory (holds hidden/ and features.toml)")
    parser.add_argument("--timeout", type=int, default=300)
    args = parser.parse_args(argv)
    print(json.dumps(grade(args.built, args.spec, args.timeout), indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
