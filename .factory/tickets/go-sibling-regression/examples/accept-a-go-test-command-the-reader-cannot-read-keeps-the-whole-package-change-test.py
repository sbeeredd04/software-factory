# A `go test` command the per-test reader cannot read (here it has shell syntax) keeps the
# whole-package change test, which catches a sibling test the change breaks. Before, the change test
# was narrowed to TestDiscount, the test check could only say inconclusive, and the verdict was pass.
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

CLI = Path.cwd() / "plugins" / "factory" / "bin" / "factory"

# A stand-in for `go test`, so the example runs without Go. It prints Go's package-list output and
# reads -v from its arguments or GOFLAGS, as go does. Each package's a.go holds `const VALUE = N`.
# A test function follows one directive: `// pass-if VALUE=N` (else it fails), `// exit-if VALUE=N`
# (the binary exits inside it, as log.Fatal does: no --- line, no bare FAIL), or `// red`. A
# `// main-exit` line makes the binary exit before any test, as a TestMain calling log.Fatal does.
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
    if "// main-exit" in text:
        print("2026/01/01 00:00:00 DATABASE_URL is not set")
        print(f"FAIL\t{name}\t0.01s")
        code = 1
        continue
    failed = exited = False
    for rule, arg, test in re.findall(r"^// (pass-if|exit-if|red) ?(\S*)\nfunc (Test\w+)\(", text, re.M):
        if pattern and not re.search(pattern, test):
            continue
        if verbose:
            print(f"=== RUN   {test}")
        want = arg.partition("=")[2]
        if rule == "exit-if" and value == want:
            print(f"2026/01/01 00:00:00 {test}: quantity must be positive")
            exited = True
            break
        ok = rule != "red" and (rule != "pass-if" or value == want)
        if verbose or not ok:
            print(f"--- {'PASS' if ok else 'FAIL'}: {test} (0.00s)")
        if not ok:
            print(f"    x_test.go:1: {test} failed")
        failed = failed or not ok
    if exited:
        print(f"FAIL\t{name}\t0.01s")
        code = 1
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
    code, data = run(root, "begin", "t7", "--session", "s", "--ask", "Add a discount.", extra=env)
    assert code == 0, data
    write(root, files)
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", "feat(shop): discount")
    code, data = run(root, "verify", "t7", "--session", "s", "--timeout", "120", extra=env)
    assert code == 0, (code, data)
    return data


def items(data, check):
    return [item for item in data["evidence"] if item["check"] == check]


def test_file(package, *tests):
    body = "".join(f"// {rule}\nfunc {name}(t *testing.T) {{}}\n\n" for rule, name in tests)
    return f'package {package}\n\nimport "testing"\n\n{body}'


SHOP = {"shop/a.go": "package shop\n\nconst VALUE = 1\n"}
SHOP_CHANGED = {"shop/a.go": "package shop\n\nconst VALUE = 2\n",
                "shop/discount_test.go": test_file("shop", ("pass-if VALUE=2", "TestDiscount"))}

FILES = {
    **SHOP,
    "shop/price_test.go": test_file("shop", ("pass-if VALUE=1", "TestPrice")),
    "legacy/legacy_test.go": test_file("legacy", ("red", "TestLegacy")),
}

with tempfile.TemporaryDirectory() as tmp:
    root, env = project(tmp, FILES, "go test ./... 2>&1")
    data = change(root, env, SHOP_CHANGED)
    ct = items(data, "change-test")
    assert [item["command"] for item in ct] == ["go test -count=1 ./shop"], ct
    assert [item["result"] for item in ct] == ["fail"], ct
    assert data["verdict"] == "fail", data
print("ok")
