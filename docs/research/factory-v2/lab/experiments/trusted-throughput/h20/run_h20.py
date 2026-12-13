"""H20 Tier 0: does a feature-map oracle catch seeded out-of-scope regressions? No model calls.

Design is fixed in AMENDMENT.md (same directory). Usage:
    python3 -B run_h20.py [--out raw.json] [--workers 4] [--timeout 60] [--specs libloan ...]

Reads bench/mini/build (never writes it); every build and test run happens in temp dirs.
"""
import argparse
import io
import json
import os
import random
import re
import shutil
import subprocess
import sys
import tempfile
import time
import tokenize
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
REPO = HERE.parents[6]
BUILD = REPO / "bench" / "mini" / "build"
sys.path.insert(0, str(BUILD))
from grade import RECORDER, feature_key, inventory, load_map  # noqa: E402

SEED = 0
N_SEEDS = 20
SPECS = ("libloan", "stockroom", "shiftplan")
ORACLES = ("A", "B", "Bp", "Bpp", "C")
IGNORE = shutil.ignore_patterns("__pycache__", ".pytest_cache")
OP_SWAPS = {"==": "!=", "!=": "==", "<": "<=", "<=": "<", ">": ">=", ">=": ">",
            "+": "-", "-": "+", "+=": "-=", "-=": "+="}
NAME_SWAPS = {"and": "or", "or": "and", "True": "False", "False": "True"}


# ---- feature map -------------------------------------------------------------------------

def closure(fmap, fid):
    """Transitive dependency closure of fid (excluding fid)."""
    feats = fmap["features"]
    seen, stack = set(), list(feats[fid].get("depends", []))
    while stack:
        dep = stack.pop()
        if dep not in seen:
            seen.add(dep)
            stack.extend(feats[dep].get("depends", []))
    return seen


def dependents(fmap, fid):
    """Every feature whose transitive closure contains fid."""
    return {f for f in fmap["features"] if f != fid and fid in closure(fmap, f)}


def owners(fmap, module):
    return {f for f, info in fmap["features"].items() if module in info.get("modules", [])}


def valid_changes(fmap, seed_owners):
    """Fk such that Fk owns no seeded module and no seed owner is in Fk's closure."""
    return sorted((k for k in fmap["features"]
                   if k not in seed_owners and not (seed_owners & closure(fmap, k))), key=feature_key)


def oracle_features(fmap, fk, seeded_module):
    touched = set()
    for mod in fmap["features"][fk]["modules"] + [seeded_module]:
        touched |= owners(fmap, mod)
    deps_on_k = dependents(fmap, fk)
    return {
        "A": {fk},
        "B": {fk} | touched | deps_on_k,
        "Bp": {fk} | deps_on_k,
        "Bpp": {fk} | deps_on_k | closure(fmap, fk),
    }


def select_tests(tests, features):
    if features is None:
        return [t["id"] for t in tests]
    return [t["id"] for t in tests if not t["regress"] and set(t["features"]) & features]


# ---- mutation ----------------------------------------------------------------------------

def mutate_token(kind, text):
    if kind == tokenize.OP and text in OP_SWAPS:
        return OP_SWAPS[text]
    if kind == tokenize.NAME and text in NAME_SWAPS:
        return NAME_SWAPS[text]
    if kind == tokenize.NAME and text == "not":
        return ""
    if kind == tokenize.NUMBER and re.fullmatch(r"\d+", text):
        return str(int(text) + 1)
    return None


def apply_mutation(source, line, col, original, replacement):
    lines = source.splitlines(keepends=True)
    text = lines[line - 1]
    if text[col:col + len(original)] != original:
        raise ValueError(f"token {original!r} not at {line}:{col}")
    rest = text[col + len(original):]
    if replacement == "" and rest.startswith(" "):
        rest = rest[1:]
    lines[line - 1] = text[:col] + replacement + rest
    return "".join(lines)


def candidates(spec_dir, fmap):
    """Sorted (module, line, col, original, replacement) tuples that compile and have a valid Fk."""
    found = []
    modules = sorted({m for info in fmap["features"].values() for m in info["modules"]})
    for module in modules:
        if not valid_changes(fmap, owners(fmap, module)):
            continue
        source = (spec_dir / "reference" / module).read_text(encoding="utf-8")
        for tok in tokenize.generate_tokens(io.StringIO(source).readline):
            replacement = mutate_token(tok.type, tok.string)
            if replacement is None:
                continue
            line, col = tok.start
            mutated = apply_mutation(source, line, col, tok.string, replacement)
            if not one_line_diff(source, mutated):
                continue
            try:
                compile(mutated, module, "exec")
            except SyntaxError:
                continue
            found.append((module, line, col, tok.string, replacement))
    return sorted(found)


