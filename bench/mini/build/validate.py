"""Check every build spec grades as designed. Needs Python 3.11+ and pytest.

For each spec directory (one holding features.toml) it checks:
1. map: every hidden test carries at least one feature id; every id is in features.toml and
   in spec.md; every feature has at least one acceptance test; every mapped module exists
   in reference/.
2. smoke: the starter repo's own tests pass, untouched and with reference/ laid over it.
3. skeleton: the untouched starter repo fails every acceptance test.
4. reference: starter repo plus reference/ passes every acceptance and regress test.
5. stubs: for each feature, replacing every function body in its mapped module(s) with
   "return None" (imports intact) fails at least one of that feature's own acceptance
   tests. Raising stubs and deleting the module(s) are run too, for information only.
Run: python3 validate.py [spec ...]. Exits 1 on any failure.
"""
import ast
import os
import re
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from grade import feature_key, inventory, load_map, run_hidden  # noqa: E402

IGNORE = shutil.ignore_patterns("__pycache__", ".pytest_cache")


class _Stub(ast.NodeTransformer):
    def __init__(self, mode):
        self.mode = mode

    def visit_FunctionDef(self, node):
        keep = node.body[:1] if ast.get_docstring(node) is not None else []
        if self.mode == "noop":
            tail = ast.Return(value=None)
        else:
            tail = ast.Raise(exc=ast.Name(id="NotImplementedError", ctx=ast.Load()), cause=None)
        node.body = keep + [tail]
        return node

    visit_AsyncFunctionDef = visit_FunctionDef


def stub_file(path, mode):
    tree = _Stub(mode).visit(ast.parse(path.read_text(encoding="utf-8")))
    path.write_text(ast.unparse(ast.fix_missing_locations(tree)) + "\n", encoding="utf-8")


def build(spec, dest, with_reference):
    shutil.copytree(spec / "repo", dest, ignore=IGNORE)
    if with_reference:
        shutil.copytree(spec / "reference", dest, dirs_exist_ok=True, ignore=IGNORE)


def smoke(work):
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    proc = subprocess.run([sys.executable, "-B", "-m", "pytest", "-p", "no:cacheprovider", "-q"],
                          cwd=work, capture_output=True, text=True, env=env, timeout=300)
    return proc.returncode == 0, proc.stdout[-1500:]


def check_map(spec, fmap, tests):
    problems = []
    ids = set(fmap["features"])
    spec_ids = set(re.findall(r"^#{2,4} (F\d+)\b", (spec / "spec.md").read_text(encoding="utf-8"), re.M))
    if spec_ids != ids:
        problems.append(f"spec.md ids {sorted(spec_ids, key=feature_key)} != features.toml ids")
    for t in tests:
        if not t["features"]:
            problems.append(f"{t['id']}: no feature id")
        for fid in t["features"]:
            if fid not in ids:
                problems.append(f"{t['id']}: unknown feature {fid}")
    for fid, info in fmap["features"].items():
        if not any(fid in t["features"] and not t["regress"] for t in tests):
            problems.append(f"{fid}: no acceptance test")
        if not info.get("modules"):
            problems.append(f"{fid}: no modules mapped")
        for mod in info.get("modules", []) + fmap.get("shared", []):
            if not (spec / "reference" / mod).is_file():
                problems.append(f"{fid}: mapped module {mod} missing from reference/")
        for dep in info.get("depends", []):
            if dep not in ids:
                problems.append(f"{fid}: depends on unknown {dep}")
    return problems


def mutated_run(spec, fid, modules, mode):
    with tempfile.TemporaryDirectory(prefix="build-mut-") as tmp:
        work = Path(tmp) / "work"
        build(spec, work, True)
        for mod in modules:
            target = work / mod
            if mode == "delete":
                target.unlink()
            else:
                stub_file(target, mode)
        passed, _ = run_hidden(work, spec / "hidden", 300)
    return fid, mode, passed


def validate_spec(spec):
    fmap = load_map(spec)
    tests = inventory(spec / "hidden")
    acceptance = [t for t in tests if not t["regress"]]
    regress = [t for t in tests if t["regress"]]
    fids = sorted(fmap["features"], key=feature_key)
    ok = True

    def report(good, label, detail=""):
        nonlocal ok
        ok = ok and good
        print(f"  {'PASS' if good else 'FAIL'} {label}{(': ' + detail) if detail else ''}")

    print(f"{fmap['spec']}: {len(fids)} features, {len(acceptance)} acceptance tests, {len(regress)} regress tests")
    problems = check_map(spec, fmap, tests)
    report(not problems, "map", "; ".join(problems[:8]) if problems else
           f"every test mapped, every feature tested, {sum(len(v['modules']) for v in fmap['features'].values())} module links")

    with tempfile.TemporaryDirectory(prefix="build-val-") as tmp:
        skel, ref = Path(tmp) / "skeleton", Path(tmp) / "reference"
        build(spec, skel, False)
        build(spec, ref, True)
        good, log = smoke(skel)
        report(good, "smoke tests pass on the starter repo", "" if good else log)
        good, log = smoke(ref)
        report(good, "smoke tests pass on the reference build", "" if good else log)
        passed, _ = run_hidden(skel, spec / "hidden", 300)
        leaked = [t["id"] for t in acceptance if passed.get(t["id"], False)]
        report(not leaked, "skeleton fails every acceptance test",
               f"{len(acceptance) - len(leaked)}/{len(acceptance)} fail" + (f", passing: {leaked}" if leaked else ""))
        skel_reg = sum(passed.get(t["id"], False) for t in regress)
        print(f"  info skeleton passes {skel_reg}/{len(regress)} regress tests")
        passed, log = run_hidden(ref, spec / "hidden", 300)
        failing = [t["id"] for t in tests if not passed.get(t["id"], False)]
        report(not failing, "reference passes every acceptance and regress test",
               f"{len(tests) - len(failing)}/{len(tests)} pass" + (f", failing: {failing}\n{log}" if failing else ""))

    jobs = [(fid, fmap["features"][fid]["modules"], mode) for fid in fids for mode in ("noop", "raise", "delete")]
    with ThreadPoolExecutor(max_workers=4) as pool:
        runs = list(pool.map(lambda job: mutated_run(spec, *job), jobs))
    by = {(fid, mode): passed for fid, mode, passed in runs}
    for fid in fids:
        own = [t["id"] for t in acceptance if fid in t["features"]]
        counts = {mode: sum(not by[(fid, mode)].get(t, False) for t in own) for mode in ("noop", "raise", "delete")}
        others = sorted({f for t in acceptance if not by[(fid, "noop")].get(t["id"], False)
                         for f in t["features"]} - {fid}, key=feature_key)
        mods = ", ".join(fmap["features"][fid]["modules"])
        report(counts["noop"] > 0, f"stub {fid} ({mods})",
               f"no-op fails {counts['noop']}/{len(own)} own tests; raise {counts['raise']}/{len(own)}; "
               f"delete {counts['delete']}/{len(own)}; no-op also fails: {', '.join(others) or 'none'}")
    return ok


def main(argv):
    specs = [HERE / name for name in argv] if argv else sorted(
        p for p in HERE.iterdir() if (p / "features.toml").is_file())
    results = [validate_spec(spec) for spec in specs]
    print(f"\n{'ALL SPECS VALID' if all(results) else 'VALIDATION FAILED'} ({sum(results)}/{len(results)} specs)")
    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
