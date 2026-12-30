"""Replay frozen, reviewed programs. Never invoke this on untrusted source."""
import hashlib
import json
from pathlib import Path
from statistics import median
from inputs.grader import measure

ROOT=Path(__file__).resolve().parent


def verify(path):
    for row in (ROOT/path).read_text().splitlines():
        digest,name=row.split("  ",1)
        if hashlib.sha256((ROOT/name).read_bytes()).hexdigest()!=digest:
            raise ValueError(name)


def grade(row, setting, end):
    def test(src):
        result=measure(src,setting["product"],setting["version"])
        full=not result["lost"] and result["extra"]
        result["group"]=full and set(range(1,10)) <= set(result["restored"])
        result["accepted"]=result["group"] and 10 in result["restored"] and result["public"]
        return result
    edits=[dict(seconds=item["seconds"],**test(item["source"])) for item in row["changed"]]
    if edits:
        assert 0 < row["end"] <= 120 and row["end"]==end["elapsed_by_worker"]
        assert 0 <= edits[-1]["seconds"] <= row["end"]+row["max_gap"]
        assert end["source"]==row["changed"][-1]["source"]
    assert 0<end["elapsed_by_file"]<=120
    return dict(**setting,edits=edits,terminal=test(end["source"]),
                missing=not edits,qualified=bool(edits and edits[0]["group"]),
                probes=len(row["probes"]),worker_seconds=row["end"])


def paired(results,axis):
    def group(flag):
        jobs=[r for r in results.values() if r[axis]==flag]
        return dict(count=len(jobs),qualified=sum(t["qualified"] for t in jobs),
                    missing=sum(t["missing"] for t in jobs),
                    final=sum(t["terminal"]["accepted"] for t in jobs),
                    regression=sum(any(e["lost"] for e in t["edits"]+[t["terminal"]]) for t in jobs),
                    median_seconds=median(t["worker_seconds"] for t in jobs if not t["missing"]),
                    with_instrumented_probes=sum(bool(t["probes"]) for t in jobs))
    pairs={}
    for key,row in results.items():
        identity=tuple(row[k] for k in ["product","version","advice","noise"] if k!=axis)
        pairs.setdefault(identity,{})[row[axis]]=key
    complete=[]
    for pair in pairs.values():
        a,b=(results[pair[flag]] for flag in [False,True])
        if a["missing"] or b["missing"]:
            continue
        complete.append(int(b["qualified"])-int(a["qualified"]))
    no,yes=group(False),group(True)
    diff=yes["qualified"]-no["qualified"]
    return dict(without=no,with_factor=yes,complete_pairs=len(complete),
                wins=complete.count(1),ties=complete.count(0),losses=complete.count(-1),
                difference=diff,lower=diff-no["missing"],upper=diff+yes["missing"])


def replay():
    for path in ("frozen.sha256","amendment.sha256","observed.sha256"):
        verify(path)
    def read(name):
        return json.loads((ROOT/name).read_text())
    terminal=read("terminal.json")["terminal"]
    results={key:grade(read(f"observed/{key}.json"),setting,terminal[key])
             for key,setting in read("layout.json")["trials"].items()}
    return dict(schema=1,advice=paired(results,"advice"),noise=paired(results,"noise"),trials=results)


if __name__=="__main__":
    print(json.dumps(replay(),indent=2,sort_keys=True))
