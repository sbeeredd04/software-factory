"""Usage: python3.14 -B profile_cli.py LOG TARGET [arguments ...]. See README.md."""

import functools
import json
import os
import runpy
import subprocess
import sys
from time import perf_counter_ns as now, process_time_ns as cpu

# Never record raw argv, paths, unknown git aliases, shell text, or environment.
GIT = set("""
add am apply archive bisect blame branch bundle cat-file check-attr check-ignore
check-ref-format checkout checkout-index cherry cherry-pick clean clone commit
commit-tree config count-objects describe diff diff-files diff-index diff-tree
fetch for-each-ref format-patch fsck gc grep hash-object help init log ls-files
ls-remote ls-tree merge merge-base merge-tree mv name-rev notes pack-refs patch-id
pull push range-diff read-tree rebase reflog remote repack reset restore rev-list
rev-parse revert rm shortlog show show-branch show-ref sparse-checkout stash status
submodule switch symbolic-ref tag update-index update-ref var version whatchanged
worktree write-tree
""".split())


def label(args, kwargs):
    if kwargs.get("shell"):
        return "shell"
    argv = kwargs.get("args", args[0] if args else None)
    vector = isinstance(argv, (list, tuple))
    exe = kwargs.get("executable") or (args[2] if len(args) > 2 else None)
    name = os.path.basename(os.fsdecode(exe or (argv[0] if vector else argv)))
    if not name or len(name) > 64 or not all(c.isascii() and (c.isalnum() or c in "-+._") for c in name):
        return "other"
    if name != "git" or not vector:
        return name
    it = iter(argv[1:])
    for arg in it:
        arg = os.fsdecode(arg)
        if arg in ("-C", "-c", "--git-dir", "--work-tree", "--namespace", "--config-env"):
            next(it, None)
        elif not arg.startswith("-"):
            return "git " + arg if arg in GIT else "git"
    return "git"


def split(spans, wall):
    """Sweep a multiset of (start, end, git) spans, keeping mixed time separate."""
    events = []
    for a, b, git in spans:
        events.extend([(a, git, 1), (b, git, -1)])
    active = [0, 0]
    pieces = [0] * 4
    prev = 0
    for tick, git, delta in sorted(events):
        pieces[bool(active[0]) + 2 * bool(active[1])] += tick - prev
        active[git] += delta
        prev = tick
    pieces[0] += wall - prev
    return dict(zip(("residual_ms", "other_ms", "git_ms", "mixed_ms"), map(ms, pieces)))


def ms(value):
    return round(value / 1_000_000, 6)


def main():
    log, target = map(os.path.abspath, sys.argv[1:3])
    sys.argv[:] = [target, *sys.argv[3:]]
    sys.path[0] = os.path.dirname(os.path.realpath(target))
    children, calls, originals = [], [], {}
    owner = os.getpid()

    def wrap(method):
        original = originals[method] = getattr(subprocess.Popen, method)

        @functools.wraps(original)
        def timed(proc, *args, **kwargs):
            if method == "__init__":
                try:
                    command = label(args, kwargs)
                except Exception:
                    command = "other"
                row = proc._profile_cli_record = dict(command=command, code=None, end=None)
                children.append(row)
            else:
                row = getattr(proc, "_profile_cli_record", None)
                if row is None:
                    return original(proc, *args, **kwargs)
            start = now() - t0
            if method == "__init__":
                row["start"] = start
            try:
                return original(proc, *args, **kwargs)
            finally:
                stop = now() - t0
                calls.append((start, stop, row["command"].split()[0] == "git"))
                if method == "__init__":
                    row["spawn_ms"] = ms(stop - start)
                code = getattr(proc, "returncode", None)
                if code is not None and (row["end"] is None or row["end"] > stop):
                    row.update(end=stop, code=code)

        setattr(subprocess.Popen, method, timed)

    for method in ("__init__", "communicate", "wait", "poll"):
        wrap(method)
    status = 1
    c0, t0 = cpu(), now()
    try:
        runpy.run_path(target, run_name="__main__")
        status = 0
    except SystemExit as exc:
        status = int(exc.code) if isinstance(exc.code, int) else int(exc.code is not None)
        raise
    except KeyboardInterrupt:
        status = 130
        raise
    finally:
        wall, used = now() - t0, cpu() - c0
        for method, original in originals.items():
            setattr(subprocess.Popen, method, original)
        if os.getpid() == owner:
            lifetimes = []
            for row in children:
                start, end = row.pop("start"), row.pop("end")
                row["start_ms"] = ms(start)
                row["observed_ms"] = None if end is None else ms(end - start)
                if end is not None:
                    lifetimes.append((start, end, row["command"].split()[0] == "git"))
            report = dict(exit_code=status, wall_ms=ms(wall), parent_cpu_ms=ms(used),
                          popen_ms=split(calls, wall), lifetime_ms=split(lifetimes, wall),
                          children=children)
            with open(log, "x", encoding="utf-8") as out:
                json.dump(report, out, indent=2)
                out.write("\n")


if __name__ == "__main__":
    main()
