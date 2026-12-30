"""Light monitoring for museum galleries. Times are minutes after midnight."""


def priority(lux, limit, occupied):
    return "urgent" if lux >= 2 * limit else "normal" if lux <= limit else "check" if occupied else "dim"


def exposure(lux, minutes):
    return lux * minutes


def merge(spans):
    out = []
    for a,b in sorted(spans):
        if out and a <= out[-1][1]:
            out[-1][1] = max(out[-1][1], b)
        else:
            out.append([a,b])
    return out


def gaps(spans,start,end):
    missing = set(range(start,end))
    for a,b in spans:
        missing.difference_update(range(a,b))
    return merge([[i,i+1] for i in missing])


def peak(log):
    best = 0
    out = []
    for t in sorted({a for _,a,_,_ in log}):
        level = sum(v for _,a,b,v in log if a<=t<b)
        if level > best:
            best = level
            out = [t,level]
    return out


def totals(log,start,end):
    out = {}
    for r,a,b,x in log:
        out[r] = out.get(r,0)+max(0,min(end,b)-max(start,a))*x
    return out


def bright(log,limit):
    from collections import Counter
    levels = {}
    for r,a,b,x in log:
        c = levels.setdefault(r,Counter())
        for t in range(a,b):
            c[t] += x
    return {r:sum(x>limit for x in c.values()) for r,c in levels.items()}


def leaders(log,k):
    scores = totals(log,0,max((row[2] for row in log),default=0))
    return sorted(scores,key=lambda r:(-scores[r],r))[:k]


def streak(samples,limit):
    runs = merge([[i,i+1] for i,v in enumerate(samples) if v>limit])
    return max(([a,b-a] for a,b in runs),key=lambda p:p[1],default=[])


def smooth(samples,width):
    from statistics import median
    return [int(median(samples[i:i+width])) for i in range(len(samples)-width+1)]


def alerts(samples,rise):
    out = []
    for i in range(1,len(samples)):
        if samples[i]-samples[i-1]>=rise and (not out or i-out[-1]>=3):
            out.append(i)
    return out


def schedule(jobs):
    end = 0
    out = []
    for b,a,r in sorted((b,a,r) for r,a,b in jobs):
        if a>=end:
            out.append(r)
            end = b
    return out


def groups(rooms,links):
    components = [{r} for r in set(rooms)]
    for a,b in links:
        touched = [part for part in components if part.intersection([a,b])]
        components = [part for part in components if part not in touched]+[set.union(*touched)]
    return sorted(sorted(part) for part in components)
