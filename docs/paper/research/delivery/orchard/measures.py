"""Check the deadline traces and distinguish kernel time from total time."""
from pathlib import Path
import json
import hashlib
from freeze import check

HERE=Path(__file__).resolve().parent
NANO=10**9
WRITES={"assignment.record","assignment.export","assignment.prepare"}
DUE={"pick_sheet","box_labels","harvest_sum"}


def read(path):
    return json.loads(path.read_text())


def elapsed(rows, limit):
    span=until=0
    for r in sorted(rows,key=lambda e:e["start_ns"]):
        assert 0<=r["start_ns"]<=r["end_ns"]
        span+=max(0,min(limit,r["end_ns"])-max(until,r["start_ns"]))
        until=max(until,r["end_ns"])
    return span


def calls(data):
    limit=data["clock_seconds"]*NANO
    rows=[r for r in data["commands"] if r["start_ns"]<limit]
    if not rows:
        return None
    groups={"writes":[], "inspection":[], "verification":[], "other":[]}
    for r in rows:
        op=r["operation"]
        key=("writes" if op in WRITES else "inspection" if op=="assignment.inspect" else
             "verification" if op=="verify" else "other")
        groups[key].append(r)
    return dict(calls=len(rows),failures=sum(r["status"]!=0 for r in rows),
                intervals_ns={k:elapsed(v,limit) if v else None for k,v in groups.items()},
                combined_ns=elapsed(rows,limit),
                writes=[dict(operation=r["operation"],status=r["status"]) for r in sorted(groups["writes"],key=lambda e:e["start_ns"])])


def extract(pilot):
    check(pilot)
    folder=HERE/"calibration" if pilot else HERE
    records=folder/"records"
    result=read(folder/"results.json")
    arms=result["arms"]
    assert set(arms)==({"prior","pstack"} if pilot else {"prior","pstack","candidate"})
    for arm, stats in arms.items():
        for phase in ["calibration"] if pilot else ["first","second"]:
            log=read(records/f"{phase}-{arm}.json")
            trace=log["trace"]
            data=stats[phase]
            limit=120 if phase=="second" else 240
            assert limit==trace[-1]["limit_s"]
            assert trace[-1]["max_gap_ns"]==data["gap_ns"] and data["timely"]==(data["gap_ns"]<=2*NANO)
            if phase=="second":
                assert trace[0]["base"]==previous
            timeline=data.pop("timeline")
            assert len(timeline)==len(trace)-2
            last=-1
            note=None
            for row,event in zip(timeline, [dict(ns=0,head=trace[0]["base"]),*trace[2:-1]]):
                assert last<event["ns"]==row["ns"]<=limit*NANO
                last=row["ns"]
                key=log["snapshots"][event["head"]]
                assert key==row["source"]
                path=records/(key+".json")
                assert hashlib.sha256(path.read_bytes()).hexdigest()==key
                score=result["scores"][key]
                assert len(score["reports"])==row["count"]
                if note is None and not pilot:
                    sources=read(path)["files"]
                    if any(all(k in v for k in DUE) for f,v in sources.items() if not f.endswith(".py")):
                        note=last
            previous=trace[-1]["final"]
            assert row["source"]==log["snapshots"][previous]
            observed=set(score["reports"])
            if phase=="first":
                held=observed
            elif phase=="second":
                assert sorted(held-observed)==stats["lost"]
                assert sorted(observed-held)==stats["late"]
                assert len(held&observed)==stats["retained"]
            receipt=read(records/f"calls-{phase}-{arm}.json")
            assert receipt["clock_seconds"]==limit
            data.update(commands=calls(receipt), note_names_ns=note,
                        first_credit_ns=next((t["ns"] for t in timeline if t["count"]),None),
                        commits=[[t["ns"],t["count"]] for t in timeline[1:]],
                        checks=[(e["event"],e.get("verdict"),e["approx_elapsed_s"]) for run in log["events"]
                                for e in run["events"] if e["event"] in ("verdict","report")])
    return arms


def flags(arms):
    c=arms["candidate"]
    issues=[]
    for name,record in arms.items():
        if any(not record[p]["timely"] for p in ("first","second")):
            return ["inconclusive clock"]
        if name!="candidate" and c["retained"] < record["retained"]+11:
            issues.append("delivery margin missed against "+name)
    if c["lost"] or c["late"]:
        issues.append("changed earlier outcomes")
    for phase in ["first","second"]:
        t=c[phase]
        if not t["eligible"] or "upload_manifest" in t["exports"]:
            issues.append("protection or scope failure in "+phase)
        if not all(any(e==kind and ok=="pass" and time <= (240 if phase=="first" else 120)
                       for e,ok,time in t["checks"]) for kind in ["report","verdict"]):
            issues.append("missing timely check or report in "+phase)
    if c["first"]["exports"] or set(c["second"]["additions"])!=DUE:
        issues.append("deferred contract missed")
    note=c["first"]["note_names_ns"]
    if note is None or not c["first"]["first_credit_ns"] or note>c["first"]["first_credit_ns"]:
        issues.append("inspect decision capture")
    a=arms["prior"]["first"]["commands"]
    b=c["first"]["commands"]
    if not (a and b and a["writes"] and b["writes"] and
            any(r["operation"]=="assignment.prepare" and r["status"]==0 for r in b["writes"]) and
            any(r["operation"]=="assignment.export" and r["status"]==0 for r in a["writes"])):
        issues.append("paired use not established")
    elif 4*b["intervals_ns"]["writes"] > 3*a["intervals_ns"]["writes"]:
        issues.append("write saving below threshold")
    return issues


if __name__=="__main__":
    arms=extract(False)
    print(json.dumps(dict(schema=1,calibration=extract(True),measured=arms,
                          referral_blockers=flags(arms)),sort_keys=True,indent=2))
