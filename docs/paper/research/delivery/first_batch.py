"""Exploratory comparison by exact report identity at the first positive sample."""
from pathlib import Path
import json

HERE = Path(__file__).resolve().parent
STUDIES = ("marina","orchard","gallery","press","bike","parcel","stage")


def first(data, name):
    rows = data["arms"][name]["first"]["timeline"]
    item = next(row for row in rows if row["count"] > 0)
    score = data["scores"][item["source"]]
    reports = set(score["reports"])
    assert score["eligible"] and len(reports) == item["count"]
    return reports, item["ns"]


def measured():
    observations = {}
    for study in STUDIES:
        data = json.loads((HERE/study/"results.json").read_text())
        a, t = first(data, "prior")
        b, u = first(data, "pstack")
        observations[study] = dict(sstack=len(a), pstack=len(b), same_names=a == b,
                                   shared=len(a & b), sstack_s=round(t/1e9,2), pstack_s=round(u/1e9,2),
                                   difference_s=round((t-u)/1e9,2))
    return dict(schema=1, studies=observations)


if __name__ == "__main__":
    print(json.dumps(measured(),indent=2,sort_keys=True))
