"""Exhaust the accepted repair transitions for one episode. Python 3.11+, standard library.

From the repository root, run python3 -B docs/paper/research/temporal.py to check the
tracked results or add --write to regenerate them. No project or run is opened.

The graph projects actions onto phase and counters. A passing verdict abstracts
away its binding, and ordinary moves presume gates hold. This overapproximates
possible successful transitions and omits waits and refusals. A lasso witnesses
what the phase and failure counters alone allow, not a recorded infinite run.
Stop at first done or parked. For temporal formulas, imagine only terminal
states repeating forever with no further event. Artificial loops are not counted.
"""
from collections import deque
from functools import cache
import json
from pathlib import Path
import sys
import tomllib

sys.dont_write_bytecode = True
PLUGIN = Path(__file__).resolve().parents[3] / "plugins" / "factory"
sys.path.insert(0, str(PLUGIN))
from factory_cli import runs

DEFAULT = tomllib.loads((PLUGIN / "defaults.toml").read_text())["run"]["max_attempts"]
STOP = {"done", "parked"}
FLAKE = {"flaky"}
REOPEN = {"integrate->build", "integrate->ground"}
FREE = FLAKE | REOPEN
START = ("build", 0, 0)
# Longest path to a stop without another failure, flaky rerun or integration return.
DISTANCE = {"ground": 7, "intake": 6, "plan": 5, "build": 4, "verify": 3,
            "integrate": 2, "report": 1, "parked": 0, "done": 0}


def check(condition, detail):
    if not condition:
        raise ValueError(detail)


@cache
def verdict(phase, attempts, budget, outcome):
    """Use the real helper on a fresh dict. Independently check its output against AD-8."""
    record = dict(phase=phase, attempts=attempts, budget={"max_attempts": budget}, history=[], question=None)
    runs._apply_verdict(record, outcome, {"from": phase, "verdict": outcome, "evidence": []})
    spent = attempts + (outcome == "fail")
    expected = {"flaky": phase, "pass": "integrate", "fail": "build" if spent <= budget else "parked",
                "environment": "parked", "mismatch": "parked"}[outcome]
    event, = record["history"]
    check((record["phase"], record["attempts"], bool(record["question"]), event["event"]) ==
          (expected, spent, expected == "parked", "rerun" if outcome == "flaky" else "verdict"), record)
    return record["phase"], record["attempts"]


def edges(phase, attempts, budget):
    """Assume an accepted command. Ordinary moves preserve attempts. A verdict owns verify."""
    if phase in STOP:
        return
    if phase == "verify":
        for result in runs.VERDICTS:  # explicit run verdict includes flaky
            yield result, *verdict(phase, attempts, budget, result)
        return
    for target in runs.TRANSITIONS[phase]:
        yield f"{phase}->{target}", target, attempts
    if phase == "integrate":
        # Overapproximate with all non-pass values of verify_judge._outcome.
        # A specific landing's checks need not produce all three labels.
        for result in ("fail", "environment", "mismatch"):
            yield "land:" + result, *verdict(phase, attempts, budget, result)


def explore(budget, counted, cap):
    """BFS over (phase, charged failures, counted uncharged returns). Parallel labels are distinct."""
    graph = {}
    queue = deque([START])
    while queue:
        state = phase, attempts, used = queue.popleft()
        if state in graph:
            continue
        graph[state] = {}
        for label, target, spent in edges(phase, attempts, budget):
            # Hypothetical policy only. Park on the first counted event beyond cap.
            new = used
            if label in counted:
                if used == cap:
                    target = "parked"
                else:
                    new += 1
            dest = (target, spent, new)
            check(label not in graph[state], (state, label))
            graph[state][label] = dest
            queue.append(dest)
    return graph


def rank(state, budget, cap):
    """One failure can reset integrate to build. One free return can reset it to ground.
    Their phase distances rise by at most 2 and 5. Charging 3 and 6 leaves a strict drop.
    """
    phase, attempts, used = state
    if phase in STOP:
        return 0
    return 3 * (budget - attempts) + 6 * (cap - used) + DISTANCE[phase]


