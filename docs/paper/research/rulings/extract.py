"""Retain only public report names, revision, field list and overturned examples."""
import json
from pathlib import Path
import sys

def extract(root):
    reports={}
    for key in ("quote","priority-gate"):
        run=json.loads((root/f"{key}.json").read_text())
        report,=[e["detail"] for e in run["history"] if e["event"]=="report"]
        assert report["ticket"]==key
        reports[key]=dict(head=report["head"],keys=sorted(report),overturned=report["overturned"],
                          verdict=report["verdict"],ticket=key)
    return dict(schema=1,reports=reports)


if __name__=="__main__":
    print(json.dumps(extract(Path(sys.argv[1])),indent=2,sort_keys=True))
