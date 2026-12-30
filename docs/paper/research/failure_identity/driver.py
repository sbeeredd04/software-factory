"""Compare portable verifier kernels on trusted, local fixture projects.

Each arm starts from empty directories. Truth runs use separate trees so caches
and state left by a test cannot affect verification. Red names are observations
from runner summaries only. The supplied expectations stay independent of them.
"""
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
from time import perf_counter_ns


LOCK = """# run: python3 -B -m unittest test_request.py
# at: test_request.py
import unittest
import service


class Request(unittest.TestCase):
    def test_status(self):
        self.assertEqual(service.status(), "ready")
"""
SERVICE = 'def status():\n    return "{}"\n'
EXAMPLES = ".factory/tickets/check/examples"
SESSION = ("--session", "factory-control")


def _elapsed(start):
    return round((perf_counter_ns() - start) / 1_000_000, 3)


def _write(tree, files):
    for name, content in files.items():
        target = tree / name
        target.parent.mkdir(exist_ok=True, parents=True)
        target.write_text(content, encoding="utf-8")


def _stable(text):
    text = re.sub(r"\x1b\[[;\d]*m", "", text)
    text = re.sub(r"(?<![\w.])/(?:[^/\s]+/)*[^/\s]+", "<path>", text)
    text = re.sub(r"\b(?:0x[\da-fA-F]+|[\da-f]{32,64})\b", "<id>", text)
    text = re.sub(r"\b\d{4}-\d\d-\d\dT[\d:.+-]+Z?", "<time>", text)
    return re.sub(r"\b\d+(?:\.\d+)?\s*(?:s|ms|seconds?)\b", "<duration>", text)


def _truth(tree, files, command, env):
    _write(tree, files)
    # Use the project's own command and the same pipe-failure semantics as verify.
    script = "(set -o pipefail) 2>/dev/null && set -o pipefail\n" + command
    test = subprocess.run(["/bin/sh", "-c", script], cwd=tree, env=env, text=True,
                          errors="replace", capture_output=True, timeout=30)
    output = test.stdout + "\n" + test.stderr
    red = []
    for line in output.splitlines():
        # Keep qualified names, including subtest and parameter labels.
        if re.match(r"^(?:FAIL|ERROR): ", line):
            red.append(line.split(": ", 1)[1])
        elif re.match(r"^(?:FAILED|ERROR) \S+\.py\b", line):
            red.append(line.split(" ", 1)[1].split(" - ", 1)[0])
    return {"exit": test.returncode, "red": sorted(_stable(name) for name in red)}


def _evidence(entry):
    check, result, detail = entry["check"], entry["result"], entry["detail"]
    # Drop the runner transcript after the kernel's explanation. It can contain
    # absolute paths, truncated tracebacks, test durations or random data.
    detail = re.split(r"(?<=\)): ", detail, maxsplit=1)[0]
    if result == "pass" and check in ("test", "suite", "lint"):
        detail = "passes when run again" if "passes when run again" in detail else "exit 0"
    return {"check": _stable(check), "result": result, "command": _stable(entry["command"]),
            "detail": _stable(detail)[:400]}


