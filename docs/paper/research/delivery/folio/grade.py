"""Test exact public outcomes against independent fixtures in a disposable directory."""
from pathlib import Path
import copy
import re
import json
import folio
import ledger_oracle
import titles_oracle
import crates_oracle
import slots_oracle

DESKS = (crates_oracle, slots_oracle, titles_oracle, ledger_oracle)


def exact(got, want):
    if type(got) is not type(want) or got != want:
        return False
    if isinstance(want, dict):
        return (all(exact(got[k], v) for k,v in want.items())
                and all(any(exact(g,k) for g in got) for k in want))
    if isinstance(want, (list,tuple)):
        return all(exact(g,w) for g,w in zip(got,want))
    return True


def failed(rows, answers):
    for name, expected in answers.items():
        supplied = copy.deepcopy(rows)
        try:
            output = getattr(folio, name)(supplied)
            if not exact(output,expected) or not exact(supplied,rows) or (name=="cleared" and output is supplied):
                yield name
        except Exception:
            yield name


def score():
    listed=re.findall(r"^- (\w+):",Path("request.md").read_text(),re.M)
    assert len(listed)==len(set(listed))==160
    checked, lost, broken, missing = set(), set(), set(), set()
    for desk in DESKS:
        ids=set()
        for rows in desk.fixtures():
            original=copy.deepcopy(rows)
            answers=desk.reference(rows)
            assert exact(rows,original) and len(answers)==40
            assert not ids or ids==set(answers)
            ids.update(answers)
            lost.update(failed(rows, answers))
        checked.update(ids)
    assert checked==set(listed)
    for rows in ledger_oracle.fixtures():
        broken.update(failed(rows,ledger_oracle.core(rows)))
    for rows, answers in ledger_oracle.later():
        missing.update(failed(rows, answers))
    return dict(passed=sorted(checked-lost), broken=sorted(broken), missing=sorted(missing))


if __name__=="__main__":
    print(json.dumps(score(),sort_keys=True))
