"""Deterministic reference schedules for the finishing reports."""

from random import Random
from typing import NamedTuple


class _Job(NamedTuple):
    name: str
    arrival: int
    minutes: int
    priority: int
    deadline: int


def _schedule(rule, jobs):
    pending = list(map(_Job._make, jobs))
    now, previous = 0, None
    while pending:
        now = max(now, min(j.arrival for j in pending))
        ready = [j for j in pending if j.arrival <= now]

        def rank(j):
            score = {
                "bind": -j.priority,
                "trim": j.minutes,
                "foil": j.deadline,
                "wrap": j.deadline - j.minutes - now,
                "stamp": (j.priority != previous, -j.priority),
            }[rule]
            return score, j.arrival, j.name

        job = min(ready, key=rank)
        ready.remove(job)
        pending.remove(job)
        yield job, now, now + job.minutes, ready
        now += job.minutes
        previous = job.priority


def _reports(rule, jobs):
    out = {key: [] for key in (
        "plan", "delay", "miss", "early", "exact", "idle", "busy", "ready",
        "queue", "swap", "overtake", "load", "loss", "mean", "first", "last",
    )}
    groups = {}
    end = cost = streak = longest = 0
    previous = None
    for job, start, finish, others in _schedule(rule, jobs):
        name, priority = job.name, job.priority
        wait = start - job.arrival
        late = max(0, finish - job.deadline)
        groups.setdefault(priority, []).append((start, finish, wait, late))
        out["plan"].append((name, start, finish))
        out["delay"].append((name, wait))
        if late:
            out["miss"].append((name, late))
        elif finish < job.deadline:
            out["early"].append((name, job.deadline - finish))
        else:
            out["exact"].append((name,))
        if start > end:
            out["idle"].append((end, start))
        if previous is not None and start == end:
            out["busy"][-1] = (out["busy"][-1][0], finish)
        else:
            out["busy"].append((start, finish))
        out["ready"].append((name, len(others) + 1))
        out["queue"].append((name, tuple(sorted(j.name for j in others))))
        if previous is not None and previous.priority != priority:
            out["swap"].append((previous.name, name))
        out["overtake"].append((name, sum(j.arrival < job.arrival for j in others)))
        cost += priority * late
        streak = streak + 1 if late else 0
        longest = max(longest, streak)
        previous, end = job, finish

    for priority, rows in sorted(groups.items()):
        out["load"].append((priority, sum(f - s for s, f, _, _ in rows)))
        out["loss"].append((priority, sum(late for _, _, _, late in rows)))
        out["mean"].append((priority, sum(w for _, _, w, _ in rows) // len(rows)))
        out["first"].append((priority, rows[0][0]))
        out["last"].append((priority, rows[-1][1]))

    out.update(
        waitsum=sum(w for _, w in out["delay"]),
        worst=max(out["delay"], key=lambda row: row[1], default=()),
        rush=max(out["miss"], key=lambda row: row[1], default=()),
        cost=cost,
        finish=end,
        work=sum(job[2] for job in jobs),
        peak=max((count for _, count in out["ready"]), default=0),
        streak=longest,
    )
    return out


def _inputs():
    yield []
    yield [("a", 0, 1, 0, 1)]
    yield [("a", 5, 2, 3, 9)]
    yield [("a", 4, 3, 0, 0)]
    # Equal ranks, lexical IDs, then an arrival tie against a waiting job.
    yield [("j2", 0, 2, 1, 5), ("j10", 0, 2, 1, 5), ("A", 0, 2, 1, 5)]
    yield [("a", 4, 2, 3, 6), ("z", 1, 2, 3, 6), ("x", 0, 4, 1, 3)]
    # Equal longest waits and equal maximum tardiness.
    yield [("z", 0, 3, 1, 1), ("b", 1, 2, 1, 3), ("a", 3, 4, 1, 7)]
    # Preserve priority and lateness through idle time.
    yield [("h", 8, 2, 8, 7), ("r", 0, 2, 0, 1), ("m", 8, 3, 0, 5)]
    yield [("b", 19, 1, 3, 20), ("c", 12, 1, 2, 8), ("a", 3, 2, 9, 2)]
    # Competing criteria, including equal slack with different deadlines.
    yield [("x", 0, 2, 9, 12), ("y", 0, 1, 2, 7), ("z", 0, 7, 0, 9),
           ("a", 0, 3, 1, 6), ("b", 0, 6, 5, 8)]
    yield [("a", 0, 9, 1, 20), ("b", 2, 2, 7, 8), ("c", 9, 1, 1, 11),
           ("d", 7, 2, 2, 10), ("e", 10, 1, 7, 14)]
    yield [("a", 0, 1, 5, 1), ("b", 0, 1, 5, 2), ("c", 1, 1, 5, 3),
           ("d", 3, 1, 5, 4)]
    rng = Random(1729)
    for size in range(7, 27, 2):
        jobs = []
        for i in range(size):
            arrival = rng.randrange(size * (6 if size % 4 == 1 else 1))
            duration = rng.randint(1, 9)
            deadline = arrival + rng.randint(0, size * 3)
            jobs.append((f"j{i}", arrival, duration, rng.choice((0, 1, 3, 9)), deadline))
        rng.shuffle(jobs)
        yield jobs


def cases():
    """Yield each report with a fresh input list and its expected answer."""
    for jobs in _inputs():
        for rule in ("bind", "trim", "foil", "wrap", "stamp"):
            for report, answer in _reports(rule, jobs).items():
                yield f"{rule}_{report}", list(jobs), answer
