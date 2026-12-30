from fractions import Fraction
from functools import lru_cache
from heapq import heappush, heappop
from itertools import combinations, permutations, zip_longest


def subsets(n):
    for k in range(n+1):
        yield from combinations(range(n),k)


def clean(n, defects):
    result, start = [], 0
    for a,b in sorted(defects):
        if start < min(n,a):
            result.append([start,min(n,a)])
        start=max(start,b)
    if start<n:
        result.append([start,n])
    return result


def panel(grid):
    best = None
    for t,b in combinations(range(len(grid)+1),2):
        for l,r in combinations(range(len(grid[0])+1),2):
            if all('#' not in row[l:r] for row in grid[t:b]):
                key = (-(b-t)*(r-l), [t,l,b,r])
                if best is None or key<best:
                    best=key
    return best and best[1]


def plaid(n, defects, width, repeat, phase):
    result=[]
    for a,b in clean(n,defects):
        x=a+(phase-a)%repeat
        while x+width<=b:
            result.append(x)
            x+=width+(-width)%repeat
    return result


def seam(n, forbidden, low, high):
    dp={0:[]}
    for i in range(1,n+1):
        if i<n and any(a<=i<b for a,b in forbidden):
            continue
        opts=[dp[x]+[i] for x in dp if low<=i-x<=high]
        if opts:
            dp[i]=min(opts,key=lambda p:(len(p),p))
    return dp[n][:-1] if n in dp else None


def bins(cap, pieces, kerf):
    @lru_cache(None)
    def pack(left):
        if not left:
            return []
        opts=[]
        for s in subsets(len(left)-1):
            group=[left[0]]+[left[i+1] for i in s]
            if sum(pieces[i] for i in group)+len(s)*kerf<=cap:
                other=pack(tuple(i for i in left if i not in group))
                if other is not None:
                    opts.append([group]+other)
        return min(opts,key=lambda p:(len(p),p),default=None)
    return pack(tuple(range(len(pieces))))


def splice(target,overlap,stock):
    opts=[]
    for s in subsets(len(stock)):
        length=sum(stock[i][0] for i in s)-(len(s)-1)*overlap
        if s and length>=target:
            opts.append((sum(stock[i][1] for i in s),length,len(s),list(s)))
    return min(opts)[-1] if opts else None


def blades(initial,jobs,costs):
    def cost(p):
        order=[initial]+[jobs[i] for i in p]
        return sum(costs[a][b] for a,b in zip(order,order[1:]))
    return min([cost(p),list(p)] for p in permutations(range(len(jobs))))


def shares(supply,demands):
    @lru_cache(None)
    def alloc(i,left):
        if i==len(demands):
            return (),[]
        choices=[]
        for n in range(max(0,left-sum(demands[i+1:])),min(left,demands[i])+1):
            fr,rest=alloc(i+1,left-n)
            choices.append((tuple(sorted((*fr,-Fraction(n,demands[i])),reverse=True)),[n]+rest))
        return min(choices)
    return alloc(0,min(supply,sum(demands)))[1]


def loom(jobs):
    opts=[]
    for s in subsets(len(jobs)):
        order=sorted(s,key=lambda i:jobs[i][0])
        if all(jobs[a][1]<=jobs[b][0] for a,b in zip(order,order[1:])):
            opts.append((-sum(jobs[i][2] for i in s),len(s),order))
    return min(opts)[-1]


def shade(edges,start,goal):
    opts=[]
    def walk(path,peak,total):
        if path[-1]==goal:
            opts.append((peak,total,len(path),path))
            return
        for a,b,d in edges:
            if b==path[-1]:
                a,b=b,a
            if a==path[-1] and b not in path:
                walk(path+[b],max(peak,d),total+d)
    walk([start],0,0)
    return min(opts)[-1] if opts else None


def finish(durations,deps):
    done={}
    while len(done)<len(durations):
        before=len(done)
        for j,t in enumerate(durations):
            pred=[i for i,k in deps if k==j]
            if all(i in done for i in pred):
                done[j]=t+max((done[i] for i in pred),default=0)
        if len(done)==before:
            return None
    return [done[i] for i in range(len(done))]