def run(plugin: Path, case: dict) -> dict:
    """Return a JSON-ready observation. Only timing_ms varies with machine speed."""
    start = perf_counter_ns()
    command, whole = case["command"], case.get("whole", True)
    for name in case["files"].keys() | case["change"].keys():
        path = Path(name)
        if (not path.parts or path.is_absolute() or ".." in path.parts
                or any(p.casefold() in (".git", ".factory") for p in path.parts)
                or path.parts[0].casefold() in ("service.py", "test_request.py")):
            raise ValueError("invalid fixture path or collision with the independent request")
    base = {**case["files"], "service.py": SERVICE.format("pending")}
    patch = {**case["change"], "service.py": SERVICE.format("ready")}
    change = {**base, **patch}
    timing, truth = {}, {}
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp).resolve()
        kit, project = root / "kit", root / "project"
        shutil.copytree(plugin, kit, ignore=shutil.ignore_patterns("__pycache__", ".git", "*.pyc"))
        project.mkdir()
        env = dict(HOME=str(root), TMPDIR=str(root),
                   PATH=str(Path(sys.executable).parent) + os.pathsep + os.environ["PATH"],
                   GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1",
                   GIT_ALLOW_PROTOCOL="file", GIT_TERMINAL_PROMPT="0",
                   PYTHONDONTWRITEBYTECODE="1", PYTHONNOUSERSITE="1",
                   PYTEST_DISABLE_PLUGIN_AUTOLOAD="1", PYTHONHASHSEED="0", NO_COLOR="1")

        def git(*args):
            subprocess.run(["git", *args], cwd=project, env=env, capture_output=True,
                           timeout=30, check=True)

        def commit(files, label):
            _write(project, files)
            git("--literal-pathspecs", "add", "--", *sorted(files))
            git("commit", "-qm", label)

        def cli(*args):
            done = subprocess.run([sys.executable, "-B", kit / "bin/factory", *args],
                                  cwd=project, env=env, text=True, capture_output=True, timeout=120)
            payload = json.loads(done.stdout)
            if done.returncode or "error" in payload:
                code = payload.get("error", {}).get("code", "unknown")
                raise RuntimeError(f"factory {args[0]} exited {done.returncode} ({code})")
            return done.returncode, payload

        git("init", "-q", "-b", "main")
        for key, value in (("user.name", "bench"), ("user.email", "bench"),
                           ("commit.gpgsign", "false"), ("core.hooksPath", os.devnull)):
            git("config", "--local", key, value)
        commit(base, "Base project")
        cli("setup", "--portable")
        cli("config", "set-checks", "--test", command)
        cli("setup", "--portable", "--commit")
        cli("begin", "check", *SESSION, "--ask", "Report the service as ready and preserve existing behavior.",
            "--lane", "fast")
        examples = project / EXAMPLES
        _write(examples, {"accept-service.py": LOCK,
                          "NO_REJECT.md": "Constant service status. No input is accepted.\n"})
        cli("freeze", "check", "--before-build")
        commit(patch, "Deliver independent service change")

        for side, files in (("base", base), ("change", change)):
            then = perf_counter_ns()
            truth[side] = _truth(root / side, files, command, env)
            timing[side] = _elapsed(then)
        old, new = set(truth["base"]["red"]), set(truth["change"]["red"])
        truth.update(added=sorted(new - old), removed=sorted(old - new))

        then = perf_counter_ns()
        code, verdict = cli("verify", "check", *SESSION, *(["--whole-suite"] if whole else []))
        timing["verify"] = _elapsed(then)
        _, record = cli("run", "show", "check")
        stored = [item["detail"] for item in record["history"] if item["event"] == "verdict"]
        if (len(stored) != 1 or stored[0]["verdict"] != verdict["verdict"]
                or stored[0]["evidence"] != verdict["evidence"] or record["phase"] != verdict["phase"]):
            raise RuntimeError("verify disagrees with the recorded verdict, evidence or phase")
        if not any(e["check"] == EXAMPLES + "/accept-service.py" and e["result"] == "pass"
                   and e["detail"] == "base exit 1; change exit 0" for e in verdict["evidence"]):
            raise RuntimeError("the independent example did not distinguish the two revisions")
        if (examples / "accept-service.py").read_text(encoding="utf-8") != LOCK or any(
                (project / path).read_bytes() != body.encode() for path, body in change.items()):
            raise RuntimeError("verification left the example or project files changed")
        evidence = [_evidence(e) for e in stored[0]["evidence"]]

    timing["total"] = _elapsed(start)
    return dict(id=case["id"], expected=case["expected"], reason=case["reason"], whole=whole,
                exit=code, verdict=verdict["verdict"], verification=stored[0]["verdict"],
                phase=record["phase"], attempts=record["attempts"], evidence=evidence,
                truth=truth, timing_ms=timing)
