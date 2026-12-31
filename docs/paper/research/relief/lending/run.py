"""Offline lending desk acceptance checks. Run with Python 3.11 or later."""
import argparse
import json
import queue
import sqlite3
import subprocess
import sys
import tempfile
import threading
from contextlib import ExitStack
from itertools import count
from pathlib import Path

WORKER = """
import json, sys
from desk import Desk
d = Desk(sys.argv[1])
print('ready', flush=True)
try:
    for line in sys.stdin:
        result = d.execute(json.loads(line))
        if not isinstance(result, dict):
            raise TypeError('execute must return a dict')
        print(json.dumps(result, allow_nan=False), flush=True)
finally:
    d.close()
"""
CASES = []


def check(condition, detail):
    if not condition:
        raise AssertionError(detail)


def equal(actual, expected, label):
    def canonical(x):
        return json.dumps(x, sort_keys=True, allow_nan=False)
    check(canonical(actual) == canonical(expected),
          f"{label} expected {expected!r}, got {actual!r}")


def expect(result, error=None, **fields):
    check(isinstance(result, dict), f"Not a result object: {result!r}")
    fields["ok"] = error is None
    if error is not None:
        fields["error"] = error
    for name, expected in fields.items():
        check(name in result, f"Missing {name} in {result!r}")
        equal(result[name], expected, f"{name} in {result!r}")
    return result


class Worker:
    def __init__(self, app, db, stack):
        self.out = queue.Queue()
        self.err = stack.enter_context(tempfile.TemporaryFile())
        self.p = stack.enter_context(subprocess.Popen(
            [sys.executable, "-E", "-B", "-S", "-u", "-c", WORKER, str(db)],
            cwd=app, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            stderr=self.err, text=True, encoding="utf-8"))
        stack.callback(self.stop)
        threading.Thread(target=self.pump, daemon=True).start()
        equal(self.line(), "ready", "API startup")

    def pump(self):
        for line in self.p.stdout:
            self.out.put(line)
        self.out.put(None)

    def failure(self):
        self.err.seek(0)
        return self.err.read().decode(errors="replace")[-550:]

    def line(self):
        try:
            line = self.out.get(timeout=12)
        except queue.Empty:
            raise TimeoutError("Desk did not respond in 12 seconds")
        check(line is not None, self.failure() if line is None else "")
        return line.strip()

    def send(self, cmd):
        self.p.stdin.write(json.dumps(cmd) + "\n")
        self.p.stdin.flush()

    def read(self):
        return json.loads(self.line())

    def stop(self):
        if self.p.poll() is None:
            self.p.kill()
        self.p.wait()

    def close(self):
        self.p.stdin.close()
        if self.p.wait(timeout=12):
            raise RuntimeError(self.failure())


class Trial:
    def __init__(self, args, db, stack, original=False):
        self.args, self.db, self.stack = args, db, stack
        self.keys = count()
        self.stage = 1 if original else args.stage
        self.w = self.worker(args.original if original else args.application)

    def worker(self, root=None):
        return Worker(root or self.args.application, self.db, self.stack)

    def restart(self):
        self.w.close()
        self.stage = self.args.stage
        self.w = self.worker()

    def raw(self, cmd):
        self.w.send(cmd)
        return self.w.read()

    def call(self, op, member=None, item=None, *, error=None, due=None, **fields):
        if member is not None:
            fields["member"] = member
        if item is not None:
            fields["item"] = item
        if op != "status" and "key" not in fields:
            fields["key"] = f"auto{next(self.keys)}"
        cmd = dict(op=op, **fields)
        try:
            result = self.raw(cmd)
            return expect(result, error, **({} if due is None else {"due": due}))
        except Exception as exc:
            raise AssertionError(f"{cmd!r} -> {exc}") from exc

    def setup(self, people="abc", copies=1, items="x"):
        for m in people:
            self.call("member", m)
        for i in items:
            self.call("stock", item=i, count=copies)

    def state(self, available, queue=(), loans=(), day=0, item="x", retired=0):
        fields = dict(day=day, available=available, queue=list(queue),
                      loans=[{"member": m, "due": d} for m, d in sorted(loans)])
        if self.stage == 2:
            fields["retired"] = retired
        return expect(self.call("status", item=item), **fields)

    def cli(self, *cmds):
        p = subprocess.run(
            [sys.executable, "-E", "-B", "-S", "-m", "desk", str(self.db)],
            cwd=self.args.application, capture_output=True, timeout=12, text=True,
            input="".join(json.dumps(c) + "\n" for c in cmds))
        check(p.returncode == 0, f"CLI exit {p.returncode}: {p.stderr[-550:]}")
        lines = p.stdout.splitlines()
        equal(len(lines), len(cmds), "CLI output line count")
        return [json.loads(line) for line in lines]