def twins(front,back):
    def key(p):
        d=[abs(w-back[j][0])+2*abs(s-back[j][1]) for (w,s),j in zip(front,p)]
        return max(d,default=0),sum(d),p
    return list(min(permutations(range(len(front))),key=key))


def bath(cap,tol,lots):
    opts=[]
    for s in subsets(len(lots)):
        w=sum(lots[i][0] for i in s)
        shades=[lots[i][1] for i in s]
        if w<=cap and (not s or max(shades)-min(shades)<=tol):
            opts.append((-sum(lots[i][2] for i in s),-w,list(s)))
    return min(opts)[-1]


def portions(units,weights):
    total=sum(weights)
    result=[units*w//total for w in weights]
    order=sorted(range(len(weights)),key=lambda i:-(units*weights[i]%total))
    for i in order[:units-sum(result)]:
        result[i]+=1
    return result


def depot(deliveries):
    if deliveries:
        costs={x:sum(abs(x-y)*w for y,w in deliveries) for x,_ in deliveries}
        low=min(costs.values())
        best=[x for x in costs if costs[x]==low]
        return [min(best),max(best),low]


def shrink(target,stages):
    for p,q,trim in reversed(stages):
        target=((target+trim)*q+p-1)//p
    return target


def repairs(faults,patches):
    opts=[]
    for s in subsets(len(patches)):
        if all(any(patches[i][0]<=f<patches[i][1] for i in s) for f in faults):
            opts.append((sum(patches[i][2] for i in s),len(s),list(s)))
    return min(opts)[-1] if opts else None


def carousel(n,bookings):
    load=[0]*n
    for start,length,w in bookings:
        for i in range(length):
            load[(i+start)%n]+=w
    peak=max(load)
    def run(i):
        return next((j for j in range(n) if load[(i+j)%n]!=peak),n)
    count,start=min((-run(i),i) for i in range(n))
    return [peak,start,-count]


def queue(head,requests):
    opts=[]
    for p in permutations(range(len(requests))):
        x,t=head,0
        for i in p:
            y,d=requests[i]
            t+=abs(x-y)
            x=y
            if t>d:
                break
        else:
            opts.append((t,list(p)))
    return min(opts)[-1] if opts else None


def reconcile(planned,actual):
    @lru_cache(None)
    def match(i,j):
        if i==len(planned) or j==len(actual):
            return []
        opts=[match(i+1,j),match(i,j+1)]
        if planned[i]==actual[j]:
            opts.append([[i,j]]+match(i+1,j+1))
        return min(opts,key=lambda p:(-len(p),p))
    return match(0,0)


def recipe(orders,rules):
    raw={}
    def add(m,count,active):
        if not count:
            return
        if m in active:
            raise ValueError
        if m in rules:
            for x,q in rules[m]:
                add(x,count*q,active|{m})
        else:
            raw[m]=raw.get(m,0)+count
    try:
        for m,count in orders:
            add(m,count,set())
        return raw
    except ValueError:
        return None


def trolley(grid):
    start=next((i,row.index('S')) for i,row in enumerate(grid) if 'S' in row)
    heap=[(0,0,'',*start)]
    seen=set()
    while heap:
        cost,n,path,r,c=heappop(heap)
        if (r,c) in seen:
            continue
        seen.add((r,c))
        if grid[r][c]=='E':
            return [cost,path]
        for d,x,y in [('D',r+1,c),('L',r,c-1),('R',r,c+1),('U',r-1,c)]:
            if 0<=x<len(grid) and 0<=y<len(grid[0]) and grid[x][y]!='#':
                ch=grid[x][y]
                heappush(heap,(cost+(int(ch) if ch.isdigit() else 0),n+1,path+d,x,y))


def folds(strip,cuts):
    for k in cuts:
        strip=[a+b for a,b in zip_longest(reversed(strip[:k]),strip[k:],fillvalue=0)]
    return strip[:]


def stencil(fabric,pattern):
    opts=[]
    for deg in range(0,360,90):
        h,w=len(pattern),len(pattern[0])
        for i in range(len(fabric)-h+1):
            for j in range(len(fabric[0])-w+1):
                mismatch=sum(fabric[i+x][j+y]!=pattern[x][y] for x in range(h) for y in range(w))
                opts.append([mismatch,deg,i,j])
        pattern=[''.join(col) for col in zip(*pattern[::-1])]
    return min(opts,default=None)



def dryer(jobs):
    def schedule(order):
        washed=dried=total=0
        for i in order:
            wash,dry=jobs[i]
            washed+=wash
            dried=max(washed,dried)+dry
            total+=dried
        return [dried,total,list(order)]
    return min(schedule(p) for p in permutations(range(len(jobs))))


def rush(jobs):
    def schedule(order):
        finish=penalty=0
        for i in order:
            release,duration,due,weight=jobs[i]
            finish=max(finish,release)+duration
            penalty+=weight*max(0,finish-due)
        return [penalty,finish,list(order)]
    return min(schedule(p) for p in permutations(range(len(jobs))))


def roster(limits,eligible):
    @lru_cache(None)
    def assign(i,last,counts):
        if i==len(eligible):
            return sum(x*x for x in counts),[]
        opts=[]
        for w in eligible[i]:
            if last!=w and counts[w]<limits[w]:
                updated=counts[:w]+(counts[w]+1,)+counts[w+1:]
                rest=assign(i+1,w,updated)
                if rest is not None:
                    opts.append((rest[0],[w]+rest[1]))
        return min(opts,default=None)
    result=assign(0,None,(0,)*len(limits))
    return result and result[1]


def mixer(target,supplies):
    @lru_cache(None)
    def blend(i,r,b):
        if i==len(supplies):
            return (0,0,[]) if r==b==0 else None
        x,y,c,limit=supplies[i]
        opts=[]
        for n in range(limit+1):
            if n*x<=r and n*y<=b:
                rest=blend(i+1,r-n*x,b-n*y)
                if rest is not None:
                    opts.append((rest[0]+n*c,rest[1]+n,[n]+rest[2]))
        return min(opts,default=None)
    result=blend(0,*target)
    return result and result[2]


def pipes(limits,edges):
    opts=[]
    for chosen in combinations(range(len(edges)),len(limits)-1):
        degree=[0]*len(limits)
        component=list(range(len(limits)))
        cost=0
        for i in chosen:
            a,b,c=edges[i]
            degree[a]+=1
            degree[b]+=1
            if degree[a]>limits[a] or degree[b]>limits[b] or component[a]==component[b]:
                break
            component=[component[a] if label==component[b] else label for label in component]
            cost+=c
        else:
            opts.append((cost,list(chosen)))
    return min(opts)[1] if opts else None


def bundles(weights,count):
    if not weights or not count:
        return [] if not weights and not count else None
    opts=[]
    for cuts in combinations(range(1,len(weights)),count-1):
        loads=[sum(weights[a:b]) for a,b in zip((0,)+cuts,cuts+(len(weights),))]
        opts.append((max(loads),sum(w*w for w in loads),list(cuts)))
    return min(opts)[-1] if opts else None


def stockroom(capacity,requests):
    @lru_cache(None)
    def serve(i,rack):
        if i==len(requests):
            return [0,[]]
        code=requests[i]
        if code in rack:
            return serve(i+1,rack)
        opts=[]
        for old in sorted(rack) if len(rack)==capacity else [None]:
            fetches,evicted=serve(i+1,(rack-{old})|{code})
            opts.append([1+fetches,([old] if old is not None else [])+evicted])
        return min(opts)
    return serve(0,frozenset())


def crane(stacks,target):
    from collections import deque
    if sorted(''.join(stacks))!=sorted(''.join(target)):
        return None
    todo=deque([(tuple(stacks),[])])
    seen={tuple(stacks)}
    while todo:
        state,moves=todo.popleft()
        if state==tuple(target):
            return moves
        for a,b in permutations(range(len(state)),2):
            if state[a]:
                updated=list(state)
                updated[b]+=state[a][-1]
                updated[a]=state[a][:-1]
                nxt=tuple(updated)
                if nxt not in seen:
                    seen.add(nxt)
                    todo.append((nxt,moves+[[a,b]]))


QUERIES={f.__name__:f for f in (clean,panel,plaid,seam,bins,splice,blades,shares,loom,shade,finish,twins,bath,portions,depot,shrink,repairs,carousel,queue,reconcile,recipe,trolley,folds,stencil,dryer,rush,roster,mixer,pipes,bundles,stockroom,crane)}


def query(name,data):
    if name in QUERIES:
        return QUERIES[name](*data)


def cases():
    return {
        'clean': [[5,[]],[9,[[-1,2],[3,6],[6,8]]],[9,[[8,10],[0,2],[1,3]]],[8,[[-2,11]]],[10,[[-3,-1],[12,17],[1,4],[2,3],[7,9]]]],
        'panel': [[['#']],[['..#..']],[['..#.','....','#...']],[['.#.','.#.','...']],[['..','..','.#','.#']]],
        'plaid': [[5,[],2,3,1],[5,[],6,1,0],[17,[[4,5],[11,13]],3,2,1],[12,[[2,4]],4,2,0],[25,[[-1,2],[19,25]],2,5,3]],
        'seam': [[8,[],2,5],[7,[[3,5]],3,4],[6,[[0,8]],3,6],[14,[[4,6],[8,9]],3,5],[11,[],4,5]],
        'bins': [[5,[],1],[4,[5],0],[10,[6,4,4,6],0],[10,[5,4,5,4,2],1],[11,[4,3,3,2,2,1],1]],
        'splice': [[8,1,[]],[8,2,[[5,1],[4,1]]],[8,1,[[5,2],[4,1],[9,3]]],[6,0,[[6,2],[3,1],[3,1]]],[10,2,[[6,1],[6,1],[6,1],[12,1]]]],
        'blades': [[0,[],[[0]]],[1,[0,1,0],[[0,3],[1,0]]],[0,[2,1,2,0],[[0,5,3],[1,0,1],[2,3,0]]],[0,[1,0,1],[[0,0],[0,0]]],[2,[1,2,1,0,2],[[0,1,4],[2,0,3],[8,1,0]]]],
        'shares': [[0,[1,2]],[8,[1,3]],[2,[2,2,2]],[5,[1,2,4,5]],[11,[7,8,3,2,1]]],
        'loom': [[[]],[[[2,4,2],[0,2,3],[0,4,5]]],[[[5,8,5],[1,4,7],[3,6,9]]],[[[1,2,3],[1,2,3],[2,3,2]]],[[[0,3,4],[3,6,6],[1,5,11],[6,9,3]]]],
        'shade': [[[],'a','a'],[[],'a','b'],[[['b','a',3],['b','c',3],['a','c',4]],'a','c'],[[['a','c',1],['a','b',1],['c','d',2],['d','b',2]],'a','d'],[[['a','c',0],['c','b',1],['b','a',1]],'a','b']],
        'finish': [[[],[]],[[3,2,5],[[2,0],[0,1]]],[[3,5,1,2],[[0,2],[1,2],[2,3]]],[[2,1],[[1,1]]],[[1,2,3],[[1,2],[2,1]]]],
        'twins': [[[],[]],[[[4,3]],[[2,7]]],[[[1,2],[3,1]],[[3,1],[1,2]]],[[[1,2],[1,2]],[[4,3],[2,1]]],[[[8,1],[4,6],[2,5]],[[2,3],[6,3],[9,8]]]],
        'bath': [[3,1,[]],[5,0,[[2,1,2],[3,1,2],[5,2,4]]],[8,3,[[6,1,5],[4,4,4],[4,7,3]]],[3,2,[[4,1,6],[2,2,0]]],[9,1,[[3,1,5],[2,2,4],[5,3,6],[7,2,7]]]],
        'portions': [[0,[3]],[2,[1,1,1]],[11,[2,3,5]],[13,[1,2,5,7]],[10000000000000003,[2,2,2,1]]],
        'depot': [[[]],[[[5,1]]],[[[-3,2],[8,2]]],[[[1,2],[1,3],[4,4]]],[[[7,1],[2,3],[9,2],[1,1]]]],
        'shrink': [[1,[]],[5,[[2,3,1]]],[3,[[1,1,2],[3,4,1]]],[11,[[7,8,1],[2,3,0],[9,10,2]]],[9999999999999999,[[2,7,4]]]],
        'repairs': [[[],[]],[[2],[[0,2,1]]],[[1,3],[[1,2,1],[3,4,1],[0,5,2]]],[[0,1,3],[[0,2,4],[1,4,2],[0,1,1]]],[[2,2,4],[[0,5,0],[2,5,0]]]],
        'carousel': [[4,[]],[1,[[0,1,3]]],[7,[[5,4,3],[2,2,3]]],[8,[[6,4,1],[7,3,2],[3,3,3]]],[5,[[2,5,7],[4,3,2]]]],
        'queue': [[0,[]],[0,[[4,3]]],[3,[[6,6],[0,9]]],[0,[[2,9],[-2,9],[1,5]]],[1,[[1,0],[1,0],[5,4],[-2,12]]]],
        'reconcile': [[[],[]],[['a'],['b']],[list('aba'),list('baa')],[list('abbac'),list('aabc')],[list('xyxyx'),list('yxyxy')]],
        'recipe': [[[],{}],[[['a',2],['x',4]],{'a':[['b',2],['x',3]],'b':[['x',2]]}],[[['a',1]],{'a':[['a',1]]}],[[['b',2],['c',0]],{'b':[],'c':[['c',2]]}],[[['z',3]],{'z':[['z',0],['y',5]]}]],
        'trolley': [[['SE']],[['S#E']],[['S9E','011']],[['S00','000','00E']],[['0#S','020','E00']]],
        'folds': [[[],[]],[[1,2,3],[1]],[[1,2,3,4],[3]],[[3,1,2,1,5,7],[4,2,1]],[[2,2,3,4,1],[1,3]]],
        'stencil': [[['.'],['##']],[['#..','...'],['.#']],[['..#','##.'],['.#','#.']],[['.#','##'],['##','#.']],[['...','...'],['#','#','#']]],
        'dryer': [[[]],[[[4,2],[1,5],[3,1]]],[[[2,2],[2,2],[2,2]]],[[[4,1],[3,4],[1,2],[2,3]]],[[[2,6],[5,4],[1,7],[1,2],[3,4]]]],
        'rush': [[[]],[[[0,5,5,1],[1,1,2,8]]],[[[3,2,8,2],[0,4,9,1]]],[[[0,2,1,3],[0,2,1,3],[0,1,5,1]]],[[[4,3,5,6],[0,5,4,2],[1,2,5,4],[0,2,1,0]]]],
        'roster': [[[2,3],[]],[[3],[[0],[0]]],[[2,2,2],[[1,0],[2,1],[0,2]]],[[1,2,1],[[0,1],[2],[0,1],[0]]],[[3,3,3],[[2,1,0],[1,0],[0,2],[1,2],[0,1]]]],
        'mixer': [[[0,0],[[1,1,0,3]]],[[3,2],[[2,1,1,3],[0,1,1,2]]],[[4,4],[[1,1,2,4],[2,2,4,2]]],[[2,1],[[2,1,2,1],[2,1,2,1]]],[[7,5],[[1,0,1,4],[0,1,3,4],[2,1,3,3],[1,2,4,2]]]],
        'pipes': [[[0],[]],[[1,1,1],[[0,1,2],[1,2,3]]],[[1,2,2,1],[[0,1,1],[0,2,1],[0,3,1],[1,2,4],[2,3,3]]],[[2,2,2],[[0,1,0],[0,1,0],[1,2,1],[2,0,1]]],[[3,3,3,3],[[0,1,1],[1,2,2],[2,0,3]]]],
        'bundles': [[[],0],[[1,2],3],[[1,1,1,1,1],2],[[9,1,2,1,3],3],[[4,2,3,6,2,5,1],4]],
        'stockroom': [[2,[]],[1,list('aaabba')],[2,list('bacab')],[2,list('bacd')],[3,list('abdcbada')]],
        'crane': [[['','',''],['','','']],[['A','B',''],['A','','C']],[['AB','',''],['BA','','']],[['AB','A','C'],['CA','B','A']],[['BAC','','DE',''],['E','DB','','AC']]],
    }
