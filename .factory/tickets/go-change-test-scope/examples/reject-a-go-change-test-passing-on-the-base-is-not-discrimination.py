# A Go change test that passes on the base is not discrimination, even in a package that holds a
# red test: skipped, where the whole-package run read base exit 1 and failed the change.
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

CLI = Path.cwd() / "plugins" / "factory" / "bin" / "factory"

# A stand-in for `go test`, so the example runs without Go. It prints Go's package-list output:
# `--- FAIL: TestX` lines, then `FAIL\t<pkg>` or `ok  \t<pkg>`. TestLegacy always fails;
# TestNew passes when the package's a.go has VALUE = 2; any other test passes.
STUB = r'''#!PYTHON
import re
import sys
from pathlib import Path

args = sys.argv[2:]
pattern, verbose, pkgs, i = None, False, [], 0
while i < len(args):
    if args[i] == "-run":
        pattern, i = args[i + 1], i + 2
        continue
    if args[i] == "-v":
        verbose = True
    elif not args[i].startswith("-"):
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
    tests = []
    for f in sorted(folder.glob("*_test.go")):
        tests += re.findall(r"^func (Test\w+)\(", f.read_text(), re.M)
    if not tests:
        print(f"?   \t{name}\t[no test files]")
        continue
    src = folder / "a.go"
    value = re.search(r"VALUE = (\d+)", src.read_text()).group(1) if src.exists() else "0"
    ran, failed = 0, False
    for test in tests:
        if pattern and not re.search(pattern, test):
            continue
        ran += 1
        ok = test != "TestLegacy" and (test != "TestNew" or value == "2")
        if verbose:
            print(f"=== RUN   {test}")
        if verbose or not ok:
            print(f"--- {'PASS' if ok else 'FAIL'}: {test} (0.00s)")
        failed = failed or not ok
    if failed:
        print("FAIL")
        print(f"FAIL\t{name}\t0.01s")
        code = 1
    else:
        print(f"ok  \t{name}\t0.01s" + ("" if ran else " [no tests to run]"))
sys.exit(code)
'''
LEGACY = 'package a\n\nimport "testing"\n\nfunc TestLegacy(t *testing.T) { t.Fatal("red before the change") }\n'


def run(root, *args, extra=None):
    env = {k: v for k, v in os.environ.items() if k not in ("CLAUDE_PROJECT_DIR", "FACTORY_UNATTENDED")}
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


def project(tmp):
    """A committed Go module with package a, one test red before any change, and `go test ./...`."""
    bindir = Path(tmp) / "bin"
    bindir.mkdir()
    stub = bindir / "go"
    stub.write_text(STUB.replace("PYTHON", sys.executable, 1))
    stub.chmod(0o755)
    env = {"PATH": f"{bindir}{os.pathsep}{os.environ.get('PATH', '')}"}
    root = Path(tmp) / "proj"
    (root / "a").mkdir(parents=True)
    git(root, "init", "-q", "-b", "main")
    git(root, "config", "user.email", "test@example.com")
    git(root, "config", "user.name", "Test")
    (root / "go.mod").write_text("module example.com/m\n\ngo 1.22\n")
    (root / "a" / "a.go").write_text("package a\n\nconst VALUE = 1\n")
    (root / "a" / "legacy_test.go").write_text(LEGACY)
    for args in (("setup",), ("config", "set-checks", "--test", "go test ./..."), ("setup",)):
        code, data = run(root, *args, extra=env)
        assert code == 0, data
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", "init")
    return root, env


def change(root, env, files):
    """Begin a fast ask, write the files, commit, verify."""
    code, data = run(root, "begin", "t7", "--session", "s", "--ask", "Make VALUE two.", extra=env)
    assert code == 0 and data["lane"] == "fast", data
    for rel, text in files.items():
        (root / rel).write_text(text)
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", "feat(a): value two")
    code, data = run(root, "verify", "t7", "--session", "s", "--timeout", "120", extra=env)
    assert code == 0, (code, data)
    return data


def items(data, check):
    return [item for item in data["evidence"] if item["check"] == check]


OTHER = 'package a\n\nimport "testing"\n\nfunc TestOther(t *testing.T) {}\n'

with tempfile.TemporaryDirectory() as tmp:
    root, env = project(tmp)
    data = change(root, env, {"a/a.go": "package a\n\nconst VALUE = 2\n", "a/other_test.go": OTHER})
    ct = items(data, "change-test")
    assert [item["command"] for item in ct] == ["go test -count=1 -run '^(TestOther)$' ./a"], ct
    assert [item["result"] for item in ct] == ["skipped"], ct
    assert data["verdict"] == "fail", data
print("ok")
