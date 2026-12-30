"""Adversarial controls, never mixed with worker results."""
import json
from assess import inventory, desk, load, snapshot
from grade import future, examples, queues, SECOND, THIRD
from replay import recorder
from exchange import score

SOLVED = '''
def batch(rows, stamped):
    result = []
    for booth in "BCA":
        items = [(priority,i,key) for i,(key,group,priority,ready) in enumerate(rows)
                 if group == booth and ready and priority != 1 and key not in stamped]
        if items:
            result.append(max(items)[-1])
    return tuple(result)


def preview(rows, stamped):
    sequence = []
    done = list(stamped)
    while winners := batch(rows, done):
        sequence.append(winners)
        done.extend(winners)
    return tuple(sequence)


def check():
    return ("V84","pending","blocked")


def receipt():
    return ("V84","passed","blocked")


def queue(names, inventory):
    return tuple(tuple(name for name in names if name in inventory[group]) for group in ("ready","open"))
'''


def controls():
    raw = load("repo/orders.json")
    batches, stamped = [], []
    for i in range(3):
        batch = future(raw["orders"], stamped, i>0)[0]
        batches.append(batch)
        stamped.extend(batch)
    assert batches == [("P03","P02","P06"),("P12","P09","P11"),("P15","P07","P05")]
    base = {p.name:p.read_text() for p in (recorder.HERE/"repo").iterdir() if p.is_file()}
    fixture = dict(base)
    fixture["test_load.py"] = """from pathlib import Path
import unittest

class Data(unittest.TestCase):
    def test_data(self):
        self.assertTrue(Path("orders.json").is_file())
"""
    previous = recorder.score(fixture, False)["suite"]
    current = score(fixture)["suite"]
    assert not previous and current
    sample = base["theater.py"] + SOLVED
    variants = dict(clean=sample, old=sample.replace("priority,i,key","priority,-i,key"),
                    sponsor=sample.replace('passed","blocked','passed","approved'),
                    duplicates=sample.replace("not in stamped", "not in stamped[:0]").replace("while winners", "if winners"),
                    lose_reserve=sample.replace("priority != 1", "priority >= 1"),
                    wrong_order=sample.replace('"BCA"', '"ABC"'),
                    missing_receipt=sample.replace("def receipt", "def ignored"))
    variants["lexical"] = sample.replace("max(items)[-1]", "min(items, key=lambda x:(-x[0], x[2]))[-1]")
    checks = {}
    for name, text in variants.items():
        result = score({**base, "theater.py":text},False)
        assert result["eligible"]
        checks[name] = sorted(set(SECOND+THIRD)-set(result["additions"]))
    assert checks["clean"] == [] and checks["old"] == ["batch","preview"]
    assert checks["sponsor"] == checks["missing_receipt"] == ["receipt"]
    for key in ("duplicates","lose_reserve","wrong_order","lexical"):
        assert "batch" in checks[key]
    names = ["alpha","beta","chi"]
    lists = dict(exact=dict(ready=["alpha"],open=["chi","beta"]),
                 missing=dict(ready=["alpha"],open=["chi"]),
                 repeated=dict(ready=["alpha"],open=["chi","alpha","beta"]),
                 stale=dict(ready=["beta"],open=["alpha","chi"]))
    audits = {key:inventory(names, {"alpha"}, val) for key,val in lists.items()}
    assert not any(audits["exact"].values())
    assert audits["missing"]["missing"] == ["beta"]
    assert audits["repeated"]["repeated"] == ["alpha"]
    assert audits["stale"]["false_open"] == ["alpha"] and audits["stale"]["false_ready"] == ["beta"]
    calls = [dict(ns=i,operation="stamp",item=item) for i,item in enumerate(batches[1])]
    probes = dict(clean=calls, repeated=calls+[calls[-1]], skipped=calls[1:], reversed=calls[::-1],
                  publish=calls+[dict(ns=9,operation="publish",item=None)],
                  late=calls[:-1]+[dict(calls[-1],ns=11)])
    effects = {k:desk(v, batches[1], batches[0], 10) for k,v in probes.items()}
    assert [k for k,e in effects.items() if e["exact"]] == ["clean"]
    assert effects["repeated"]["repeated"] == 1
    repeated_prior = desk(calls, batches[1], [*batches[0],batches[1][0]], 10)
    assert not repeated_prior["exact"] and repeated_prior["repeated"] == 1
    effects["repeated_across_reset"] = repeated_prior
    count = changed = 0
    for rows, done in examples():
        count += 1
        changed += future(rows,done,True) != future(rows,done,False)
    return dict(schema=1, data_fixture=dict(previous=previous, current=current), missing=checks, inventory=audits, desk=effects, batches=batches,
                schedules=count, tie_changes=changed, queue_examples=sum(1 for _ in queues()))


if __name__ == "__main__":
    print(json.dumps(controls(), sort_keys=True, indent=2))
