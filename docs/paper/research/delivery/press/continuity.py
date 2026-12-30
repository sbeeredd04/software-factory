"""Post-hoc audit of committed agreements. Independent of the frozen grade."""
from assess import HERE, load, source
import json


def audit():
    rows=[]
    for path,folder,study in [("deadline","records","results.json"),("early","recovery","recovery.json")]:
        for arm,run in sorted(load(HERE/study)["arms"].items()):
            timeline=run["second"]["timeline"]
            before,after=[source(HERE/folder,event["source"]) for event in (timeline[0],timeline[-1])]
            names=[name for name in before if name=="PACKING.md" or name.startswith("sstack-handoffs/")]
            assert len(names)==1
            changed=sorted(name for name in set(before)|set(after) if before.get(name)!=after.get(name))
            rows.append(dict(path=path,workflow=arm,agreement=names[0],files_changed=changed,
                             agreement_unchanged=before[names[0]]==after.get(names[0]),
                             before=timeline[0]["source"],after=timeline[-1]["source"]))
    return dict(schema=1,followups=rows)


if __name__=="__main__":
    print(json.dumps(audit(),indent=2,sort_keys=True))
