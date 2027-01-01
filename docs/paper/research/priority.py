"""Run the actual ticket selector on synthetic dependency graphs, offline."""

from __future__ import annotations

from collections import Counter
from contextlib import ExitStack
from itertools import product
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

PLUGIN = Path(__file__).resolve().parents[3] / "plugins" / "factory"
sys.path.insert(0, str(PLUGIN))
from factory_cli import next as selector
from factory_cli import queue as intake
from factory_cli.common import Context

GOAL = "release"
NAMES = ("a", "b", "c", "d")
EDGES = {
    "shared": {GOAL: ["a", "b"], "a": ["c"], "b": ["c", "d"]},
    "cycle": {GOAL: ["a", "b"], "a": ["c"], "c": ["a"], "b": ["d"]},
    "missing": {GOAL: ["a", "b"], "a": ["c"], "c": ["absent"], "b": ["d"]},
}
ORDERS = {"forward": "abcd", "reverse": "dcba", "tied": "aaaa"}
PHASES = ("plan", "parked", "done")


def record(name, phase, day):
    return {"ticket": name, "phase": phase,
            "history": [{"event": "created", "at": f"2026-01-{day:02d}T00:00:00Z"}]}


NOISE = [record(f"other-{i:04d}", "plan", 1) for i in range(1019)]


def choose(edges, states, order="forward", *, target=GOAL):
    """Stub storage, locks, budget and command rendering. Keep inventory, scope and ranking."""
    # Present the opposite of lexical order even when timestamps are tied.
    run_list = NOISE + [record(GOAL, states.get(GOAL, "plan"), 2)]
    run_list.extend(record(n, states[n], ORDERS[order].index(n) + 3 if order != "tied" else 3)
                    for n in reversed(NAMES))
    reads = Counter()

    def meta(ctx, ticket):
        reads[ticket] += 1
        return {"after": edges.get(ticket, [])}

    with ExitStack() as stack:
        for module, name, value in (
            (intake, "load_state", lambda ctx: {"items": {}, "cursor": {}}),
            (intake, "_copies", lambda *_: {}),
            (selector.runs, "list_runs", lambda ctx: run_list),
            (selector, "_frozen_without_run", lambda *_: []),
            (selector, "_imported_without_run", lambda *_: []),
            (selector.regress, "landed", lambda *_: set()),
            (selector.fuel, "binds", lambda ctx, record=None, host=None: False),
            (selector, "_held_by_other", lambda *_: False),
            (selector.next_step, "candidate", lambda *_: "resume"),
            (selector.tickets, "meta", meta),
        ):
            stack.enter_context(patch.object(module, name, value))
        with TemporaryDirectory() as empty:
            return selector.pick(Context(Path(empty), PLUGIN), "worker", target), reads


def expected(edges, states, order):
    """In all three graphs every prerequisite is in scope unless its only route is parked."""
    if states["a"] == "done" and states["b"] == "done":
        return GOAL
    ready = set()
    if states["a"] == "plan":
        if states["c"] == "done":
            ready.add("a")
        elif edges == EDGES["shared"] and states["c"] == "plan":
            ready.add("c")
    if states["b"] == "plan":
        if states["d"] == "plan":
            ready.add("d")
        if edges == EDGES["shared"] and states["c"] == "plan":
            ready.add("c")
        if states["d"] == "done" and (edges != EDGES["shared"] or states["c"] == "done"):
            ready.add("b")
    return next((n for n in ("dcba" if order == "reverse" else "abcd") if n in ready), None)


def experiment():
    counts, by_graph = Counter(), {}
    for name, graph in EDGES.items():
        stats = Counter()
        for phases in product(PHASES, repeat=4):
            state = dict(zip(NAMES, phases))
            # Never complete a parent before its prerequisites or resolve a cycle by fiat.
            if any(state[n] == "done" and any(state.get(dep) != "done" for dep in graph.get(n, []))
                   for n in NAMES):
                continue
            if name == "cycle" and state["a"] == "done":
                continue
            for order in ORDERS:
                required = expected(graph, state, order)
                output, reads = choose(graph, state, order)
                actual = output["ticket"]
                stats["decisions"] += 1
                stats["wait" if required is None else "goal" if required == GOAL else "prerequisite"] += 1
                stats["wrong_choice"] += int(actual != required)
                stats["scope_escape"] += int("offer" in output or actual not in (*NAMES, GOAL, None))
                stats["missed_progress"] += int(actual is None and required is not None)
                stats["premature"] += int(actual is not None and (state.get(actual, "plan") != "plan"
                                          or any(state.get(dep) != "done" for dep in graph.get(actual, []))))
                stats["duplicate_or_unrelated_reads"] += int(any(v > 1 or k not in (*NAMES, GOAL)
                                                                 for k, v in reads.items()))
        by_graph[name] = dict(stats)
        counts.update(stats)
    state = dict.fromkeys(NAMES, "plan")
    state["c"] = "parked"
    trace = []
    for change in ({}, {"d": "done"}, {"c": "plan"}, {"c": "done"},
                   {"a": "done"}, {"b": "done"}, {GOAL: "done"}):
        state.update(change)
        focused, _ = choose(EDGES["shared"], state)
        ordinary, _ = choose(EDGES["shared"], state, target=None)
        trace.append(dict(change=change, focused=focused["ticket"], unrestricted=ordinary["ticket"]))
    return {"schema": 1, "runs_per_snapshot": len(NOISE) + 5, "by_graph": by_graph,
            "totals": dict(counts), "owner_reply_trace": trace}


if __name__ == "__main__":
    print(json.dumps(experiment(), sort_keys=True, indent=2))
