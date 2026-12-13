# A test red on the base behind glued output is not blamed on a change that only unmasks it. Here a
# TestMain swallows its exit code on the base, so the package ends `ok` though TestStale fails, and
# TestStale prints without a newline, so its `--- FAIL` line is glued to that output. The change
# fixes TestMain: the package now fails without a readable test name. Before this, the base block
# read as a clean pass (one --- PASS, no failure seen) and the package was blamed. Now a test that
# started (`=== RUN`) but shows no result line keeps the base from being a clean pass.
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

CLI = Path.cwd() / "plugins" / "factory" / "bin" / "factory"

# A stand-in for `go test`, so the example runs without Go. It prints Go's package-list output and
# reads -v from its arguments or GOFLAGS, as go does. Each package's a.go holds `const VALUE = N`.
# A test function follows one directive: `// pass-if VALUE=N` (else it fails), `// glued-red` (fails
# after printing without a newline, so its --- FAIL line is glued), `// ok` or `// red`. A test file
# line `// main-swallows-if VALUE=N` makes TestMain exit 0 whatever the tests did.
STUB = r'''#!PYTHON
import os
import re
import sys
from pathlib import Path

args = sys.argv[2:]
verbose = any(flag in ("-v", "-v=true") for flag in [*args, *os.environ.get("GOFLAGS", "").split()])
pattern, pkgs, i = None, [], 0
while i < len(args):
    if args[i] == "-run":
        pattern, i = args[i + 1], i + 2
        continue
    if not args[i].startswith("-"):
        pkgs.append(args[i])
    i += 1
module = re.search(r"^module\s+(\S+)", Path("go.mod").read_text(), re.M).group(1)
dirs = []
for pkg in pkgs or ["."]:
    if pkg.endswith("..."):
        dirs += sorted({f.parent for f in Path(pkg[:-3].rstrip("/") or ".").rglob("*.go")})
    else:
        dirs.append(Path(pkg))
code = 0
for folder in dirs:
    rel = folder.as_posix()
    name = module if rel in (".", "") else module + "/" + rel.removeprefix("./")
    files = sorted(folder.glob("*_test.go"))
    if not files:
        print(f"?   \t{name}\t[no test files]")
        continue
    found = re.search(r"VALUE = (\d+)", (folder / "a.go").read_text()) if (folder / "a.go").exists() else None
    value = found.group(1) if found else "0"
    text = "\n".join(f.read_text() for f in files)
    failed = False
    swallow = re.search(r"^// main-swallows-if VALUE=(\d+)$", text, re.M)
    for rule, arg, test in re.findall(r"^// (pass-if|glued-red|red|ok) ?(\S*)\nfunc (Test\w+)\(", text, re.M):
        if pattern and not re.search(pattern, test):
            continue
        if verbose:
            print(f"=== RUN   {test}")
        want = arg.partition("=")[2]
        ok = rule == "ok" or (rule == "pass-if" and value == want)
        if rule == "glued-red":
            print("cache: ", end="")
        if verbose or not ok:
            print(f"--- {'PASS' if ok else 'FAIL'}: {test} (0.00s)")
        if not ok:
            print(f"    x_test.go:1: {test} failed")
        failed = failed or not ok
    if failed and swallow and swallow.group(1) == value:
        print("FAIL")
        print(f"ok  \t{name}\t0.01s")
    elif failed:
        print("FAIL")
        print(f"FAIL\t{name}\t0.01s")
        code = 1
    else:
        if verbose:
            print("PASS")
        print(f"ok  \t{name}\t0.01s")
sys.exit(code)
'''


def run(root, *args, extra=None):
    env = {k: v for k, v in os.environ.items() if k not in ("CLAUDE_PROJECT_DIR", "FACTORY_UNATTENDED", "GOFLAGS")}
    env.update(extra or {})
    proc = subprocess.run([sys.executable, str(CLI), "--project", str(root), *args],
                          capture_output=True, text=True, env=env, cwd=root)
    out = proc.stdout.strip()
    try:
        data = json.loads(out) if out else None
    except ValueError:
        data = {"raw": out}
    return proc.returncode, data


def git(root, *args):
    subprocess.run(["git", *args], cwd=root, capture_output=True, text=True, check=True)


def write(root, files):
    for rel, text in files.items():
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        (root / rel).write_text(text)


def project(tmp, files, command):
    """A committed Go module with the given files and `command` as the configured test."""
    bindir = Path(tmp) / "bin"
    bindir.mkdir()
    stub = bindir / "go"
    stub.write_text(STUB.replace("PYTHON", sys.executable, 1))
    stub.chmod(0o755)
    env = {"PATH": f"{bindir}{os.pathsep}{os.environ.get('PATH', '')}"}
    root = Path(tmp) / "proj"
    root.mkdir()
    git(root, "init", "-q", "-b", "main")
    git(root, "config", "user.email", "test@example.com")
    git(root, "config", "user.name", "Test")
    write(root, {"go.mod": "module example.com/m\n\ngo 1.22\n", **files})
    for args in (("setup",), ("config", "set-checks", "--test", command), ("setup",)):
        code, data = run(root, *args, extra=env)
        assert code == 0, data
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", "init")
    return root, env


def change(root, env, files):
    """Begin an ask, write the files, commit, verify."""
    code, data = run(root, "begin", "t7", "--session", "s", "--ask", "Make VALUE two.", extra=env)
    assert code == 0, data
    write(root, files)
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", "feat(value): two")
    code, data = run(root, "verify", "t7", "--session", "s", "--timeout", "120", extra=env)
    assert code == 0, (code, data)
    return data


def test_file(package, *tests):
    body = "".join(f"// {rule}\nfunc {name}(t *testing.T) {{}}\n\n" for rule, name in tests)
    return f'package {package}\n\nimport "testing"\n\n{body}'


MAIN = "// main-swallows-if VALUE=1\npackage store\n\nimport \"testing\"\n\nfunc TestMain(m *testing.M) {}\n"
FILES = {
    "legacy/a.go": "package legacy\n\nconst VALUE = 1\n",
    "legacy/legacy_test.go": test_file("legacy", ("red", "TestLegacyRounding")),
    "store/a.go": "package store\n\nconst VALUE = 1\n",
    "store/main_test.go": MAIN,
    "store/store_test.go": test_file("store", ("ok", "TestOpen"), ("glued-red", "TestStale")),
    "value/a.go": "package value\n\nconst VALUE = 1\n",
}
CHANGED = {
    "store/a.go": "package store\n\nconst VALUE = 2\n",  # TestMain now returns m.Run()
    "value/a.go": "package value\n\nconst VALUE = 2\n",
    "value/value_test.go": test_file("value", ("pass-if VALUE=2", "TestValue")),
}

with tempfile.TemporaryDirectory() as tmp:
    root, env = project(tmp, FILES, "go test ./...")
    data = change(root, env, CHANGED)
    test = [item for item in data["evidence"] if item["check"] == "test"]
    assert len(test) == 1, data["evidence"]
    assert test[0]["result"] == "inconclusive", test
    assert data["verdict"] == "pass", data
print("ok")