def case(name, stage=1, *, migration=False):
    def register(fn):
        CASES.append((name, stage, migration, fn))
        return fn
    return register


@case("initial_inventory")
def initial(t):
    t.setup(["Reader 1", "α"], 3, ["Tool #123"])
    t.state(3, item="Tool #123")


@case("known_identifiers")
def exists(t):
    t.setup("a")
    t.call("member", "a", error="exists")
    t.call("stock", item="x", count=8, error="exists")
    t.state(1)


@case("unknown_identifiers")
def unknown(t):
    t.setup()
    for op in ("borrow", "renew", "return", "join", "leave"):
        t.call(op, "a", "z", error="unknown")
        t.call(op, "z", "x", error="unknown")
    t.call("status", item="z", error="unknown")


@case("invalid_shape_and_ids")
def invalid(t):
    for cmd in [{}, {"op": "nonsense", "key": "bad"}, {"op": "member", "member": "a"},
                {"op": "status"}, {"op": "borrow", "key": "missing"}]:
        expect(t.raw(cmd), "invalid")
    for value in (False, 1, "", [], {}):
        t.call("member", value, error="invalid")
        t.call("stock", item=value, count=1, error="invalid")


for operation in ("stock", "advance", "retire", "restore"):
    @case("invalid_" + operation, 2 if operation in ("retire", "restore") else 1)
    def numbers(t, op=operation):
        t.setup()
        for n in (True, False, 0, -1, 2.5, "1", None):
            fields = {"days": n} if op == "advance" else dict(
                item="new" if op == "stock" else "x", count=n)
            t.call(op, error="invalid", **fields)
        t.state(1)


@case("loan_order_and_time")
def loan(t):
    t.setup(copies=3)
    t.call("borrow", "c", "x", due=7)
    t.call("advance", days=4)
    t.call("borrow", "a", "x", due=11)
    t.state(1, loans=[("c", 7), ("a", 11)], day=4)


@case("loan_quota_and_release")
def quota(t):
    t.setup(items="xyz", copies=2)
    t.call("borrow", "a", "x")
    t.call("borrow", "a", "x", error="duplicate")
    t.call("borrow", "a", "y")
    t.call("borrow", "a", "z", error="limit")
    t.call("return", "a", "x")
    t.call("borrow", "a", "z", due=7)
    t.state(2)


@case("unavailable_and_missing_loans")
def missing(t):
    t.setup()
    t.call("borrow", "b", "x")
    t.call("borrow", "a", "x", error="unavailable")
    for op in ("renew", "return"):
        t.call(op, "a", "x", error="not_borrowed")
    t.state(0, loans=[("b", 7)])


@case("due_day_boundary")
def due(t):
    t.setup(items="xy")
    t.call("borrow", "a", "x")
    t.call("advance", days=7)
    t.call("borrow", "a", "y", due=14)
    t.call("renew", "a", "x", due=14)


@case("overdue_and_retention")
def overdue(t):
    t.setup(items="xy")
    t.call("borrow", "a", "x")
    t.call("join", "b", "x")
    t.call("advance", days=300)
    t.call("borrow", "a", "y", error="overdue")
    t.state(0, "b", [("a", 7)], day=300)
    t.call("return", "a", "x")
    t.call("borrow", "a", "y", due=307)