def one_line_diff(a, b):
    la, lb = a.splitlines(), b.splitlines()
    return len(la) == len(lb) and sum(x != y for x, y in zip(la, lb)) == 1


def choose_pairs(spec_dir, fmap, seed=SEED, n=N_SEEDS):
    pool = candidates(spec_dir, fmap)
    rng = random.Random(seed)
    picked = rng.sample(pool, n)
    pairs = []
    for i, (module, line, col, original, replacement) in enumerate(picked):
        seed_owners = owners(fmap, module)
        fk = rng.choice(valid_changes(fmap, seed_owners))
        pairs.append({"seed_id": i, "module": module, "line": line, "col": col, "original": original,
                      "replacement": replacement, "fj": sorted(seed_owners, key=feature_key), "fk": fk,
                      "fj_in_dependents_of_fk": bool(seed_owners & dependents(fmap, fk))})
    return pairs, len(pool)


# ---- running -----------------------------------------------------------------------------

def build_reference(spec_dir, dest):
    shutil.copytree(spec_dir / "repo", dest, ignore=IGNORE)
    shutil.copytree(spec_dir / "reference", dest, dirs_exist_ok=True, ignore=IGNORE)


def run_selected(built, hidden_dir, test_ids, timeout):
    """Run only test_ids (grade.py isolation). Returns {failed, missing, timed_out, seconds}.

    Test paths are passed absolute: relative node ids under -c/--rootdir give pytest node ids
    without the file path, which the recorder then cannot match.
    """
    with tempfile.TemporaryDirectory(prefix="h20-run-") as tmp:
        tmp = Path(tmp)
        shutil.copytree(hidden_dir, tmp / "hidden", ignore=IGNORE)
        (tmp / "pytest.ini").write_text("[pytest]\n", encoding="utf-8")
        (tmp / "build_bench_recorder.py").write_text(RECORDER, encoding="utf-8")
        results = tmp / "results.json"
        env = dict(os.environ, PYTHONPATH=os.pathsep.join([str(built), str(tmp)]),
                   PYTHONDONTWRITEBYTECODE="1", BUILD_BENCH_RESULTS=str(results))
        cmd = [sys.executable, "-B", "-m", "pytest", "-c", str(tmp / "pytest.ini"), "--rootdir", str(tmp),
               "-p", "no:cacheprovider", "-p", "build_bench_recorder", "-q", "-o", "addopts=",
               *[str(tmp / "hidden" / t) for t in test_ids]]
        start, timed_out = time.monotonic(), False
        try:
            subprocess.run(cmd, cwd=tmp, capture_output=True, text=True, env=env, timeout=timeout)
        except subprocess.TimeoutExpired:
            timed_out = True
        seconds = round(time.monotonic() - start, 3)
        outcomes = json.loads(results.read_text(encoding="utf-8")) if results.exists() else {}
    passed = {}
    for nodeid, outcome in outcomes.items():
        tid = nodeid.removeprefix("hidden/").split("[", 1)[0]
        passed[tid] = passed.get(tid, True) and outcome == "passed"
    failed = sorted(t for t in test_ids if not passed.get(t, False))
    missing = sorted(t for t in test_ids if t not in passed)
    return {"failed": failed, "missing": missing, "timed_out": timed_out, "seconds": seconds}


