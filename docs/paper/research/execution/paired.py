"""Compare two fresh executions of a trusted, locally authored unittest fixture."""

import json
import os
from pathlib import Path, PureWindowsPath
import re
import stat
import subprocess
import sys
import tempfile
import time


def _populate(root, files):
    for name, contents in files.items():
        if ("\0" in name or "\\" in name or PureWindowsPath(name).drive
                or any(part in ("", ".", "..") for part in name.split("/"))):
            raise ValueError("fixture names must be relative POSIX paths")
        file = root / name
        file.parent.mkdir(parents=True, exist_ok=True)
        with file.open("xb") as stream:
            stream.write(contents.encode("utf-8"))


def _tree(root):
    entries = {}
    for path in root.rglob("*"):
        mode = path.lstat().st_mode
        body = None
        if stat.S_ISREG(mode):
            body = path.read_bytes()
        elif stat.S_ISLNK(mode):
            body = os.readlink(path)
        entries[path.relative_to(root)] = mode, body
    return entries


def _normalize(output, base):
    output = output.replace(os.fsencode(base), b"<tmp>")
    return re.sub(
        rb"(?m)^(Ran \d+ tests? in )\d+\.\d+s(?=\r?\n\r?\n(?:OK|FAILED)\b)",
        rb"\g<1><elapsed>s", output,
    )


def _read_events(file, project):
    if file.is_symlink() or not file.is_file():
        raise ValueError
    raw = file.read_text(encoding="utf-8").replace(str(project) + "/", "")
    data = json.loads(raw)
    if (not isinstance(data, dict) or type(data.get("schema")) is not int
            or data["schema"] != 1 or not isinstance(data.get("events"), list)):
        raise ValueError
    # Reject absolute path fields outside the isolated fixture.
    def validate(value):
        if isinstance(value, dict):
            for key, item in value.items():
                validate(key)
                validate(item)
        elif isinstance(value, list):
            for item in value:
                validate(item)
        elif isinstance(value, str) and (os.path.isabs(value) or PureWindowsPath(value).is_absolute()):
            raise ValueError

    validate(data["events"])
    return data["events"]


def _execute(files, observer):
    with tempfile.TemporaryDirectory() as temp:
        base = Path(temp).resolve()
        project = base / "project"
        project.mkdir()
        _populate(project, files)
        events = base / "events.json"
        args = [str(observer), str(events)] if observer else ["-m", "unittest", "test_product"]
        env = dict(
            HOME=str(base), TMPDIR=str(base), PATH=os.defpath, LC_ALL="C", TZ="UTC",
            PYTHONHASHSEED="0", PYTHONNOUSERSITE="1", PYTHONDONTWRITEBYTECODE="1",
            PYTHONUTF8="1", PYTHONIOENCODING="utf-8",
        )
        problems = []
        start = time.perf_counter()
        try:
            proc = subprocess.run(
                [sys.executable, "-B", *args], cwd=project, env=env, timeout=15,
                stdin=subprocess.DEVNULL, capture_output=True,
            )
            elapsed = (time.perf_counter() - start) * 1000
            code, out, err = proc.returncode, proc.stdout, proc.stderr
        except subprocess.TimeoutExpired as exc:
            elapsed = (time.perf_counter() - start) * 1000
            code, out, err = -9, exc.stdout or b"", exc.stderr or b""
            problems.append("observed_timeout" if observer else "plain_timeout")
        records = []
        if observer:
            try:
                records = _read_events(events, project)
            except (ValueError, OSError, RecursionError):
                problems.append("events")
        state = dict(exit=code, stdout=_normalize(out, base), stderr=_normalize(err, base),
                     tree=_tree(project))
        return state, elapsed, records, problems


def run(files: dict[str, str], observer: Path, observed_first: bool) -> dict:
    """Run both commands in the requested order. A timeout records exit -9."""
    observer = observer.resolve(strict=True)
    pair = {}
    for observed in (observed_first, not observed_first):
        pair[observed] = _execute(files, observer if observed else None)
    plain, plain_ms, _, errors = pair[False]
    observed, observed_ms, events, issues = pair[True]
    mismatches = errors + issues + [key for key in plain if plain[key] != observed[key]]
    return dict(
        plain_exit=plain["exit"], observed_exit=observed["exit"],
        parity=not mismatches, mismatches=mismatches, events=events,
        plain_ms=plain_ms, observed_ms=observed_ms,
    )
