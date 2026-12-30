"""Compare distinct follow-ups without executing a submission."""
from pathlib import Path
import hashlib
import json
import math

from freeze import check

HERE = Path(__file__).resolve().parent


def load(path):
    return json.loads(path.read_text())


def source(folder, key):
    raw=(folder/(key+".json")).read_bytes()
    if hashlib.sha256(raw).hexdigest()!=key:
        raise ValueError("source hash")
    return json.loads(raw)["files"]


def compare(first, later):
    before,after=set(first["reports"]),set(later["reports"])
    return dict(retained=len(before & after), lost=sorted(before-after), late=sorted(after-before))


def measure():
    check(False)
    main=load(HERE/"results.json")
    recovery=load(HERE/"recovery.json")
    rows={}
    for name,full in main["arms"].items():
        early=recovery["arms"][name]
        start=full["first"]
        checkpoint=early["checkpoint"]
        first=next(t for t in start["timeline"] if t["count"])
        assert first==checkpoint["timeline"][-1]
        deadline=main["scores"][start["timeline"][-1]["source"]]["reports"]
        totals={}
        for report in deadline:
            group=report.split("_",1)[0]
            totals[group]=totals.get(group,0)+1
        rows[name]=row=dict(family_counts=totals,checkpoint_ns=first["ns"],checkpoint_count=first["count"],
                            first=start["count"],first_exports=start["exports"],first_tests=start["tests"])
        for path,folder,history,base,data in (
            ("recovery","recovery",early,checkpoint,recovery),
            ("deadline","records",full,start,main),
        ):
            def last(phase):
                return phase["timeline"][-1]["source"]
            before=last(base)
            after=last(history["second"])
            initial=source(HERE/"records",before)
            final=source(HERE/folder,after)
            assert history["second"]["timeline"][0]["source"]==before
            previous={k:v for k,v in initial.items() if k.startswith("test") and k.endswith(".py")}
            verdict=compare(data["scores"][before],data["scores"][after])
            for key in verdict:
                assert verdict[key]==history[key]
            verdict.update(
                changed_tests=sorted(k for k,v in previous.items() if final.get(k)!=v),
                additions=history["second"]["additions"], exports=history["second"]["exports"],
                tests=history["second"]["tests"], base_tests=base["tests"],
                eligible=history["second"]["eligible"],
                timely=history["second"]["timely"] and base["timely"])
            row[path]=verdict
    controls=[rows[k] for k in ("prior","pstack")]
    floor=math.ceil(max(c["deadline"]["retained"] for c in controls)*95/100)
    best=max(len(c["recovery"]["additions"]) for c in controls)
    candidate=rows["candidate"]
    return dict(schema=1,arms=rows,retention_floor=floor,
                meets_floor=candidate["deadline"]["retained"]>=floor,
                strictly_better_recovery=len(candidate["recovery"]["additions"])>best)


if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,indent=2))
