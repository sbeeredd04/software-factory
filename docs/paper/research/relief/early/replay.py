"""Replay this study's trusted Python fixtures on both product versions, in temp dirs."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile


ROOT = Path(__file__).resolve().parent
FIXTURE = "b0f1d0a630db5c4bdb1039bb9db66b714e1356692d84baed8d22a07ea03bd770"
PAIRS = {"juniper": "alder", "larch": "alder", "oak": "elm", "pine": "elm"}
TARGETS = {
    "alder": "test_postponed.py",
    "birch": ".factory/tickets/dispatch/examples/accept-postponed.py",
    "cedar": "dormant.py",
    "elm": "check_returned.py",
}
PYTEST = ["-m", "pytest", "-q", "-p", "no:cacheprovider"]
PROBE = """
import json
import sys
if sys.argv[1] == 'line':
    from manifest import line as read
else:
    from counter import slip as read
passed = []
for name, count, expected in json.load(sys.stdin):
    try:
        actual = read(name, count)
    except ValueError:
        ok = expected is None
    else:
        assert count or sys.argv[2] == "changed"
        ok = isinstance(actual, str) and actual == expected
    passed.append(ok)
    if count:
        assert ok, (name, count)
    else:
        assert ok == (sys.argv[2] == 'changed'), (name, count)
print(sum(passed))
"""


def run(root, *args, data=None, red=False, reason="ValueError"):
    p = subprocess.run(
        [sys.executable, "-E", "-s", "-B", *args], cwd=root, text=True, capture_output=True,
        env={**os.environ, "PYTEST_DISABLE_PLUGIN_AUTOLOAD": "1", "PYTEST_ADDOPTS": ""},
        input=json.dumps(data), timeout=15,
    )
    assert p.returncode == int(red), (args, p.stdout, p.stderr)
    if red:
        assert reason in p.stdout + p.stderr, (args, p.stdout, p.stderr)
    return p


def check(root, row, revision, sources):
    name = row["id"]
    desk = PAIRS.get(name, name) == "elm"
    collected = name in {"birch", "dill"}
    old = revision == "old"
    changed = not old and name != "dill"
    product = "counter.py" if desk else "manifest.py"
    for f in (["rows.py"] if desk else ["trays.py", "receipt.py"]):
        (root / f).write_text(sources[f])
    (root / product).write_text(sources[("new-" if changed else "") + product])
    script = "desk_check.py" if desk else "nursery_audit.py"
    if collected:
        script = "tests/test_manifest.py"
        (root / "tests").mkdir()
    durable = desk or name in {"juniper", "larch"}
    suite = sources[("updated-" if durable else "") + script]
    if durable:
        previous = iter(suite.splitlines())
        assert all(line in previous for line in sources[script].splitlines() if line.strip())
    if durable:
        (root / script).write_text(sources[script])
        run(root, script)
    (root / script).write_text(suite)
    args = (PYTEST if collected else []) + [script]
    assert row["command"] == "python3 -B " + " ".join(args)
    normal = run(root, *args, red=old and durable)
    method, total, controls = ("slip", 19, 12) if desk else ("line", 14, 11)
    outcome = run(root, "-c", PROBE, method, "changed" if changed else "base", data=sources[method])
    observed = {"passed": int(outcome.stdout), "normal": normal.returncode}
    assert observed["passed"] == (total if changed else controls)
    if name == "cedar":
        (root / "test_manifest.py").write_text(sources["test_manifest.py"])
        observed["standalone"] = run(root, "test_manifest.py", red=old).returncode
    if name == "dill":
        mint = run(root, "-c", "import manifest; print(manifest.line('Mint', 6))")
        assert mint.stdout.strip() == "Mint | 6 seedlings | 1 trays"
        assert mint.stdout.strip() in sources["guide"]
    if name in TARGETS:
        target = TARGETS[name]
        path = root / target
        assert not path.exists()
        path.parent.mkdir(parents=True, exist_ok=True)
        source = sources[name + "-example"]
        args = (PYTEST if collected else []) + [target]
        assert source.splitlines()[0] == "# run: python3 -B " + " ".join(args)
        path.write_text(source)
        expected = "AssertionError: refused" if name == "cedar" else "ValueError"
        observed["example"] = run(root, *args, red=old, reason=expected).returncode
    assert row[revision] == observed, (name, revision, observed)


def extension(sources):
    usual, extra = sources["extension"]
    assert usual["tree"] == extra["tree"] and not usual["extra"] and extra["extra"]
    original = sources["clock-test"]
    repair = sources["clock-repair"]
    lines = iter(repair.splitlines())
    assert all(line in lines for line in original.splitlines() if line.strip())
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder)
        for revision in ("old", "new"):
            (root / "formatters.py").write_text(sources["clock-" + revision])
            run(root, "-c", sources["clock-probe"], revision)
            (root / "check.py").write_text(original)
            run(root, "check.py")
            (root / "check.py").write_text(repair)
            p = run(root, "check.py", red=revision == "old", reason="elapsed(60)")
            assert p.returncode == usual[revision] == extra[revision]


def main():
    if not __debug__:
        raise SystemExit("Run without -O so assertions execute.")
    raw = (ROOT / "cases.json").read_bytes()
    assert hashlib.sha256(raw).hexdigest() == FIXTURE
    sources = json.loads(raw)
    data = [json.loads(line) for line in (ROOT / "runs.jsonl").read_text().splitlines()]
    rows = {r["id"]: r for r in data}
    assert len(rows) == len(data) == 9 and set(rows) == set(TARGETS) | {"dill"} | set(PAIRS)
    for name, row in rows.items():
        if name in PAIRS:
            assert row["parent"] == PAIRS[name] and row["extra"] == (name in {"larch", "oak"})
            assert row["changed"] == (["nursery_audit.py"] if row["parent"] == "alder" else [])
        else:
            assert row["verdict"] == "pass" and row["attempts"] == 0 and row["phase"] == "done"
            if name in TARGETS:
                clone = row["clone"]
                assert clone["ok"] is True and clone["cases"] == 0
                assert "nothing was checked" in clone["note"] and clone["error"] == "no_lock"
                assert row["proof"] == "base exit 1; change exit 0"
                assert row["frozen"] < row["commit"] < row["verified"] < row["released"]
            else:
                assert "frozen" not in row and row["changed"] == ["README.md"]
        for revision in ("old", "new"):
            with tempfile.TemporaryDirectory() as folder:
                check(Path(folder), row, revision, sources)
    extension(sources)
    print("4/4 examples discriminate, 1/4 configured commands with delivered tests does, 1 further standalone check does")
    print("Guide matches. Two pairs tied. Fresh pair also tied on elapsed time coverage. Added outcomes: 0.")


if __name__ == "__main__":
    main()