def distances(graph, ignored):
    """Least fixed point for AF stop. Delete ignored edges to test for an infinite suffix
    avoiding them. A state with no remaining edges cannot start such an infinite suffix.
    All reachable states of the original graph are retained, including those after returns.
    """
    distance = {}
    while True:
        layer = {}
        for state, moves in graph.items():
            if state in distance:
                continue
            successors = [dest for label, dest in moves.items() if label not in ignored]
            if all(dest in distance for dest in successors):
                layer[state] = 1 + max((distance[dest] for dest in successors), default=-1)
        if not layer:
            return distance
        distance.update(layer)


def analyse(budget, counted, cap):
    graph = explore(budget, counted, cap)
    for state, moves in graph.items():
        phase, attempts, used = state
        check(bool(moves) == (phase not in STOP), state)
        check(0 <= attempts <= budget + 1 and 0 <= used <= cap, state)
        check(attempts <= budget or phase == "parked", state)
        for label, dest in moves.items():
            charged = label in {"fail", "land:fail"}
            check(dest[1] == attempts + charged, (state, label, dest))
            if charged:
                check(dest[0] == ("build" if attempts < budget else "parked"), (state, label, dest))
            if counted == FREE:
                check(rank(dest, budget, cap) < rank(state, budget, cap), (state, label, dest))
    # If free events occur only finitely often, a nonterminal infinite tail cannot exist.
    check(len(distances(graph, FREE)) == len(graph), "cycle without flakiness or reopening")
    distance = distances(graph, set())
    maximum = distance.get(START)
    check(maximum == (3 * budget + 6 * cap + 4 if counted == FREE else None), (budget, counted, cap))
    return dict(B=budget, K=cap if counted else None, states=len(graph),
                edges=sum(map(len, graph.values())), AF_stop=maximum is not None, max_steps=maximum)


def replay(graph, prefix, cycle=None):
    """Verify a concrete counterexample or a finite witness against the enumerated graph."""
    state = START
    for label in prefix:
        state = graph[state][label]
    if cycle:
        first = state
        for label in cycle:
            state = graph[state][label]
        check(state == first and state[0] not in STOP, (first, state))
        return dict(prefix=prefix, repeat=cycle, repeated_state=first)
    check(state[0] in STOP, state)
    return dict(steps=prefix, final=state)


def study():
    verdict.cache_clear()
    check(DEFAULT in range(6), "update the sweep for the new default")
    rows = {}
    for name, counted in (("kernel", set()), ("flaky_only", FLAKE), ("reopen_only", REOPEN), ("shared", FREE)):
        rows[name] = [analyse(b, counted, k) for b in range(6) for k in (range(4) if counted else [0])]
    graph = explore(DEFAULT, set(), 0)
    submit = ["build->verify"]
    passed = submit + ["pass"]
    via_ground = passed + ["integrate->ground", "ground->intake", "intake->plan", "plan->build"]
    examples = {
        "flaky": replay(graph, submit, ["flaky"]),
        "reopen": replay(graph, [], passed + ["integrate->build"]),
        "replan": replay(graph, [], via_ground),
        "failure_boundary": replay(graph, (submit + ["fail"]) * (DEFAULT + 1)),
        "shared_longest_Bdefault_K2": replay(explore(DEFAULT, FREE, 2),
            via_ground * 2 + (passed + ["land:fail"]) * DEFAULT + passed + ["integrate->report", "report->done"]),
    }
    return dict(schema=1, default_B=DEFAULT, verdict_inputs=verdict.cache_info().misses, cases=rows,
                witnesses=examples, state=["phase", "attempts", "used"], start=START,
                counted_events=dict(flaky=sorted(FLAKE), reopen=sorted(REOPEN)), stop=sorted(STOP),
                checked_in_every_case=["no nonterminal dead end", "exact failure accounting",
                                       "attempts > B implies parked", "finite flaky and reopen events imply stop"],
                interpretation="Accepted transitions until first done or parked. Null max_steps means unbounded. "
                               "Guards are hypothetical. No wait, resume, elapsed time, or execution frequency is modeled.")


if __name__ == "__main__":
    path = Path(__file__).with_suffix(".json")
    result = study()
    data = json.dumps(result, sort_keys=True, indent=2) + "\n"
    if sys.argv[1:] == ["--write"]:
        path.write_text(data, encoding="utf-8")
    else:
        check(not sys.argv[1:], "accepted option: --write")
        check(path.read_text(encoding="utf-8") == data, "temporal.json does not match the study")
    print(sum(map(len, result["cases"].values())), "graphs checked,", result["verdict_inputs"], "distinct verdict inputs")
