"""Independent crew and row checks for held-out inputs."""
import itertools
from collections import Counter, defaultdict
import random


def lanes(row):
    n=len(row)
    runs=[]
    i=0
    for value, group in itertools.groupby(row):
        j=i+len(list(group))
        runs.append((i,j,value))
        i=j
    spans=[(i,j,sum(row[i:j])) for i in range(n) for j in range(i+1,n+1)]
    # flush | Give (start, stop, value) for each constant run of at least three trees yielding greater than zero.
    yield "flush", [(i,j,v) for i,j,v in runs if v and j-i>=3]
    # dry | Give the start of every zero run immediately preceded and followed by values of at least three.
    yield "dry", [i for i,j,v in runs if v==0 and i and j<n and min(row[i-1],row[j])>=3]
    # changes | Give (index, signed change) for changes of magnitude at least four since the preceding tree.
    yield "changes", [(i,row[i]-row[i-1]) for i in range(1,n) if abs(row[i]-row[i-1])>=4]
    # thinning | Give indices where a positive yield is strictly below half the mean of the nearest two trees on either side, requiring four neighbours.
    yield "thinning",[i for i in range(2,n-2) if 0<8*row[i]<sum(row[i-2:i])+sum(row[i+1:i+3])]
    # valleys | Give (start, stop) of constant runs strictly below the immediately adjacent yields on both sides. Both must exist.
    yield "valleys",[(i,j) for i,j,v in runs if i and j<n and min(row[i-1],row[j])>v]
    # seasons | Give (start, stop, gain) for maximal strictly rising runs of at least three trees. Gain is last minus first.
    increase=[]
    i=0
    for j in range(1,n+1):
        if j==n or row[j]<=row[j-1]:
            if j-i>=3:
                increase.append((i,j,row[j-1]-row[i]))
            i=j
    yield "seasons",increase
    # train | Give the shortest (start, stop) reaching at least 15 in total. Break ties by earlier start, None if impossible.
    yield "train",min(((i,j) for i,j,s in spans if s>=15),key=lambda p:(p[1]-p[0],p[0]),default=None)
    # stretch | Give the maximum length of an interval where the maximum and minimum differ by at most two. Use 0 for an empty row.
    yield "stretch",max((j-i for i,j,s in spans if max(row[i:j])-min(row[i:j])<=2),default=0)
    # mirrored | Give the longest palindromic (start, stop) with at least two distinct yields. Break ties by earlier start, None if absent.
    yield "mirrored",min(((i,j) for i,j,s in spans if row[i:j]==row[i:j][::-1] and len(set(row[i:j]))>1),key=lambda p:(p[0]-p[1],p[0]),default=None)
    # rotate | Give the smallest left rotation amount placing a minimum first and a maximum last. None if impossible.
    yield "rotate",next((i for i,v in enumerate(row) if v==min(row) and row[i-1]==max(row)),None)
    # grouped | Give (value, number of runs, longest run length) for each yield appearing in at least two constant runs, sorted by value.
    groups=defaultdict(list)
    for i,j,v in runs:
        groups[v].append(j-i)
    yield "grouped",[(v,len(g),max(g)) for v,g in sorted(groups.items()) if len(g)>=2]
    # refill | Give (zero index, nearest positive index) for each zero if any yield is positive. Earlier tree breaks a tie.
    good=[i for i,v in enumerate(row) if v]
    yield "refill",[(i,min(good,key=lambda j:(abs(j-i),j))) for i,x in enumerate(row) if x==0 and good]
    # swaps | Count pairs i < j with first yield at least twice the second and both positive.
    yield "swaps",sum(a>=2*b>0 for a,b in itertools.combinations(row,2))
    # basket | Give (start, stop, total) of each basket, closing as soon as running total reaches ten. Discard any unfinished final basket.
    filled=[]
    i=s=0
    for j,v in enumerate(row,1):
        s+=v
        if s>=10:
            filled.append((i,j,s))
            i=j
            s=0
    yield "basket",filled
    # stairs | Give the maximum total from any selection of non-adjacent trees, 0 on empty.
    a=b=0
    for v in row:
        a,b=b,max(b,a+v)
    yield "stairs",b
    # balance | Give all cut positions between trees at which total yield on the left equals total yield on the right. Both sides nonempty.
    yield "balance",[i for i in range(1,n) if sum(row[:i])==sum(row[i:])]
    # stride | Give (step, index, sum) for steps 2,3,4. For each step find the residue class of indices with greatest sum, preferring smaller residue. Use 0 for empty sums. Index is the residue.
    stride=[]
    for d in (2,3,4):
        k=max(range(d),key=lambda i:sum(row[i::d]))
        stride.append((d,k,sum(row[k::d])))
    yield "stride",stride
    # excess | Give (index, excess) where the tree yields more than the upper median of the preceding four. Require all four.
    yield "excess",[(i,row[i]-u) for i in range(4,n) if row[i]>(u:=sorted(row[i-4:i])[2])]
    # buckets | Give (yield, indices) for yields occurring exactly twice, ordered by second occurrence. Indices are ascending lists.
    freq=Counter(row)
    yield "buckets",sorted(((v,[i for i,x in enumerate(row) if x==v]) for v in freq if freq[v]==2),key=lambda p:p[1][1])
    # bridge | For each zero, give (index, gain) where gain equals the smaller of the highest yield strictly left and highest strictly right. Skip missing sides or zero gain.
    yield "bridge",[(i,d) for i,x in enumerate(row) if x==0 and 0<i<n-1 and (d:=min(max(row[:i]),max(row[i+1:])))]
    # ramp | Give (index, next index) to the first strictly greater yield to the right for each tree that has one.
    yield "ramp",[(i,j) for i,x in enumerate(row) if (j:=next((k for k in range(i+1,n) if row[k]>x),None)) is not None]
    # markers | Give each index with a positive yield that is a strict record high scanning either direction. Count once and sort ascending.
    yield "markers",[i for i,v in enumerate(row) if v>min(max(row[:i],default=0),max(row[i+1:],default=0))]
    # bands | Count intervals of length at least three with total divisible by five and no zero.
    yield "bands",sum(j-i>=3 and s%5==0 and 0 not in row[i:j] for i,j,s in spans)
    # returners | Give (yield, first index, last index) for every yield whose first and last occurrences enclose at least two other distinct yields. Order by first occurrence.
    yield "returners",[(v,i,j) for v in freq for i,j in [(row.index(v),n-1-row[::-1].index(v))] if len(set(row[i:j])-{v})>=2]


