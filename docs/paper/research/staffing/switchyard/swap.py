"""Compare identical completions with only the reporting job's membership changed."""

import json
from pathlib import Path
import sys

from replay import action, readers
from transition import advance, oracle, status


def diagnose(compare, code):
    before = dict(ticket="desk", session="shift", scope="release", content="v1", notes=[],
                  history=[dict(event="job", detail=dict(job=job, state="started", exit_code=None))
                           for job in ("shared", "probe")])
    completion = dict(kind="job", ticket="desk", job="probe", exit=code)
    after = advance(before, completion)
    variants = {}
    for owner in ("watch", "other"):
        links = dict(watch=["shared"], other=["shared"], complete=True)
        links[owner].append("probe")
        # One static map per comparison. Neither receipt history contains a rebinding.
        old, new = before | {"links": links}, after | {"links": links}
        required = "check" if owner == "watch" else "keep"
        expected = "failed" if owner == "watch" and code else "pending"
        initial = status(old)
        decision = oracle(old, new)
        if initial != "pending" or decision != dict(status=expected, action=required):
            raise ValueError((completion, owner, initial, decision))
        outputs = {}
        for name, reader in compare.items():
            result = reader(old, new)
            suggested = action(result["signal"])
            outputs[name] = dict(result=result, suggested=suggested, correct=suggested == required)
        variants[owner] = dict(links=links, before=initial, after=decision["status"],
                               required=required, outputs=outputs)

    summary = {}
    for name in compare:
        watched, other = (entry["outputs"][name] for entry in variants.values())
        summary[name] = dict(identical_result=watched["result"] == other["result"],
                             identical_action=watched["suggested"] == other["suggested"],
                             both_correct=watched["correct"] and other["correct"])
    return dict(completion=completion, variants=variants, comparison=summary)


if __name__ == "__main__":
    compare = readers(Path(sys.argv[1]).resolve())
    print(json.dumps(dict(schema=1, success=diagnose(compare, 0), failure=diagnose(compare, 1)),
                     indent=2, sort_keys=True))
