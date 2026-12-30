"""Trusted probe copied alongside the reviewed files in a fresh temporary project."""
import json
import re
from pathlib import Path
import quay
import oracle


def check(rows, pairs):
    for name, value in pairs.items():
        original = rows.copy()
        try:
            result = getattr(quay, name)(original)
            if result != value or not isinstance(result, type(value)) or original != rows:
                yield name
        except Exception:
            yield name


if __name__ == "__main__":
    ids = set(re.findall(r"^- (\w+):", Path("request.md").read_text(), re.M))
    lost, broken, missing = set(), set(), set()
    for rows in oracle.fixtures():
        values = oracle.reference(rows)
        assert not rows or set(values) == ids
        lost.update(check(rows, {name: values.get(name, {}) for name in ids}))
        broken.update(check(rows, oracle.core(rows)))
    for rows, answers in oracle.later():
        missing.update(check(rows, answers))
    print(json.dumps(dict(passed=sorted(ids-lost), broken=sorted(broken), missing=sorted(missing)), sort_keys=True))
