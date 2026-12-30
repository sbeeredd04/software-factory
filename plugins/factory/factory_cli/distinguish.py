"""Find a shortest observable difference between two finite, deterministic models."""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import deque

from factory_cli.common import Context, FactoryError

_LABEL = re.compile(r"[A-Za-z0-9][A-Za-z0-9._:-]{0,63}")
_BYTES = 1_048_576


def _require(ok: bool, message: str) -> None:
    if not ok:
        raise FactoryError("invalid_model", message)


def _unique(pairs: list) -> dict:
    obj = dict(pairs)
    _require(len(pairs) == len(obj), "Use each JSON key only once.")
    return obj


def _label(value: object) -> bool:
    return isinstance(value, str) and bool(_LABEL.fullmatch(value))


def _machine(spec: dict, alphabet: set[str]) -> tuple[str, dict]:
    _require(isinstance(spec, dict) and set(spec) == {"start", "states"}, "Supply start and states for each model.")
    states, start = spec["states"], spec["start"]
    _require(isinstance(states, dict) and 1 <= len(states) <= 256 and all(map(_label, states)),
             "Supply 1 to 256 states with short identifiers in each model.")
    _require(_label(start) and start in states, "The start state must exist.")
    for transitions in states.values():
        _require(isinstance(transitions, dict) and set(transitions) == alphabet,
                 "Define exactly one transition per event at every state, including rejected actions.")
        for edge in transitions.values():
            _require(isinstance(edge, list) and len(edge) == 2 and _label(edge[0]) and edge[0] in states
                     and _label(edge[1]), "Each transition needs [existing state, observation label].")
    return start, states


def distinguish(spec: dict) -> dict:
    """Compare observations after events. Unobserved internal state is not an output."""
    _require(isinstance(spec, dict) and set(spec) == {"schema", "events", "left", "right"}
             and type(spec["schema"]) is int and spec["schema"] == 1,
             "Supply schema 1, events, left and right.")
    events = spec["events"]
    _require(isinstance(events, list) and 1 <= len(events) <= 32 and all(map(_label, events))
             and len(events) == len(set(events)), "Supply 1 to 32 distinct event identifiers.")
    a, left = _machine(spec["left"], set(events))
    b, right = _machine(spec["right"], set(events))
    initial = (a, b)
    queue = deque([initial])
    parents = {initial: None}
    examined = 0
    result = {"read_only": True, "scope": "supplied_models"}
    while queue:
        pair = queue.popleft()
        examined += 1
        for event in events:
            x, first = left[pair[0]][event]
            y, second = right[pair[1]][event]
            if first != second:
                trace = [event]
                while parents[pair] is not None:
                    pair, via = parents[pair]
                    trace.append(via)
                return {**result, "result": "different", "trace": trace[::-1],
                        "left": first, "right": second, "pairs_examined": examined}
            successor = (x, y)
            if successor not in parents:
                parents[successor] = (pair, event)
                queue.append(successor)
    return {**result, "result": "equivalent", "trace": None, "left": None, "right": None,
            "pairs_examined": examined}


def _run(args: argparse.Namespace, ctx: Context) -> dict:
    _require(not sys.stdin.isatty(), "Pipe a JSON model comparison to distinguish.")
    raw = sys.stdin.buffer.read(_BYTES + 1)
    _require(len(raw) <= _BYTES, "Keep the model comparison within 1 MiB.")
    try:
        spec = json.loads(raw.decode("utf-8"), object_pairs_hook=_unique)
    except (ValueError, RecursionError):
        raise FactoryError("invalid_model", "Provide a single UTF-8 JSON comparison.") from None
    return distinguish(spec)


def register(sub: argparse._SubParsersAction) -> None:
    parser = sub.add_parser("distinguish", help="compare two finite designs on stdin for a shortest observable difference")
    parser.set_defaults(func=_run)
