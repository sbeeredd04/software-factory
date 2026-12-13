# A Go test whose child process reads GOFLAGS is judged like any other test. Before this, the base
# run's pass-listing flag went in GOFLAGS, which every go command a test starts inherits (a test
# that runs `go run` and checks its output sees -v there): the test was red on the base only
# because of the flag, so a real regression in it read "fails on the base too". Now the flag goes
# on the base command line, `go test -v ./...`, where only that go test reads it.
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

CLI = Path.cwd() / "plugins" / "factory" / "bin" / "factory"

# A stand-in for `go test`, so the example runs without Go. It prints Go's package-list output and
# reads -v from its arguments or GOFLAGS, as go does. Each package's a.go holds `const VALUE = N`.
# A test function follows one directive: `// pass-if VALUE=N` (else it fails), `// child-if
# VALUE=N` (as pass-if, and it also fails when GOFLAGS holds -v, as a test comparing a child go
# command's output does), `// ok` or `// red`.
STUB = r'''#!PYTHON
import os
import re
import sys
from pathlib import Path

args = sys.argv[2:]
inherited = [flag for flag in os.environ.get("GOFLAGS", "").split() if flag in ("-v", "-v=true")]
verbose = bool(inherited) or any(flag in ("-v", "-v=true") for flag in args)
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
    for rule, arg, test in re.findall(r"^// (pass-if|child-if|red|ok) ?(\S*)\nfunc (Test\w+)\(", text, re.M):
        if pattern and not re.search(pattern, test):
            continue
        if verbose:
            print(f"=== RUN   {test}")
        want = arg.partition("=")[2]
        ok = rule == "ok" or (rule in ("pass-if", "child-if") and value == want)
        if rule == "child-if" and inherited:
            ok = False
        if verbose or not ok:
            print(f"--- {'PASS' if ok else 'FAIL'}: {test} (0.00s)")
        if not ok:
            print(f"    x_test.go:1: {test} failed")
        failed = failed or not ok
    if failed:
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


FILES = {
    "legacy/a.go": "package legacy\n\nconst VALUE = 1\n",
    "legacy/legacy_test.go": test_file("legacy", ("red", "TestLegacyRounding")),
    "greet/a.go": "package greet\n\nconst VALUE = 1\n",
    "greet/main_test.go": test_file("greet", ("child-if VALUE=1", "TestGreetOutput")),
    "value/a.go": "package value\n\nconst VALUE = 1\n",
}
CHANGED = {
    "greet/a.go": "package greet\n\nconst VALUE = 2\n",  # really breaks TestGreetOutput
    "value/a.go": "package value\n\nconst VALUE = 2\n",
    "value/value_test.go": test_file("value", ("pass-if VALUE=2", "TestValue")),
}

with tempfile.TemporaryDirectory() as tmp:
    root, env = project(tmp, FILES, "go test ./...")
    data = change(root, env, CHANGED)
    test = [item for item in data["evidence"] if item["check"] == "test"]
    assert len(test) == 1, data["evidence"]
    assert test[0]["result"] == "fail", test
    assert "passes on the base, fails on the change: example.com/m/greet::TestGreetOutput" in test[0]["detail"], test
    assert data["verdict"] == "fail", data
print("ok")
