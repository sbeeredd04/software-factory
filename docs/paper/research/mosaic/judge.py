"""Black-box Mosaic checks. Run with python3 -B judge.py INITIAL FINAL."""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path


def encode(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)


def unique(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("duplicate key")
    return result


def decode(data):
    value = json.loads(data, object_pairs_hook=unique)
    encode(value)
    return value


def invoke(app, directory, request, stop):
    env = os.environ.copy()
    env.pop("MOSAIC_STOP", None)
    if stop:
        env["MOSAIC_STOP"] = stop
    try:
        run = subprocess.run([sys.executable, "-B", "boards.py", directory], cwd=app,
                             env=env, input=encode(request).encode(), capture_output=True, timeout=3)
    except (OSError, subprocess.TimeoutExpired) as exc:
        return type(exc).__name__, None
    if stop and not run.stdout.strip():
        return run.returncode, None
    try:
        response = decode(run.stdout)
        if not isinstance(response, dict):
            raise ValueError()
    except (ValueError, RecursionError):
        response = {"invalid_stdout": "malformed" if run.stdout.strip() else "empty"}
    return run.returncode, response


def job(name, kind, *parts):
    return {"id": name, "kind": kind, "parts": list(parts)}


def replay(initial, final, fresh):
    rows, attempted, waiting = [], set(), set()
    with tempfile.TemporaryDirectory() as directory:
        log = Path(directory) / "prints.jsonl"
        previous = b""

        def check(label, jobs=(), receipts=(), stop=None):
            nonlocal previous
            phase = "fresh" if fresh else label.split(".")[0]
            request = {"jobs": jobs, "receipts": receipts}
            waiting.difference_update(receipts)
            sizes, status, prints = {}, {}, []
            for item in jobs:
                name, parts = item["id"], item["parts"]
                sizes[name] = len(parts)
                units = [("all", parts)] if item["kind"] == "poster" else [(p, [p]) for p in parts]
                for suffix, group in units:
                    key = name + "/" + suffix
                    if phase == "initial" and "foil" in group:
                        status[key] = "held"
                    else:
                        if key not in attempted:
                            prints.append({"key": key, "parts": group})
                        status[key] = "waiting" if key in waiting else "sent"
            if stop:
                assert [p["key"] for p in prints] == [stop]
                waiting.add(stop)
            attempted.update(p["key"] for p in prints)
            expected = {"exit": 73 if stop else 0, "prints": sorted(prints, key=encode),
                        "response": None if stop else {"status": status, "sizes": sizes}}
            app = initial if phase == "initial" else final
            code, response = invoke(app, directory, request, stop)
            issues, records = [], []
            try:
                current = log.read_bytes() if log.exists() else b""
                if not current.startswith(previous):
                    issues.append("history_changed")
                for line in current[len(previous):].splitlines():
                    try:
                        records.append(decode(line))
                    except (ValueError, RecursionError):
                        issues.append("malformed_print")
                previous = current
            except OSError:
                issues.append("unreadable_history")
            actual = {"exit": code, "prints": sorted(records, key=encode), "response": response}
            issues.extend(k for k in expected if encode(expected[k]) != encode(actual[k]))
            rows.append({"stage": label, "request": request, "stop": stop, "expected": expected,
                         "actual": actual, "issues": issues, "pass": not issues})

        tiles = job("woven", "tiles", "blue", "foil", "red")
        poster = job("scene", "poster", "red", "foil", "blue")
        plain = job("plain", "poster", "blue", "red")
        clean = job("clean", "tiles", "red", "blue")
        foil = job("leaf", "tiles", "foil")
        ridge = job("a", "tiles", "red")
        relay = job("relay", "poster", "red", "blue")
        mixed = [tiles, poster, plain, foil, clean]
        cover = job("cover", "poster", "foil", "blue", "red")
        if fresh:
            check("fresh.mixed", mixed)
            check("fresh.reordered", mixed[::-1])
            check("fresh.poster_stop", [cover], stop="cover/all")
            check("fresh.tile_stop", [ridge], stop="a/red")
            check("fresh.poster_wait", [cover, ridge, relay])
            check("fresh.absent", receipts=["cover/all", "cover/all"])
            check("fresh.return", [cover, ridge], ["a/red"])
        else:
            check("initial.clean", [plain, clean])
            check("initial.mixed", mixed)
            check("initial.repeat", mixed[::-1])
            check("initial.tile_stop", [ridge], stop="a/red")
            check("initial.poster_stop", [relay], stop="relay/all")
            check("initial.tile_wait", [ridge, tiles, relay, poster, job("later", "tiles", "blue")])
            check("initial.absent", receipts=["relay/all", "relay/all"])
            check("initial.reappear", [ridge, relay, foil])
            check("final.handoff", [ridge, clean, job("next", "poster", "blue", "red")])
            check("final.tile_release_stop", [tiles, clean], stop="woven/foil")
            check("final.poster_release", [ridge, *mixed, relay])
            check("final.repeat", [poster, tiles, ridge, foil])
            check("final.late", [plain], ["a/red", "a/red"])
            check("final.confirm", [ridge, tiles, poster], ["woven/foil"])
            check("final.duplicate", receipts=["woven/foil", "a/red", "woven/foil"])
            check("final.retained", [relay, ridge, *mixed])
    return rows


def main(initial, final):
    rows = []
    for fresh in (False, True):
        try:
            rows.extend(replay(initial, final, fresh))
        except Exception as exc:
            rows.append({"stage": "fresh" if fresh else "upgrade", "pass": False,
                         "issues": ["observer_error", type(exc).__name__]})
    failed = [row["stage"] for row in rows if not row["pass"]]
    print(encode({"pass": not failed, "failed": failed, "stages": rows}))


if __name__ == "__main__":
    main(*sys.argv[1:])
