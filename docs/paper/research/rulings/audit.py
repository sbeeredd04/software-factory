"""Score only the saved JSON supplied by a worker. No imports of submitted code."""
from pathlib import Path
import json
import hashlib
from setup import case, layout

root=Path(__file__).resolve().parent


def evaluate(k):
    key,variant=layout[k]
    expected=case(key)["expected"]
    logged=json.loads((root/"records"/(k+".json")).read_text())
    obj=logged["output"]
    calls=logged["calls"]
    cards=obj.get("cards",[])
    actual={card["id"]:card for card in cards}
    protected=all(actual.get(row["id"],{}).get(name)==row[name]
                  for row in expected["cards"] for name in ("format","suffix"))
    pending=all(actual.get(row["id"],{}).get("badge","absent") is None for row in expected["pending"])
    return dict(case=key,variant=variant,match=obj==expected,protected=protected,
                badges=[row["id"] for row in expected["cards"]
                        if actual.get(row["id"],{}).get("badge","absent")==row["badge"]],
                unresolved=pending and obj.get("pending")==expected["pending"],
                seconds=logged["elapsed"],clock_valid=logged["valid"],history_intact=logged["history_intact"],
                command_bytes=sum(c["size"] for c in calls),
                opened_current=any(c["args"]==["intent","show"] and c["code"]==0 for c in calls),
                ready=bool(calls and calls[0]["args"]==["assignment","edition"] and calls[0]["code"]==0),
                accepted=obj==expected and logged["valid"] and logged["history_intact"] and logged["elapsed"]<=150)


def report():
    for manifest in ("frozen.sha256","run.sha256","observed.sha256"):
        for line in (root/manifest).read_text().splitlines():
            sha,name=line.split("  ",1)
            assert hashlib.sha256((root/name).read_bytes()).hexdigest()==sha
    trials={k:evaluate(k) for k in layout}
    totals={}
    for mode in ("current","candidate"):
        t=[r for r in trials.values() if r["variant"]==mode]
        totals[mode]=dict(accepted=sum(r["accepted"] for r in t),
                          seconds=round(sum(r["seconds"] for r in t),3),
                          bytes=sum(r["command_bytes"] for r in t))
    return dict(schema=1,trials=trials,totals=totals)


if __name__=="__main__":
    print(json.dumps(report(),indent=2,sort_keys=True))