@case("overdue_renewal")
def late(t):
    t.setup()
    t.call("borrow", "a", "x")
    t.call("advance", days=8)
    t.call("renew", "a", "x", error="overdue")
    t.state(0, loans=[("a", 7)], day=8)


@case("renewal_once_per_loan")
def renewal(t):
    t.setup()
    t.call("borrow", "a", "x")
    t.call("advance", days=3)
    t.call("renew", "a", "x", due=14)
    t.restart()
    t.call("renew", "a", "x", error="renewed")
    t.call("return", "a", "x")
    t.call("borrow", "a", "x", due=10)
    t.call("renew", "a", "x", due=17)


@case("queue_blocks_renewal_even_with_spares")
def reserved(t):
    t.setup(copies=2)
    t.call("borrow", "a", "x")
    t.call("join", "c", "x")
    t.call("renew", "a", "x", error="reserved")
    t.call("leave", "c", "x")
    t.call("renew", "a", "x", due=14)


@case("queue_membership")
def membership(t):
    t.setup()
    t.call("borrow", "a", "x")
    t.call("join", "a", "x", error="duplicate")
    t.call("join", "b", "x")
    t.call("join", "b", "x", error="duplicate")
    t.call("leave", "c", "x", error="not_queued")
    t.call("join", "c", "x")
    t.call("leave", "b", "x")
    t.call("join", "b", "x")
    t.state(0, "cb", [("a", 7)])


@case("fifo_multicopy_out_of_order")
def fifo(t):
    t.setup("abcd", 2)
    for m in "cab":
        t.call("join", m, "x")
    t.state(2, "cab")
    t.call("borrow", "b", "x", error="reserved")
    t.call("borrow", "d", "x", error="reserved")
    t.call("borrow", "a", "x", due=7)
    t.state(1, "cb", [("a", 7)])
    t.call("borrow", "b", "x", error="reserved")
    t.call("borrow", "c", "x")
    t.call("borrow", "b", "x", error="unavailable")
    t.call("return", "a", "x")
    t.call("borrow", "b", "x")
    t.state(0, loans=[("b", 7), ("c", 7)])


@case("spare_copy_and_withdrawal")
def spares(t):
    t.setup(copies=2)
    t.call("join", "b", "x")
    t.call("borrow", "c", "x")
    t.call("borrow", "a", "x", error="reserved")
    t.call("leave", "b", "x")
    t.call("borrow", "a", "x")
    t.state(0, loans=[("a", 7), ("c", 7)])


@case("failed_checkout_keeps_place")
def retained(t):
    t.setup(items="xyz")
    for item in "yz":
        t.call("borrow", "b", item)
    for m in "ba":
        t.call("join", m, "x")
    t.call("borrow", "b", "x", error="limit")
    t.state(1, "ba")
    t.call("return", "b", "z")
    t.call("borrow", "b", "x")
    t.state(0, "a", [("b", 7)])


@case("persistence_sqlite")
def reopen(t):
    t.setup(copies=2)
    t.call("advance", days=42)
    t.call("borrow", "a", "x")
    t.call("join", "c", "x")
    t.call("join", "b", "x")
    t.restart()
    check(t.db.is_file(), "No database file")
    with sqlite3.connect(t.db) as con:
        check(con.execute("SELECT 1 FROM sqlite_master WHERE type='table'").fetchone(),
              "Database is empty")
        equal(con.execute("PRAGMA integrity_check").fetchall(), [("ok",)], "integrity")
    con.close()
    t.state(1, "cb", [("a", 49)], day=42)
    t.call("borrow", "c", "x", due=49)


@case("replay_success_after_return")
def success(t):
    t.setup()
    cmd = dict(member="b", op="borrow", key="loan", item="x")
    result = expect(t.raw(cmd), due=7)
    t.call("return", "b", "x")
    t.call("advance", days=12)
    t.restart()
    equal(t.raw(dict(reversed(list(cmd.items())))), result, "reordered replay")
    t.state(1, day=12)


