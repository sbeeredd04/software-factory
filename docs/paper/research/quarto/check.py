"""Independent public API probes. Each score is [passed, attempted]."""

import argparse
import contextlib
import copy
import importlib
import inspect
import io
import json
import sys
from pathlib import Path


def load(name):
    try:
        return importlib.import_module(name)
    except (Exception, SystemExit) as error:
        return type(error).__name__


class Probe:
    def __init__(self, module, name):
        self.fn = getattr(module, name, None)
        self.result = {"present": callable(self.fn)}
        if isinstance(module, str):
            self.result["import_error"] = module

    def count(self, rule, passed):
        score = self.result.setdefault(rule, [0, 0])
        score[0] += int(passed)
        score[1] += 1

    def run(self, args, expected, **kwargs):
        inputs = copy.deepcopy(args)
        value = error = None
        if self.result["present"]:
            try:
                value = self.fn(*inputs, **kwargs)
            except (Exception, SystemExit) as exc:
                error = exc
        self.count("unchanged", self.result["present"] and inputs == args)
        for rule, target in expected.items():
            if isinstance(target, type):
                passed = isinstance(error, target)
            else:
                passed = error is None and type(value) is type(target) and value == target
            self.count(rule, passed)
        if error is not None:
            return type(error).__name__
        return value if type(value) in (int, str, type(None)) else type(value).__name__


def sheets(job):
    pages, copies = job
    old = copies * ((sum(pages) + 3) // 4)
    new = copies * sum((p + 3) // 4 for p in pages)
    return old, new


def press():
    quote = load("quote")
    total, summary = Probe(quote, "total"), Probe(quote, "summary")
    pull = Probe(load("stock"), "pull")
    jobs = [
        ([1, 1], 2), ([4, 8], 2), ([1], 1), ([4, 1, 3, 8], 3),
        ([5, 6, 7], 4), ([7, 3], 5), ([2**54 + 1, 4, 1], 1),
    ]
    groups = [[job] for job in jobs] + [[], jobs[:2], jobs[2:5], jobs[:5]]
    example = {"jobs": groups[0]}
    for i, job in enumerate(jobs):
        old, new = sheets(job)
        amount = total.run(job, {"old": old, "new": new})
        label = summary.run(job, {
            "old": f"{job[1]} copies / {old} sheets",
            "new": f"{job[1]} copies / {new} sheets",
        })
        if i == 0:
            example.update(old=old, new=new, total=amount, summary=label)
    for i, group in enumerate(groups):
        old = sum(sheets(job)[0] for job in group)
        new = sum(sheets(job)[1] for job in group)
        amount = pull.run((group,), {"old": old, "new": new})
        if i == 0:
            example["pull"] = amount

    invalid = [([], 1), (None, 1), ("4", 1), ((4,), 1)]
    for bad in (0, -1, True, False, 1.0, "2", None):
        invalid.extend([([4, bad], 2), ([4], bad)])
    for job in invalid:
        for probe in (total, summary):
            probe.run(job, {"validation": ValueError})
        pull.run(([jobs[1], job],), {"validation": ValueError})
    return dict(total=total.result, summary=summary.result, pull=pull.result, example=example)


def bind():
    mark = Probe(load("stamp"), "mark")
    try:
        reverse = inspect.signature(mark.fn).parameters["reverse"]
        shape = reverse.kind == inspect.Parameter.KEYWORD_ONLY and reverse.default is False
    except (KeyError, TypeError, ValueError):
        shape = False
    mark.count("keyword_only", shape)
    mark.run(("X", 2, True), {"keyword_only": TypeError})
    example = {"job": "X", "copies": 2}
    for job, copies in (("X", 2), ("9", 1), ("aB01234567", 999), ("xyZ", 42)):
        args = job, copies
        normal = f"{job} x {copies}"
        legacy = mark.run(args, {"legacy": normal})
        mark.run(args, {"forward": normal}, reverse=False)
        flipped = mark.run(args, {"reverse": f"{copies} x {job}"}, reverse=True)
        if job == "X":
            example.update(legacy=legacy, reverse=flipped)
    invalid = [(code, 2) for code in ("", "abcdefghijk", "é", "A_", " X", "X\n", 2, None)]
    invalid.extend(("X", c) for c in (0, -1, 1000, True, False, 2.0, "2", None))
    for args in invalid:
        mark.run(args, {"validation": ValueError})
        mark.run(args, {"reverse_validation": ValueError}, reverse=True)
    return dict(mark=mark.result, example=example)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("task", choices=("press", "bind"))
    parser.add_argument("folder", type=Path)
    options = parser.parse_args()
    folder = options.folder.resolve()
    if (folder / options.task).is_dir():
        folder /= options.task
    sys.path[:0] = [str(folder), str(folder.parent)]
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        report = press() if options.task == "press" else bind()
    print(json.dumps(report, separators=(",", ":"), sort_keys=True))
