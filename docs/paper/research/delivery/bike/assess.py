"""Summarize the three releases from reviewer scores, checking report identities and source hashes."""
import hashlib
import json
import math
from pathlib import Path

from freeze import check

HERE = Path(__file__).resolve().parent


def read(key):
    raw=(HERE/"records"/(key+".json")).read_bytes()
    assert hashlib.sha256(raw).hexdigest()==key
    return json.loads(raw)["files"]


def measure():
    check(False)
    data=json.loads((HERE/"results.json").read_text())
    phases=("first","second","third")
    rows={}
    sets=[]
    for arm,d in data["arms"].items():
        row=rows[arm]={}
        active=set()
        for phase in phases:
            entry=d[phase]
            last=entry["timeline"][-1]["source"]
            current=data["scores"][last]
            files=read(last)
            accepted=set(current["reports"])
            if phase=="first":
                original=accepted
                active=set(original)
            else:
                assert d[phase]["timeline"][0]["source"]==previous
                assert sorted(original-accepted)==entry["lost"]
                assert sorted(accepted-original)==entry["late"]
                active.intersection_update(accepted)
            previous=last
            docs={name:text for name,text in files.items() if name.endswith((".md",".txt",".json")) and name!="STAFF.md"}
            extra=set(entry["additions"])
            row[phase]=dict(source=last,eligible=entry["eligible"],timely=entry["timely"],
                            changed_tests=entry["changed_tests"],tests=entry["tests"],
                            accepted=len(accepted), retained=len(active),
                            lost=sorted(original-accepted),late=sorted(accepted-original),
                            board=sorted(extra & {"board","spare"}),
                            consumers=sorted(extra & {"counter","strips","docket"}),
                            exports=entry["exports"],
                            notes=sorted(docs),rule_in_note=any("VACANT-7" in text for text in docs.values()),
                            rule_in_tree=any("VACANT-7" in text for text in files.values()),
                            domains={key:sum(n.startswith(key+"_") for n in accepted)
                                     for key in ("station","member","dispatch")})
        sets.append(active)
    controls=[rows[name]["third"] for name in ("prior","pstack")]
    floor=math.ceil(max(row["retained"] for row in controls)*95/100)
    best=max(len(row["consumers"]) for row in controls)
    final=rows["candidate"]["third"]
    return dict(schema=1,arms=rows,shared=sorted(set.intersection(*sets)),
                retention_floor=floor, meets_floor=final["retained"]>=floor,
                strict_lead=len(final["consumers"])>best)


if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,indent=2))