@case("replay_business_failure")
def failed(t):
    t.setup()
    t.call("borrow", "b", "x")
    cmd = dict(op="borrow", member="a", item="x", key="attempt")
    result = expect(t.raw(cmd), "unavailable")
    t.call("return", "b", "x")
    t.restart()
    equal(t.raw(cmd), result, "replay after stock released")
    t.state(1)
    t.call("borrow", "a", "x", due=7)


@case("invalid_replay_and_boolean_conflict")
def typed(t):
    t.setup()
    cmd = dict(op="advance", days=True, key="bad-day")
    result = expect(t.raw(cmd), "invalid")
    t.restart()
    expect(t.raw(dict(cmd, days=1)), "key_conflict")
    equal(t.raw(cmd), result, "invalid replay")
    t.state(1)


@case("global_conflict_ownership")
def conflict(t):
    t.setup()
    result = t.call("advance", days=2, key="shift")
    t.restart()
    t.call("advance", days=3, key="shift", error="key_conflict")
    t.call("member", "d", key="shift", error="key_conflict")
    equal(t.call("advance", days=2, key="shift"), result, "conflict overwrote success")
    t.state(1, day=2)


@case("non_loan_operations_replay")
def others(t):
    t.setup()
    for op in ["join", "leave", "borrow", "renew", "return"]:
        original = t.call(op, "c", "x", key=op)
        equal(t.call(op, "c", "x", key=op), original, op)
    t.state(1)


@case("cli_creates_and_reopens")
def cli_only(t):
    t.w.close()
    t.db = t.db.with_name("new.sqlite")
    cmd = dict(op="stock", item="x", count=2, key="initial")
    member, stocked, loan = t.cli(
        dict(op="member", member="a", key="new"), cmd,
        dict(op="borrow", member="a", item="x", key="borrowed"))
    expect(member)
    expect(stocked)
    expect(loan, due=7)
    repeated, status = t.cli(cmd, dict(op="status", item="x"))
    equal(repeated, stocked, "replay across CLI processes")
    expect(status, day=0, available=1, queue=[], loans=[dict(member="a", due=7)])
    t.w = t.worker()


@case("replay_join_after_withdrawal")
def join_replay(t):
    t.setup()
    joined = t.call("join", "b", "x", key="first")
    t.call("leave", "b", "x")
    t.call("join", "a", "x")
    t.restart()
    equal(t.call("join", "b", "x", key="first"), joined, "replayed join")
    t.state(1, "a")


@case("front_withdrawal_reassigns_reservation")
def front(t):
    t.setup()
    t.call("join", "c", "x")
    t.call("join", "b", "x")
    t.call("leave", "c", "x")
    t.call("borrow", "a", "x", error="reserved")
    t.call("borrow", "b", "x")
    t.state(0, loans=[("b", 7)])


@case("cli_roundtrip")
def cli(t):
    t.setup()
    cmds = [
        dict(op="borrow", key="cli", item="x", member="b"),
        dict(op="return", key="r", member="a", item="x"),
        dict(op="status", item="x"),
    ]
    t.w.close()
    loan, failure, status = t.cli(*cmds)
    expect(loan, due=7)
    expect(failure, "not_borrowed")
    expect(status, day=0, available=0, queue=[], loans=[dict(member="b", due=7)])
    t.w = t.worker()
    equal(t.raw(cmds[0]), loan, "API replay of CLI")
    t.state(0, loans=[("b", 7)])


def race(t, other, left, right):
    t.w.send(left)
    other.send(right)
    return t.w.read(), other.read()


