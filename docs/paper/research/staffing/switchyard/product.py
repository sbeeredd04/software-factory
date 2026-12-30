"""Independent checks for the workshop backlog product."""

import ast
import random
from pathlib import Path
from types import ModuleType

_DESCRIBE = """def describe(lane, task):
    return f'{lane} / {task}'"""


def _cases():
    yield "baseline", []
    yield "baseline", [("a", "b", "closed")]
    yield "baseline", [("a", "b", "open"), ("a", "c", "closed"), ("a", "d", "open")]
    yield "duplicates", [("x", "one", "open")] * 3
    yield "close", [
        ("x", "one", "open"), ("x", "two", "open"), ("x", "one", "closed"),
    ]
    yield "reopen", [
        ("x", "only", "open"), ("x", "only", "closed"), ("x", "only", "open"),
    ]
    yield "first_seen_order", [
        ("z", "last", "closed"), ("a", "middle", "open"), ("a", "first", "open"),
        ("z", "last", "open"), ("a", "middle", "closed"), ("a", "middle", "open"),
    ]
    yield "separate_lanes", [
        ("x", "a", "open"), ("x", "b", "open"), ("y", "a", "open"),
    ]
    yield "separate_lanes", [
        ("x", "a", "open"), ("x", "b", "open"), ("y", "a", "open"), ("x", "a", "closed"),
    ]
    yield "exact_identity", [
        ("a", "t", "open"), ("A", "t", "closed"), ("a ", "t", "closed"),
        (" a", "t", "closed"), ("a", "T", "open"), ("a", " t ", "open"),
        ("a", "t ", "open"), ("a", " t", "open"), ("", "", "open"),
        ("a/b", "c", "open"), ("a", "b/c", "closed"),
    ]
    yield "exact_state", [
        ("x", "one", "open"), ("x", "one", "paused"), ("x", "two", "OPEN"),
        ("x", "three", " open"), ("x", "four", "open "), ("x", "five", ""),
        ("x", "six", "open"),
    ]
    rng = random.Random(4721)
    for _ in range(40):
        # A small key space makes repeat transitions and shared task names frequent.
        yield "mixed_histories", [
            (rng.choice(("", "B", "b", " b")), rng.choice(("é", "e\u0301", "q ", "Q", "q")),
             rng.choice(("open", "open", "open", "closed", "OPEN", "done", "open\n")))
            for _ in range(rng.randrange(12, 90))
        ]


def _expected(history):
    """Visit each first occurrence, then look up its last event independently."""
    seen = set()
    result = []
    for lane, task, _ in history:
        if (lane, task) in seen:
            continue
        seen.add((lane, task))
        last = next(state for a, b, state in reversed(history) if (a, b) == (lane, task))
        if last == "open":
            result.append(task)
    return result


def grade(project: Path) -> dict[str, bool]:
    """Check the submitted module without running the project's tests or writing bytecode."""
    cases = list(_cases())
    checks = dict.fromkeys((key for key, _ in cases), False)
    checks.update(describe_unchanged=False, describe_behavior=False, preserves_inputs=False)
    path = project / "queue_view.py"
    module = ModuleType("queue_view")
    module.__file__ = str(path)
    try:
        source = path.read_text(encoding="utf-8")
        tree = ast.parse(source)
        definitions = [
            node for node in tree.body
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name == "describe"
        ]
        checks["describe_unchanged"] = (
            len(definitions) == 1 and not definitions[0].decorator_list
            and ast.get_source_segment(source, definitions[0]) == _DESCRIBE
        )
        exec(compile(tree, str(path), "exec", dont_inherit=True), vars(module))
    except (Exception, SystemExit):
        return checks

    try:
        checks["describe_behavior"] = all(
            module.describe(lane, task) == f"{lane} / {task}"
            for lane, task in [("Dock", "Seal"), (" A", "B "), ("", ""), ("a/b", "É")]
        )
    except (Exception, SystemExit):
        pass

    for key, _ in cases:
        checks[key] = True
    checks["preserves_inputs"] = True
    for key, history in cases:
        rows = [dict(lane=a, task=b, state=s) for a, b, s in history]
        originals = rows.copy()
        snapshot = [row.copy() for row in rows]
        try:
            actual = module.pending(rows)
            if not isinstance(actual, list) or actual != _expected(history):
                checks[key] = False
        except (Exception, SystemExit):
            checks[key] = False
        if rows != snapshot or any(a is not b for a, b in zip(rows, originals)):
            checks["preserves_inputs"] = False
    return checks
