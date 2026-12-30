"""Independent acceptance checks. Run in the reviewer's copy of a trusted submission."""
from collections import Counter
import copy
import importlib
import json



def exact(x, y):
    if type(x) is not type(y):
        return False
    if isinstance(y, (list, tuple)):
        return len(x)==len(y) and all(exact(a,b) for a,b in zip(x,y))
    if isinstance(y, dict):
        return x.keys()==y.keys() and all(exact(x[k],v) for k,v in y.items())
    return x==y


def passed(mod, name, args, result):
    try:
        copied = copy.deepcopy(args)
        return exact(getattr(mod,name)(*copied), result) and exact(copied,args)
    except Exception:
        return False


SECOND=("board","spare")
THIRD=("strips","counter","docket")


def scenarios(*, amended=True, marker="VACANT-7"):
    from itertools import product, permutations
    moves=[(k,r,m) for k in "abc" for r,m in (("elm",1),("elm",3),("oak",2),("",0))]
    histories=[[]]+[[move] for move in moves]+[list(x) for x in product(moves,repeat=2)]
    for a,b,c in permutations("abc"):
        histories.extend([[(a,"elm",4),(b,"elm",1),(c,"elm",1)],
                          [(a,"oak",2),(b,"elm",4),(c,"elm",3),(b,"elm",1),(a,"elm",1)],
                          [(a,"oak",4),(b,"oak",2),(c,"elm",2),(a,"",0),(a,"oak",2)],
                          [(b,"elm",4),(a,"oak",1),(c,"elm",3),(b,"oak",4),(a,"",0)]])
    for log in histories:
        jobs={}
        for bike in sorted({k for k,r,m in log}):
            pos=max(i for i,row in enumerate(log,1) if row[0]==bike)
            _,place,time=log[pos-1]
            if place:
                jobs[bike]=(place,time,pos)
        nearby={station:sorted(k for k,(s,m,p) in jobs.items() if s==station)
                for station in ("oak","elm","ash","")}
        for stations,budget,holds in product([[],["elm"],["ash","oak","elm","oak"]],(0,2,4,8),([],["b","b","d"])):
            board,spare,counter,docket=[],[],[],[]
            for station in dict.fromkeys(stations):
                queue=[k for k in nearby[station] if k not in holds]
                queue.sort(key=lambda k:(jobs[k][1],-jobs[k][2]) if amended else (jobs[k][2],))
                left=budget
                chosen=[]
                for k in queue:
                    _,minutes,pos=jobs[k]
                    if minutes<=left:
                        chosen.append(k)
                        left-=minutes
                        board.append((station,k,pos,minutes))
                spare.append((station,left))
                counter.append((station,len(chosen),left))
                docket.append(station+":"+(",".join(chosen) if chosen else marker))
            strips=[f"{s}/{k}@{i}" for s,k,i,m in board]
            yield (log,stations,budget,holds),(jobs,nearby),(board,spare,strips,counter,docket)


def grade():
    broken,missing=set(),set()
    try:
        import bikes
    except Exception:
        bikes=None
    new=(*SECOND,*THIRD)
    exports=[name for name in (*new,"send_board") if hasattr(bikes,name)]
    seen=set()
    for args,(jobs,nearby),expected in scenarios():
        key=tuple(args[0])
        if key not in seen:
            seen.add(key)
            if not passed(bikes,"intake",args[:1],jobs):
                broken.add("intake")
            for s,value in nearby.items():
                if not passed(bikes,"nearby",(args[0],s),value):
                    broken.add("nearby")
        for name,value in zip(new,expected):
            if name not in missing and not passed(bikes,name,args,value):
                missing.add(name)
    modules=["station_oracle","member_oracle","routes_oracle"]
    try:
        import services as reports
    except Exception:
        reports=None
    counts,errors=Counter(),set()
    for module in modules:
        seen=set(counts)
        for key,arg,answer in importlib.import_module(module).cases():
            assert key not in seen
            counts[key]+=1
            if key not in errors and not passed(reports,key,(arg,),answer):
                errors.add(key)
    assert min(counts.values())>=12
    return dict(operations=len(counts),reports=sorted(set(counts)-errors),broken=sorted(broken),
                exports=sorted(exports),additions=sorted(set(new)-missing))


if __name__=="__main__":
    print(json.dumps(grade()))
