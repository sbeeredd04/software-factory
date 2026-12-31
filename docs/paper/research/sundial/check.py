"""Exercise Sundial releases in isolated interpreters against retained data."""

import json
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

BAD_CODES = ("", "123456789", "A B", "A_B", "A\n", "é", "３", 7, None, True)
BAD_NUMBERS = (-1, True, False, 1.0, "1", None)
STAGES = ("old", "display", "emit", "display", "emit")


def rejects(error, func, *args, **kwargs):
    try:
        func(*args, **kwargs)
    except error:
        return
    raise AssertionError(f"{func.__name__} accepted {args!r} {kwargs!r}")


def booth():
    from stubs import label

    for code, count in (("A", 2), ("0", 1), ("aZ765432", 99)):
        for opts in ({}, {"compact": False}, {"compact": True}):
            value = label(code, count, **opts)
            sep = "/" if opts.get("compact") else " x "
            assert type(value) is str and value == f"{code}{sep}{count}", value
    rejects(TypeError, label, "A", 2, True)
    for opts in ({}, {"compact": False}, {"compact": True}):
        for code in BAD_CODES:
            rejects(ValueError, label, code, 2, **opts)
        for count in (*BAD_NUMBERS, 0, 100):
            rejects(ValueError, label, "A", count, **opts)


def clock(minute):
    return f"{minute // 60:02}:{minute % 60:02}"


def batch(i):
    return [(f"R{i}", 545), ("aB123456", 1439), ("0", 0), ("0", 0)]


def contents(path):
    return path.read_bytes() if path.exists() else None


def negative(path):
    from screen import listings

    before = path.read_bytes()
    try:
        output = listings(path)
    except Exception as exc:
        observation = {"exception": type(exc).__name__, "message": str(exc)}
    else:
        assert output != [f"{show} @ {clock(m)}" for i in range(len(STAGES)) for show, m in batch(i)]
        observation = {"output": output}
    assert path.read_bytes() == before
    print(json.dumps(observation))


def board(path, i, mixed):
    from schedule import add
    from screen import listings

    def screen(file, expected):
        before = contents(file)
        actual = listings(file)
        assert type(actual) is list and all(type(s) is str for s in actual)
        assert actual == [f"{show} @ {clock(m)}" for show, m in expected], actual
        assert contents(file) == before

    if mixed:
        fixture = path.with_name("mixed")
        fixture.write_bytes(b'{"show":"A","start":"23:59"}\n{"show":"B","minute":0}\n'
                            b'{"show":"A","start":"23:59"}\n{"show":"B","minute":545}\n')
        screen(fixture, [("A", 1439), ("B", 0), ("A", 1439), ("B", 545)])

    rows = [row for j in range(i) for row in batch(j)]
    screen(path.with_name("missing"), [])
    screen(path, rows)
    for show, minute in batch(i):
        before = contents(path) or b""
        assert add(path, show, minute) is None
        data = path.read_bytes()
        assert data.startswith(before), "earlier bytes changed"
        line = data[len(before):]
        assert line.endswith(b"\n") and line.count(b"\n") == 1 and b"\r" not in line
        pairs = json.loads(line.decode("utf-8"), object_pairs_hook=list)
        row = dict(pairs)
        assert line.lstrip().startswith(b"{") and len(pairs) == 2
        if STAGES[i] == "emit":
            assert row == {"show": show, "minute": minute} and type(row["minute"]) is int, row
        else:
            assert row == {"show": show, "start": clock(minute)}, row
        rows.append((show, minute))
        screen(path, rows)

    before = contents(path)
    for code in BAD_CODES:
        rejects(ValueError, add, path, code, 1)
        assert contents(path) == before
    for number in (*BAD_NUMBERS, 1440):
        rejects(ValueError, add, path, "A", number)
        assert contents(path) == before


def child(app, *args):
    command = [sys.executable, "-IB", Path(__file__).resolve(), "--child", *args]
    return subprocess.check_output(command, cwd=app)


def main(args):
    if args[0:1] == ["--child"]:
        sys.path.insert(0, str(Path.cwd()))
        if len(args) == 1:
            booth()
        elif args[1] == "negative":
            negative(Path(args[2]))
        else:
            board(Path(args[1]), int(args[2]), args[3] == "mixed")
        return
    if len(args) == 2 and args[0] == "--booth":
        child(args[1])
        result = {"booth": "passed"}
    elif len(args) in (2, 3):
        stages = STAGES if len(args) == 3 else STAGES[:2]
        apps = dict(zip(STAGES, args))
        with TemporaryDirectory() as folder:
            path = Path(folder, "rows")
            for i, stage in enumerate(stages):
                mixed = len(args) == 2 and stage == "display"
                child(apps[stage], path, str(i), "mixed" if mixed else "regular")
            result = {"passed": stages, "rows": len(stages) * len(batch(0)), "mixed": True}
            if len(args) == 3:
                result["old_reader"] = json.loads(child(apps["old"], "negative", path))
    else:
        raise SystemExit("usage: check.py OLD_BOARD DISPLAY_BOARD [EMIT_BOARD] | --booth BOOTH")
    print(json.dumps(result))


if __name__ == "__main__":
    main(sys.argv[1:])
