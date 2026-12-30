"""Secondary diagnostic. File times remain comparable within each local session."""
import json
from pathlib import Path
from statistics import median

ROOT = Path(__file__).resolve().parent


def compare():
    terminal=json.loads((ROOT/"terminal.json").read_text())["terminal"]
    layout=json.loads((ROOT/"layout.json").read_text())["trials"]
    pairs={}
    for key, setting in layout.items():
        group=tuple(setting[k] for k in ("product","version","noise"))
        pairs.setdefault(group,{})[setting["advice"]]=key
    before=[]
    after=[]
    groups=[]
    for row in pairs.values():
        a,b=row[False],row[True]
        before.append(terminal[a]["elapsed_by_file"])
        after.append(terminal[b]["elapsed_by_file"])
        groups.append(dict(control=a,advice=b,delta_seconds=round(after[-1]-before[-1],4)))
    return dict(schema=1,control=median(before),advice=median(after),pairs=groups,
                median_delta=round(median(g["delta_seconds"] for g in groups),5))


if __name__=="__main__":
    print(json.dumps(compare(),indent=2,sort_keys=True))