@case("two_workers_last_copy")
def last(t):
    t.setup()
    other = t.worker()
    for i in range(6):
        cmds = [dict(op="borrow", item="x", member=m, key=f"rush-{m}-{i}") for m in "ac"]
        results = race(t, other, *cmds)
        winners = [j for j, res in enumerate(results) if res.get("ok") is True]
        equal(len(winners), 1, str(results))
        j = winners[0]
        expect(results[j], due=7)
        expect(results[1-j], "unavailable")
        m = cmds[j]["member"]
        t.state(0, loans=[(m, 7)])
        t.call("return", m, "x")
        for cmd, res in zip(cmds, results):
            equal(t.raw(cmd), res, "raced replay")
    other.close()
    t.state(1)


@case("two_workers_no_lost_loans")
def both(t):
    t.setup(copies=2)
    other = t.worker()
    for i in range(5):
        cmds = [dict(op="borrow", item="x", member=m, key=f"loan-{m}-{i}") for m in "ab"]
        for result in race(t, other, *cmds):
            expect(result, due=7)
        t.state(0, loans=[("a", 7), ("b", 7)])
        for m in "ab":
            t.call("return", m, "x")
    other.close()


@case("two_workers_same_key")
def same(t):
    t.setup()
    other = t.worker()
    for i in range(8):
        cmd = dict(op="advance", days=2, key=f"time-{i}")
        a, b = race(t, other, cmd, cmd)
        expect(a)
        equal(b, a, "same key")
    other.close()
    t.restart()
    t.state(1, day=16)


@case("two_workers_conflicting_key")
def different(t):
    t.setup()
    other = t.worker()
    day = 0
    for i in range(6):
        cmds = [dict(op="advance", days=n, key=f"c-{i}") for n in (1, 4)]
        a, b = race(t, other, *cmds)
        winner = 0 if a.get("ok") is True else 1
        expect((a,b)[winner])
        expect((a,b)[1-winner], "key_conflict")
        day += cmds[winner]["days"]
        t.state(1, day=day)
    other.close()


@case("maintenance_unknown", 2)
def unknown_maintenance(t):
    for op in ("retire", "restore"):
        t.call(op, item="absent", count=1, error="unknown")


@case("maintenance_boundaries_and_isolation", 2)
def boundaries(t):
    t.setup(copies=3, items="xy")
    t.call("borrow", "b", "x")
    t.call("retire", item="x", count=3, error="in_use")
    t.state(2, loans=[("b",7)])
    t.call("retire", item="x", count=2)
    t.call("retire", item="x", count=1, error="in_use")
    t.call("restore", item="x", count=3, error="not_retired")
    t.state(0, loans=[("b",7)], retired=2)
    t.state(3, item="y")
    t.call("return", "b", "x")
    t.call("restore", item="x", count=1)
    t.state(2, retired=1)
    t.call("restore", item="x", count=1)
    t.state(3)


@case("maintenance_fifo_after_restart", 2)
def offline(t):
    t.setup(copies=2)
    for m in "ca":
        t.call("join", m, "x")
    t.call("retire", item="x", count=2)
    t.restart()
    t.state(0, "ca", retired=2)
    t.call("borrow", "c", "x", error="unavailable")
    t.call("restore", item="x", count=1)
    t.call("borrow", "a", "x", error="reserved")
    t.call("borrow", "b", "x", error="reserved")
    t.call("borrow", "c", "x")
    t.state(0, "a", [("c", 7)], retired=1)
    t.call("restore", item="x", count=1)
    t.call("borrow", "a", "x")
    t.state(0, loans=[("a",7), ("c",7)])


@case("maintenance_idempotency", 2)
def replay(t):
    t.setup(copies=3)
    cmds = [dict(op=op, item="x", count=n, key=f"fix{i}") for i, (op, n)
            in enumerate([("restore",1), ("retire",2), ("retire",2), ("restore",1)])]
    results = [expect(t.raw(cmd), error) for cmd, error in
               zip(cmds, ["not_retired", None, "in_use", None])]
    t.restart()
    for cmd, expected in zip(cmds, results):
        equal(t.raw(cmd), expected, cmd)
    expect(t.raw(dict(cmds[1], count=1)), "key_conflict")
    t.state(2, retired=1)


