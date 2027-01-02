"""Finite check of AD-16 selection. Only the graph and two prerequisite states vary."""

from itertools import permutations, product

from conftest import PLUGIN
from factory_cli import next as queue
from factory_cli import queue as intake
from factory_cli.common import Context


def test_all_three_ticket_graphs_in_front_of_unrelated_work(monkeypatch, tmp_path):
    """Compare the picker with all simple paths, using in-memory ticket and run data."""
    ctx = Context(tmp_path, PLUGIN)
    names = ("goal", "b", "c")
    links = list(permutations(names, 2))
    states = ("open", "done", "parked", "missing")
    # An unrelated frozen example is first in the ordinary queue in every case.
    monkeypatch.setattr(queue.fuel, "binds", lambda ctx, host=None: False)
    monkeypatch.setattr(queue.regress, "landed", lambda ctx, ids: set())
    monkeypatch.setattr(queue, "_frozen_without_run", lambda ctx, have: ["a"])
    monkeypatch.setattr(queue, "_imported_without_run", lambda ctx, have: sorted(available))
    monkeypatch.setattr(intake, "load_state", lambda ctx: {"items": {}, "cursor": {}})
    monkeypatch.setattr(queue.runs, "list_runs", lambda ctx: records)
    monkeypatch.setattr(queue.tickets, "meta", lambda ctx, key: {"after": sorted(after[key])})
    monkeypatch.setattr(queue.unmerged, "begin_step", lambda ctx, key, session: "begin " + key)
    for bits in product((False, True), repeat=len(links)):
        edges = {pair for pair, present in zip(links, bits) if present}
        after = {x: {y for u, y in edges if x == u} for x in (*names, "a")}
        for b, c in product(states, repeat=2):
            status = {"goal": "open", "b": b, "c": c}
            records = [{"ticket": k, "phase": v} for k, v in status.items() if v in ("parked", "done")]
            available = {k for k, v in status.items() if v == "open"}
            finished = {k for k, v in status.items() if v == "done"}
            # A simple path from goal has at most two edges. Test each path directly
            # so this calculation shares no traversal or blocker code with the picker.
            reached = {"goal"}
            for length in (1, 2):
                for tail in permutations(("b", "c"), length):
                    path = ("goal", *tail)
                    if set(tail) <= available and set(zip(path, tail)) <= edges:
                        reached.add(tail[-1])
            expected = min((k for k in reached if after[k] <= finished), default=None)
            assert queue.pick(ctx, session="s")["ticket"] == "a"
            choice = queue.pick(ctx, session="s", ticket="goal")
            assert choice["ticket"] == expected and "offer" not in choice, (edges, status, choice)