def crew(log):
    active={}
    shifts=[]
    ignored=[]
    transitions=[]
    sizes=[]
    minutes=Counter()
    first={}
    calls=Counter()
    simultaneous=defaultdict(set)
    for i,(minute,worker,action) in enumerate(log):
        first.setdefault(worker,i)
        simultaneous[minute].add(worker)
        calls[worker]+=1
        if action=="in" and worker not in active:
            active[worker]=i
            transitions.append(i)
        elif action=="out" and worker in active:
            start=active.pop(worker)
            shifts.append((worker,start,i,minute-log[start][0]))
            transitions.append(i)
        else:
            ignored.append(i)
        sizes.append(len(active))
        if i+1<len(log):
            for worker_id in active:
                minutes[worker_id]+=log[i+1][0]-minute
    done=defaultdict(list)
    for k,i,j,t in shifts:
        done[k].append((i,j,t))
    # open | List (worker, start index) for still open shifts, by start index.
    yield "open",sorted(active.items(),key=lambda x:x[1])
    # closed | Give (worker, duration) per completed shift in closing order.
    yield "closed",[(k,d) for k,i,j,d in shifts]
    # noise | List each ignored event index.
    yield "noise",ignored
    # refusals | List (worker, count) of ignored out events per affected worker. Sort by worker.
    yield "refusals",sorted(Counter(log[i][1] for i in ignored if log[i][2]=="out").items())
    # double | List (worker, valid start index, duplicate index) for each ignored in event.
    yield "double",[(k,max(j for j in transitions if j<i and log[j][1]==k),i) for i in ignored for _,k,a in [log[i]] if a=="in"]
    # wages | List (worker, amount) by worker for everyone with a completed shift. Each completed shift costs 3 per minute for up to five minutes then 5 per extra minute.
    yield "wages",[(k,sum(d*3+max(d-5,0)*2 for i,j,d in done[k])) for k in sorted(done)]
    # minutes | List (worker, minutes worked) including unfinished time through last event. Include every seen worker. Sort by decreasing minutes then worker.
    yield "minutes",sorted([(k,minutes[k]) for k in first],key=lambda r:(-r[1],r[0]))
    # streak | Give the longest consecutive sequence length of ignored events, 0 if none.
    yield "streak",max((len(list(g)) for yes,g in itertools.groupby(range(len(log)),key=lambda i:i in ignored) if yes),default=0)
    # returned | List (worker, next start index, break minutes) for each valid return after an earlier shift closed, by return index.
    breaks=[]
    for i in transitions:
        t,k,a=log[i]
        ends=[j for x,j,_ in done.get(k,[]) if j<i]
        if a=="in" and ends:
            breaks.append((k,i,t-log[max(ends)][0]))
    yield "returned",breaks
    # short | List workers whose every completed shift lasted fewer than five minutes. At least two completed shifts required. Sort by worker.
    yield "short",sorted(k for k,g in done.items() if len(g)>=2 and max(d for i,j,d in g)<5)
    # attendance | List indices of valid events which increase the number present to a new positive record.
    yield "attendance",[i for i,x in enumerate(sizes) if x>max(sizes[:i],default=0)]
    # peak | Give (start, end, count) of the earliest positive-length gap between consecutive events with maximal active count. Require positive count, None if absent.
    gaps=[(x[0],y[0],s) for x,y,s in zip(log,log[1:],sizes) if x[0]<y[0]]
    yield "peak",max((g for g in gaps if g[2]),key=lambda g:g[2],default=None)
    # unstaffed | Give total minutes with nobody present between first and last event.
    yield "unstaffed",sum(y-x for x,y,n in gaps if n==0)
    # meetings | List (minute, sorted list of workers) for minutes with events from at least two different workers, including ignored events.
    yield "meetings",[(t,sorted(workers)) for t,workers in simultaneous.items() if len(workers)>=2]
    # unpaid | Give (worker, since minute, elapsed minutes) for still open shifts lasting at least four minutes through the final event. Sort by worker.
    yield "unpaid",sorted((k,log[i][0],d) for k,i in active.items() if (d:=log[-1][0]-log[i][0])>=4)
    # fastest | Give (worker, start index, end index) of shortest positive completed shift. Earliest start breaks ties, None when absent.
    best=min((r for r in shifts if r[-1]),key=lambda r:(r[-1],r[1]),default=None)
    yield "fastest",best[:3] if best else None
    # gaps | Return (worker, largest break in minutes) including breaks of length zero. Workers with at least one valid return only, sort by worker.
    yield "gaps",[(k,max(d for w,i,d in breaks if w==k)) for k in sorted({w for w,i,d in breaks})]
    # payroll | Give total minutes payable rounding each completed shift duration up to a multiple of five. A zero duration costs nothing.
    yield "payroll",sum(((d+4)//5)*5 for _,i,j,d in shifts)
    # abandon | List workers with events but no valid in event in order of first appearance.
    yield "abandon",[k for k in first if k not in active and k not in done]
    # split | List (worker, shift count) for workers with at least two shift starts including open shifts. Sort by decreasing count then worker.
    yield "split",sorted([(k,n) for k in first if (n:=len(done.get(k,[]))+(k in active))>=2],key=lambda p:(-p[1],p[0]))
    # pairs | List (worker1, worker2, total overlap in minutes) across completed shifts only for each distinct pair with positive overlap. Lexicographic worker order within pairs and across rows.
    pairs=[]
    for k,l in itertools.combinations(sorted(done),2):
        total=sum(max(0,min(log[j][0],log[y][0])-max(log[i][0],log[x][0])) for i,j,d in done[k] for x,y,_ in done[l])
        if total:
            pairs.append((k,l,total))
    yield "pairs",pairs
    # solo | Count total minutes when exactly one worker is present.
    yield "solo",sum(y-x for x,y,n in gaps if n==1)
    # ratio | Give (worker, ignored count, event count) for the highest fraction of ignored events. Ties go to earliest appearance, None on empty.
    bad=Counter(log[i][1] for i in ignored)
    winner=max(first,key=lambda k:bad[k]/calls[k],default=None)
    yield "ratio",None if winner is None else (winner,bad[winner],calls[winner])
    # resets | List (index, number of distinct workers in the spell) for valid out events that empty the crew. Each spell starts at the first valid in after the previous emptying. Count only valid participants.
    spell=set()
    resets=[]
    for i in transitions:
        spell.add(log[i][1])
        if sizes[i]==0:
            resets.append((i,len(spell)))
            spell=set()
    yield "resets",resets


def cases():
    rng=random.Random(389052)
    rows=[[],[0],[8],[5,5,5,5],[3,0,0,4,1,1,0,1,1,4,0,0,3],[4,5,0,0,8,6,3,0,0,0,5],
          [0,1,2,3,4,0,5,0,4,3,2,1,0],[1,1,1,2,2,2,3,3,3,0,1]]
    rows.extend([rng.randrange(10) for _ in range(n)] for n in range(5,29))
    for row in rows:
        for key,result in lanes(row):
            yield "lane_"+key,row.copy(),result
    logs=[[],[(1,"a","out")],[(2,"a","in"),(2,"a","out"),(3,"a","in"),(5,"a","out")]]
    for n in range(8,40):
        t=0
        logs.append([((t:=t+rng.randrange(5)),rng.choice("abcd"),rng.choice(("in","out"))) for _ in range(n)])
    for log in logs:
        for key,result in crew(log):
            yield "crew_"+key,log.copy(),result
