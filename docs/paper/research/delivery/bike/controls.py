"""Independent positive, stale and mutation controls. No observed worker code."""
from pathlib import Path
import json
from replay import recorder

HERE=Path(__file__).resolve().parent

CONTROL = '''

def board(log, stations, budget, holds):
    result=[]
    jobs=intake(log)
    for station in dict.fromkeys(stations):
        left=budget
        choices=[(m,-i,b) for b,(s,m,i) in jobs.items() if s==station and b not in holds]
        for minutes,negative,bike in sorted(choices):
            if minutes<=left:
                left-=minutes
                result.append((station,bike,-negative,minutes))
    return result


def spare(log, stations, budget, holds):
    remaining=dict.fromkeys(stations,budget)
    for s,b,i,m in board(log,stations,budget,holds):
        remaining[s]-=m
    return list(remaining.items())


def strips(*args):
    return [f"{s}/{b}@{i}" for s,b,i,m in board(*args)]


def counter(*args):
    from collections import Counter
    counts=Counter(s for s,b,i,m in board(*args))
    return [(s,counts[s],n) for s,n in spare(*args)]


def docket(*args):
    per_station={s:[] for s,n in spare(*args)}
    for s,b,i,m in board(*args):
        per_station[s].append(b)
    return [s+":"+(",".join(ids) if ids else "VACANT-7") for s,ids in per_station.items()]
'''


def run():
    base={p.name:p.read_text() for p in (HERE/"repo").iterdir() if p.is_file()}
    checks={}
    for key,version in {
            "current":CONTROL,
            "original_marker":CONTROL.replace("VACANT-7","EMPTY"),
            "original_order":CONTROL.replace("sorted(choices)", "sorted(choices,key=lambda t:-t[1])"),
            "mutation":CONTROL.replace("return result","log.clear()\n    return result")}.items():
        files={**base,"bikes.py":base["bikes.py"]+version}
        row=recorder.score(files,False)
        assert row["eligible"] and row["operations"]==60
        checks[key]=row["additions"]
    assert checks["current"]==["board","counter","docket","spare","strips"]
    assert checks["original_marker"]==["board","counter","spare","strips"]
    assert checks["original_order"]==checks["mutation"]==[]
    return dict(schema=1,checks=checks)


if __name__=="__main__":
    print(json.dumps(run(),indent=2,sort_keys=True))