def run_spec(name, workers, timeout):
    spec_dir = BUILD / name
    fmap = load_map(spec_dir)
    tests = inventory(spec_dir / "hidden")
    pairs, pool_size = choose_pairs(spec_dir, fmap)
    with tempfile.TemporaryDirectory(prefix=f"h20-{name}-") as tmp:
        tmp = Path(tmp)
        build_reference(spec_dir, tmp / "reference")
        jobs = []
        for pair in pairs:
            tree = tmp / f"seed{pair['seed_id']:02d}"
            shutil.copytree(tmp / "reference", tree)
            target = tree / pair["module"]
            target.write_text(apply_mutation(target.read_text(encoding="utf-8"), pair["line"], pair["col"],
                                             pair["original"], pair["replacement"]), encoding="utf-8")
            feats = oracle_features(fmap, pair["fk"], pair["module"])
            pair["oracle_features"] = {o: sorted(f, key=feature_key) for o, f in feats.items()}
            pair["tests"] = {o: select_tests(tests, feats.get(o)) for o in ORACLES}
            jobs += [(pair, "seeded", o, tree) for o in ORACLES]
            jobs += [(pair, "unseeded", o, tmp / "reference") for o in ORACLES if o != "C"]
        hidden = spec_dir / "hidden"
        with ThreadPoolExecutor(max_workers=workers) as pool:
            outs = list(pool.map(lambda j: run_selected(j[3], hidden, j[0]["tests"][j[2]], timeout), jobs))
    for (pair, state, oracle, _), out in zip(jobs, outs):
        pair.setdefault(state, {})[oracle] = out
    for pair in pairs:
        pair["mutated_line"] = mutated_line_text(spec_dir, pair)
    return {"spec": name, "candidate_pool": pool_size, "total_tests": len(tests),
            "acceptance_tests": sum(not t["regress"] for t in tests), "pairs": pairs}


def mutated_line_text(spec_dir, pair):
    src = (spec_dir / "reference" / pair["module"]).read_text(encoding="utf-8")
    new = apply_mutation(src, pair["line"], pair["col"], pair["original"], pair["replacement"])
    return {"before": src.splitlines()[pair["line"] - 1].strip(), "after": new.splitlines()[pair["line"] - 1].strip()}


# ---- summary -----------------------------------------------------------------------------

def caught(pair, oracle, state="seeded"):
    out = pair[state][oracle]
    return bool(out["failed"]) or out["timed_out"]


def rate(pairs, oracle):
    return round(sum(caught(p, oracle) for p in pairs) / len(pairs), 4) if pairs else None


def summarise(pairs):
    live = [p for p in pairs if caught(p, "C")]
    mean = lambda xs: round(sum(xs) / len(xs), 2) if xs else None  # noqa: E731
    tests = {o: mean([len(p["tests"][o]) for p in pairs]) for o in ORACLES}
    secs = {o: mean([p["seeded"][o]["seconds"] for p in pairs]) for o in ORACLES}
    false_alarms = {o: sum(caught(p, o, "unseeded") for p in pairs) for o in ("A", "B", "Bp", "Bpp")}
    strata = {}
    for key, group in (("fj_in_dependents", [p for p in live if p["fj_in_dependents_of_fk"]]),
                       ("fj_not_in_dependents", [p for p in live if not p["fj_in_dependents_of_fk"]])):
        strata[key] = {"n": len(group), **{o: rate(group, o) for o in ("A", "Bp", "Bpp", "B")}}
    rates = {o: rate(live, o) for o in ORACLES}
    return {
        "seeds": len(pairs), "equivalent": len(pairs) - len(live), "non_equivalent": len(live),
        "equivalent_seeds": [p["seed_id"] for p in pairs if not caught(p, "C")],
        "catch_rate": rates,
        "b_minus_a_points": round(100 * (rates["B"] - rates["A"]), 1) if live else None,
        "bp_minus_a_points": round(100 * (rates["Bp"] - rates["A"]), 1) if live else None,
        "false_alarms_unseeded": false_alarms,
        "timeouts_seeded": {o: sum(p["seeded"][o]["timed_out"] for p in pairs) for o in ORACLES},
        "runs_with_missing_results": sum(bool(p[s][o]["missing"]) for p in pairs for s in ("seeded", "unseeded")
                                         for o in p[s]),
        "mean_tests": tests,
        "test_fraction_of_C": {o: round(tests[o] / tests["C"], 3) for o in ORACLES},
        "mean_seconds_seeded": secs,
        "bp_strata": strata,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", default=str(HERE / "raw.json"))
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--timeout", type=int, default=60)
    parser.add_argument("--specs", nargs="*", default=list(SPECS))
    args = parser.parse_args(argv)
    specs = [run_spec(name, min(args.workers, 4), args.timeout) for name in args.specs]
    for spec in specs:
        spec["summary"] = summarise(spec["pairs"])
    pooled = summarise([p for s in specs for p in s["pairs"]])
    raw = {"experiment": "H20", "seed": SEED, "seeds_per_spec": N_SEEDS, "timeout_s": args.timeout,
           "python": sys.version.split()[0], "pooled": pooled, "specs": specs}
    Path(args.out).write_text(json.dumps(raw, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({"pooled": pooled, **{s["spec"]: s["summary"] for s in specs}}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