@case("maintenance_cli", 2)
def cli2(t):
    t.setup(copies=2)
    t.w.close()
    r, s, back = t.cli(dict(op="retire", item="x", count=2, key="m1"),
                       dict(op="status", item="x"),
                       dict(op="restore", item="x", count=1, key="m2"))
    expect(r)
    expect(s, available=0, retired=2)
    expect(back)
    t.w = t.worker()
    t.state(1, retired=1)


@case("maintenance_concurrent_checkout", 2)
def repair_race(t):
    t.setup()
    other = t.worker()
    a, b = race(t, other, dict(op="retire", key="r", item="x", count=1),
                dict(op="borrow", key="b", item="x", member="b"))
    other.close()
    if a.get("ok") is True:
        expect(b, "unavailable")
        t.state(0, retired=1)
    else:
        expect(a, "in_use")
        expect(b, due=7)
        t.state(0, loans=[("b",7)])


@case("migration_loans_and_queue", 2, migration=True)
def upgrade(t):
    t.setup(copies=2, items="xy")
    t.call("advance", days=4)
    t.call("borrow", "a", "x")
    t.call("renew", "a", "x", due=18)
    t.call("join", "c", "x")
    t.call("join", "b", "x")
    t.restart()
    t.state(1, "cb", [("a",18)], day=4)
    t.state(2, item="y", day=4)
    t.call("retire", item="x", count=1)
    t.restart()
    t.state(0, "cb", [("a",18)], day=4, retired=1)
    t.call("restore", item="x", count=1)
    t.call("borrow", "c", "x", due=11)
    t.call("leave", "b", "x")
    t.call("renew", "a", "x", error="renewed")


@case("migration_idempotency", 2, migration=True)
def records(t):
    t.setup()
    cmd = dict(op="borrow", member="a", item="x", key="legacy")
    ok = expect(t.raw(cmd), due=7)
    err_cmd = dict(cmd, member="b", key="legacy-err")
    error = expect(t.raw(err_cmd), "unavailable")
    t.call("return", "a", "x")
    t.call("advance", days=6)
    t.restart()
    equal(t.raw(cmd), ok, "legacy success")
    equal(t.raw(err_cmd), error, "legacy failure")
    t.call("retire", item="x", count=1, key="legacy", error="key_conflict")
    t.state(1, day=6)


def diagnostics(app):
    def listed(*patterns):
        return sorted({p.relative_to(app).as_posix() for pattern in patterns
                       for p in app.glob(pattern) if p.is_file()})
    return dict(readme=listed("README*", "readme*"),
                test_files=listed("test*.py", "*_test.py", "tests/**/*.py",
                                  "desk/test*.py", "desk/tests/**/*.py"),
                note="File presence only. Review content, handoff and test execution separately.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("application", type=Path)
    parser.add_argument("--stage", type=int, choices=[1, 2], required=True)
    parser.add_argument("--original", type=Path, help="Stage 1 checkout for migration tests")
    args = parser.parse_args()
    args.application = args.application.resolve(strict=True)
    if args.original:
        args.original = args.original.resolve(strict=True)
    report = []
    for name, stage, migration, fn in CASES:
        if stage > args.stage:
            continue
        result = dict(name=name, stage=stage, status="pass")
        report.append(result)
        if migration and args.original is None:
            result.update(status="skip", reason="--original omitted")
            continue
        try:
            with tempfile.TemporaryDirectory() as tmp, ExitStack() as stack:
                trial = Trial(args, Path(tmp) / "library.sqlite", stack, migration)
                fn(trial)
                trial.w.close()
        except Exception as exc:
            result.update(status="fail", reason=f"{type(exc).__name__}: {exc}"[:1000])
    totals = {s: sum(r["status"] == s for r in report) for s in ["pass", "fail", "skip"]}
    print(json.dumps(dict(stage=args.stage, counts=totals, tests=report,
                          diagnostics=diagnostics(args.application)), indent=2))
    return int(totals["fail"] != 0)


if __name__ == "__main__":
    sys.exit(main())
