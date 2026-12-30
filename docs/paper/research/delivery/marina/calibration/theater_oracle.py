from collections import Counter, defaultdict
from itertools import combinations, groupby
from random import Random
from copy import deepcopy


def groups(rows, key):
    out = defaultdict(list)
    for row in rows:
        out[key(row)].append(row)
    return out


def streaks(values):
    return [(k, len(list(g))) for k, g in groupby(values)]


def bookings(rows):
    """Box office

Input is a list of orders in purchase order. Each order is a list
`[buyer, show, count, price, returned]`. Buyer and show are string IDs.
Count is a positive ticket quantity. Price is a positive integer per ticket.
Returned is a count from zero through count. Live orders have positive
remaining quantity. Sales and spend use remaining tickets unless specified.
Buyer and show groups include fully returned orders unless filtered.
"""
    a = [(b,s,n,p,r,n-r,(n-r)*p) for b,s,n,p,r in rows]
    buyers = groups(a,lambda x:x[0])
    shows = groups(a,lambda x:x[1])
    live = [x for x in a if x[5]]
    pairs = groups(live,lambda x:x[:2])
    revenue = lambda g:sum(x[6] for x in g)
    qty = lambda g:sum(x[5] for x in g)
    # headliners | For each show with live orders give [show,buyer,spend] for the buyer spending most there. Break ties by earliest live order there.
    result = []
    for s,g in shows.items():
        bs = groups([x for x in g if x[5]],lambda x:x[0])
        if bs:
            b = max(bs,key=lambda b:revenue(bs[b]))
            result.append([s,b,revenue(bs[b])])
    yield 'headliners', sorted(result)
    # patrons | Return [buyer,distinct live shows,spend] for buyers with at least two live shows. Sort by descending shows then descending spend then buyer.
    counts = Counter(b for b,s in pairs)
    yield 'patrons', sorted([[b,c,revenue(buyers[b])] for b,c in counts.items() if c>=2],key=lambda x:(-x[1],-x[2],x[0]))
    # exchanges | Within each buyer count transitions between different consecutive live shows. Give [from,to,count] pooled across buyers.
    c = Counter()
    for g in buyers.values():
        ss = [x[1] for x in g if x[5]]
        c.update((s,t) for s,t in zip(ss,ss[1:]) if s!=t)
    yield 'exchanges', sorted([s,t,n] for (s,t),n in c.items())
    # midpoint | For each live show report [show,index] of the first order reaching at least half its final sales revenue cumulatively.
    total = Counter()
    found = {}
    for i,x in enumerate(a):
        s=x[1]
        total[s]+=x[6]
        if total[s] and total[s]*2>=revenue(shows[s]):
            found.setdefault(s,i)
    yield 'midpoint', sorted([s,i] for s,i in found.items())
    # markdown | Each buyer pays full price on their first five remaining tickets across all shows. Each later ticket earns a rebate of price divided by four rounded down per ticket. Give [buyer,total rebate] including zeros.
    result=[]
    for b,g in buyers.items():
        prices=[x[3] for x in g for _ in range(x[5])]
        result.append([b,sum(p//4 for p in prices[5:])])
    yield 'markdown', sorted(result)
    # comeback | Return [buyer,index] for each fully returned order whose next order by that buyer is live at a different show. Index the fully returned order.
    prev={}
    result=[]
    for i,x in enumerate(a):
        b,s=x[:2]
        if b in prev and not a[prev[b]][5] and x[5] and a[prev[b]][1]!=s:
            result.append([b,prev[b]])
        prev[b]=i
    yield 'comeback', sorted(result)
    # medians | Give [show,lower median remaining ticket price,number of remaining tickets strictly above it] for shows with sales. Weight by quantity.
    result=[]
    for s,g in shows.items():
        pp=sorted(x[3] for x in g for _ in range(x[5]))
        if pp:
            m=pp[(len(pp)-1)//2]
            result.append([s,m,sum(p>m for p in pp)])
    yield 'medians', sorted(result)
    # pairings | For each unordered pair of different live shows sharing a live buyer give [smaller show,larger show,shared buyer count,sum of the smaller of each shared buyer's two remaining quantities].
    result=[]
    for s,t in combinations(sorted(shows),2):
        shared=[b for b in buyers if (b,s) in pairs and (b,t) in pairs]
        if shared:
            result.append([s,t,len(shared),sum(min(qty(pairs[b,s]),qty(pairs[b,t])) for b in shared)])
    yield 'pairings', result
    # overflow | Each show accepts whole live orders up to 14 tickets total. Skip any order that would exceed capacity and continue. Return [index,remaining capacity before rejection] for each rejected order.
    used=Counter()
    result=[]
    for i,x in enumerate(a):
        s=x[1]
        if used[s]+x[5]>14:
            result.append([i,14-used[s]])
        else:
            used[s]+=x[5]
    yield 'overflow', result
    # runs | For each buyer give [buyer,show,length] of their longest consecutive run of one show after removing fully returned orders and other buyers. Earliest run wins. Omit buyers with no live orders.
    result=[]
    for b,g in buyers.items():
        runs=streaks(x[1] for x in g if x[5])
        if runs:
            result.append([b,*max(runs,key=lambda x:x[1])])
    yield 'runs', sorted(result)
    # bands | Give [price,total remaining quantity,distinct live buyers] per live price. Order by decreasing revenue then increasing price.
    result=[[p,qty(g),len(set(x[0] for x in g))] for p,g in groups(live,lambda x:x[3]).items()]
    yield 'bands', sorted(result,key=lambda x:(-x[0]*x[1],x[0]))
    # repricing | For each live order cheaper per ticket than the previous live order of that buyer for that show give [index,savings on current remaining quantity at the price difference].
    last={}
    result=[]
    for i,x in enumerate(a):
        if x[5]:
            k=x[:2]
            if last.get(k,0)>x[3]:
                result.append([i,(last[k]-x[3])*x[5]])
            last[k]=x[3]
    yield 'repricing', result
    # credits | For each buyer apply all prior unused refund money to each order's original gross cost, then credit this order's returns at its price. Give [buyer,total cash paid,unused credit].
    result=[]
    for b,g in buyers.items():
        cash=credit=0
        for _,_,n,p,r,*_ in g:
            cash+=max(0,n*p-credit)
            credit=max(0,credit-n*p)+p*r
        result.append([b,cash,credit])
    yield 'credits', sorted(result)
    # loss_rank | Give [show,refunded money,gross money before refunds] sorted by decreasing exact ratio of refunded to gross then decreasing gross then show.
    from fractions import Fraction
    result=[[s,sum(x[3]*x[4] for x in g),sum(x[2]*x[3] for x in g)] for s,g in shows.items()]
    yield 'loss_rank', sorted(result,key=lambda x:(-Fraction(x[1],x[2]),-x[2],x[0]))
    # short_list | For each show choose the shortest prefix of buyers ranked by decreasing spend there then buyer ID needed to cover at least 70 percent of show sales. Return [show,list of chosen buyers in rank order] including empty lists.
    result=[]
    for s,g in shows.items():
        d=groups(g,lambda x:x[0])
        need=7*revenue(g)
        chosen=[]
        for b in sorted(d,key=lambda b:(-revenue(d[b]),b)):
            if need<=0:
                break
            chosen.append(b)
            need-=revenue(d[b])*10
        result.append([s,chosen])
    yield 'short_list', sorted(result)
    # milestones | Each time a buyer's cumulative remaining quantity crosses a positive multiple of five give [index,multiple,buyer]. Include every multiple reached on an order.
    sold=Counter()
    result=[]
    for i,x in enumerate(a):
        b=x[0]
        start=sold[b]//5
        sold[b]+=x[5]
        result.extend([i,5*j,b] for j in range(start+1,sold[b]//5+1))
    yield 'milestones', result
    # third_free | Pool each buyer's remaining tickets separately by show. Sort each pool by descending price and comp every third ticket. Return [buyer,show,total comp value] for pools with at least one comp.
    yield 'third_free', sorted([b,s,sum(sorted((x[3] for x in g for _ in range(x[5])),reverse=True)[2::3])] for (b,s),g in pairs.items() if qty(g)>=3)
    # loyal | Give [buyer,first live show,number of later live orders there after the first intervening different live show] for buyers with a positive such count.
    result=[]
    for b,g in buyers.items():
        r=streaks(x[1] for x in g if x[5])
        if r:
            s=r[0][0]
            n=sum(n for t,n in r[1:] if t==s)
            if n:
                result.append([b,s,n])
    yield 'loyal', sorted(result)
    # batches | Partition each show's live orders into consecutive batches of three orders. Ignore incomplete tails. Report [show,batch index,revenue] for each show's highest revenue complete batch. Earliest wins.
    result=[]
    for s,g in groups(live,lambda x:x[1]).items():
        v=[revenue(g[i:i+3]) for i in range(0,len(g)-2,3)]
        if v:
            result.append([s,v.index(max(v)),max(v)])
    yield 'batches', sorted(result)
    # spread | Give [buyer,minimum price,maximum price,number of shows with a live order at either extreme] for buyers paying at least two different live prices.
    result=[]
    for b,g in groups(live,lambda x:x[0]).items():
        pp=[x[3] for x in g]
        l,h=min(pp),max(pp)
        if l<h:
            result.append([b,l,h,len({x[1] for x in g if x[3] in (l,h)})])
    yield 'spread', sorted(result)
    # windfall | Give [index,amount above earlier record] for live orders beating the previous largest single live sale for that show. Exclude the first live order per show.
    peak={}
    result=[]
    for i,x in enumerate(a):
        s=x[1]
        if x[5] and x[6]>peak.get(s,0):
            if s in peak:
                result.append([i,x[6]-peak[s]])
            peak[s]=x[6]
    yield 'windfall',result
    # first_wave | Give [show,buyer,revenue] per show for the buyer making its first live order. Count only that buyer's live sales there before another buyer's first live order there.
    result=[]
    for s,g in groups(live,lambda x:x[1]).items():
        b=g[0][0]
        result.append([s,b,revenue(next(groupby(g,lambda x:x[0]))[1])])
    yield 'first_wave',sorted(result)
    # tax_split | Charge each live order a fee of 7 percent rounded down. Give [show,sum of fees,extra fee if rounded down once on total sales instead] per show.
    result=[]
    for s,g in shows.items():
        fees=sum(x[6]*7//100 for x in g)
        result.append([s,fees,revenue(g)*7//100-fees])
    yield 'tax_split',sorted(result)
    # cancellation_chain | For each buyer give [buyer,longest run length,total refunds during that run] for consecutive orders with any returns among that buyer's orders. Break ties by larger refund then earlier run. Omit buyers without returns.
    result=[]
    for b,g in buyers.items():
        runs=[]
        for flag,part in groupby(g,lambda x:bool(x[4])):
            if flag:
                amounts=[x[3]*x[4] for x in part]
                runs.append((len(amounts),sum(amounts)))
        if runs:
            result.append([b,*max(runs)])
    yield 'cancellation_chain',sorted(result)


def schedule(rows):
    """Rehearsals

Input is a list of dictionaries with keys room, actor, start and end.
Rooms and actors are string IDs. Integer minutes satisfy 0 <= start < end <= 60.
Intervals include start and exclude end. Chronological order uses start then input index.
A pair of indices always uses smaller index first unless direction is specified.
"""
    a=[(d['start'],d['end'],i,d['room'],d['actor']) for i,d in enumerate(rows)]
    rooms=groups(sorted(a,key=lambda x:(x[0],x[2])),lambda x:x[3])
    actors=groups(sorted(a,key=lambda x:(x[0],x[2])),lambda x:x[4])
    def chart(g):
        return [sum(x[0]<=m<x[1] for x in g) for m in range(60)]
    def blocks(g):
        return [(v,len(list(z))) for v,z in groupby(bool(n) for n in chart(g))]
    def overlap(x,y):
        return max(0,min(x[1],y[1])-max(x[0],y[0]))
    pairs=list(combinations(a,2))
    # doubles | Give [i,j,overlap minutes] for overlapping assignments of the same actor in different rooms.
    yield 'doubles',[[x[2],y[2],overlap(x,y)] for x,y in pairs if x[4]==y[4] and x[3]!=y[3] and overlap(x,y)]
    # contention | Give [room,minutes with multiple sessions,peak simultaneous session count] for each room.
    yield 'contention',sorted([r,sum(n>1 for n in chart(g)),max(chart(g))] for r,g in rooms.items())
    # occupancy | Give [room,total occupied minutes,longest continuous occupied length] counting overlap once and merging touches.
    yield 'occupancy', sorted([r,sum(n for v,n in blocks(g) if v),max(n for v,n in blocks(g) if v)] for r,g in rooms.items())
    # resets | For each room give [room,minutes needed for resets] charging 3 minutes after each occupied block except the last. Count only the shortfall beyond each actual gap.
    yield 'resets', sorted([r,sum(max(0,3-n) for v,n in blocks(g)[1:-1] if not v)] for r,g in rooms.items())
    # transfers | Give [actor,previous index,next index,minutes short] for consecutive chronological assignments in different rooms with gap below 5. Gap equals next start minus previous end, including negative gaps.
    yield 'transfers',sorted([b,x[2],y[2],x[1]+5-y[0]] for b,g in actors.items() for x,y in zip(g,g[1:]) if x[3]!=y[3] and x[1]+5>y[0])
    # reserve | For each room return [room,earliest start] of a free 6 minute slot within the hour starting on a multiple of 3. Use -1 if none.
    yield 'reserve', sorted([r,next((i for i in range(0,55,3) if not any(chart(g)[i:i+6])),-1)] for r,g in rooms.items())
    # record_load | Give [minute,distinct busy actors] each time this count sets a strict positive record across all rooms.
    result=[]
    best=0
    for m in range(60):
        n=len({x[4] for x in a if x[0]<=m<x[1]})
        if n>best:
            result.append([m,n])
            best=n
    yield 'record_load',result
    # dispatch | Consider sessions by end then start then index. Accept if neither room nor actor overlaps a prior acceptance. Return accepted indices in decision order.
    accepted=[]
    for x in sorted(a,key=lambda x:(x[1],x[0],x[2])):
        if not any(overlap(x,y) and (x[3]==y[3] or x[4]==y[4]) for y in accepted):
            accepted.append(x)
    yield 'dispatch',[x[2] for x in accepted]
    # clashes | For each assignment give [index,number of other overlapping sessions in that room,total pairwise overlap with those sessions] including zeros.
    yield 'clashes',[[x[2],sum(n>0 for n in ns),sum(ns)] for x in a for ns in [[overlap(x,y) for y in rooms[x[3]] if x!=y]]]
    # idle | Give [actor,longest internal free gap,number of internal gaps] between merged busy blocks. Zero if none.
    yield 'idle',sorted([b,max(ns,default=0),len(ns)] for b,g in actors.items() for ns in [[n for v,n in blocks(g)[1:-1] if not v]])
    # move_count | Give [actor,number of room changes,distinct rooms visited] over chronological sessions even if simultaneous.
    yield 'move_count',sorted([b,sum(x[3]!=y[3] for x,y in zip(g,g[1:])),len({x[3] for x in g})] for b,g in actors.items())
    # first_peak | For each room return [room,first minute of peak occupancy,length of that first peak run] counting sessions.
    result=[]
    for r,g in rooms.items():
        ns=chart(g)
        i=ns.index(max(ns))
        result.append([r,i,streaks(ns[i:])[0][1]])
    yield 'first_peak',sorted(result)
    # delay | Within each room move each chronological session as little later as needed to avoid overlap with earlier shifted sessions. Allow overtime. Give [index,new start,new end] for changed sessions.
    result=[]
    for g in rooms.values():
        end=0
        for s,e,i,*_ in g:
            end=max(s,end)+e-s
            if end>e:
                result.append([i,s+end-e,end])
    yield 'delay',sorted(result)
    # busiest | For each actor return [actor,room,total scheduled minutes in that room] for the room with most scheduled minutes counting overlaps repeatedly. Smallest room ID wins ties.
    result=[]
    for b,g in actors.items():
        d=Counter()
        for s,e,i,r,_ in g:
            d[r]+=e-s
        r=min(d,key=lambda r:(-d[r],r))
        result.append([b,r,d[r]])
    yield 'busiest', sorted(result)
    # rotations | Give [from room,to room,transition count] for consecutive chronological actor assignments in different rooms where previous end is at or before next start. Pool actors.
    counts=Counter((x[3],y[3]) for g in actors.values() for x,y in zip(g,g[1:]) if x[3]!=y[3] and x[1]<=y[0])
    yield 'rotations', sorted([r,t,n] for (r,t),n in counts.items())
    # enclose | Give [outer index,inner index] for every same room containment where intervals differ. One equal endpoint is allowed.
    yield 'enclose',sorted([x[2],y[2]] for x in a for y in rooms[x[3]] if x[:2]!=y[:2] and x[0]<=y[0] and x[1]>=y[1])
    # replacements | For each session give [index,list of other actors free throughout it] from the input actor pool, sorted by ID. Omit empty lists.
    yield 'replacements',[[x[2],bs] for x in a for bs in [sorted(b for b,g in actors.items() if not any(overlap(x,y) for y in g))] if bs]
    # standbys | For each actor give [actor,earliest free minute after first session starts,total free minutes from that start through minute 59]. Use -1 when no minute is free.
    yield 'standbys',sorted([b,min(free,default=-1),len(free)] for b,g in actors.items() for free in [[i for i,n in enumerate(chart(g)) if i>=g[0][0] and not n]])
    # parallel | Give [smaller room,larger room,minutes both busy] for pairs of rooms busy simultaneously at least once.
    yield 'parallel', [[r,t,n] for r,t in combinations(sorted(rooms),2) for n in [sum(bool(x and y) for x,y in zip(chart(rooms[r]),chart(rooms[t])))] if n]
    # cameras | For each room assign sessions chronologically to the smallest positive camera number available for the whole session. Give [index,camera] for every session.
    result=[]
    for g in rooms.values():
        ends=[0]*len(g)
        for s,e,i,*_ in g:
            j=next(j for j,n in enumerate(ends) if n<=s)
            ends[j]=e
            result.append([i,j+1])
    yield 'cameras', sorted(result)
    # quarter | Give [quarter index,distinct rooms used,session minutes] for each occupied 15 minute quarter of the hour. Split crossings and count overlaps repeatedly.
    yield 'quarter', [[i,len({x[3] for x in a if overlap(x,q)}),n] for i in range(4) for q in [(15*i,15*i+15)] for n in [sum(overlap(x,q) for x in a)] if n]
    # early_exit | For each actor give [actor,index,minutes saved] for removing the one assignment reducing their latest finish most. Use zero as finish if empty, lowest index wins ties.
    result=[]
    for b,g in actors.items():
        end,i=min((max((y[1] for y in g if y!=x),default=0),x[2]) for x in g)
        result.append([b,i,max(x[1] for x in g)-end])
    yield 'early_exit',sorted(result)
    # crew | Give [room,distinct actors during first 30 minutes,distinct during last 30,distinct in both] per room.
    result=[]
    for r,g in rooms.items():
        l={x[4] for x in g if x[0]<30}
        h={x[4] for x in g if x[1]>30}
        result.append([r,len(l),len(h),len(l&h)])
    yield 'crew',sorted(result)
    # cleanup | Append two minutes of cleanup to each session, clipped at 60. Give [room,extra occupied minutes after merging all extended intervals] including zeros.
    yield 'cleanup',sorted([r,chart(g).count(0)-chart([(x[0],x[1]+2) for x in g]).count(0)] for r,g in rooms.items())


def seating(rows):
    """House

Input is a rectangular list of nonempty strings, or an empty list.
Each character is a free seat `.`, sold seat `X`, held seat `H` or aisle `#`.
Coordinates are [row,column] from top left. Neighbors share an edge.
Runs are maximal horizontal sequences unless specified. Distances are
Manhattan distances ignoring obstacles unless specified.
"""
    h=len(rows)
    w=len(rows[0]) if h else 0
    a={(i,j):c for i,r in enumerate(rows) for j,c in enumerate(r)}
    free={p for p,c in a.items() if c=='.'}
    sold={p for p,c in a.items() if c=='X'}
    aisle={p for p,c in a.items() if c=='#'}
    held={p for p,c in a.items() if c=='H'}
    def dist(p,q):
        return abs(p[0]-q[0])+abs(p[1]-q[1])
    def near(p,ps):
        return min((dist(p,q) for q in ps),default=-1)
    def adj(p):
        i,j=p
        return {(i-1,j),(i+1,j),(i,j-1),(i,j+1)} & a.keys()
    def runs(ps):
        for i in range(h):
            j=0
            for v,n in streaks((i,k) in ps for k in range(w)):
                if v:
                    yield i,j,n
                j+=n
    def components(ps):
        todo=set(ps)
        while todo:
            pending={todo.pop()}
            group=set()
            while pending:
                p=pending.pop()
                group.add(p)
                pending.update(adj(p)&todo)
                todo.difference_update(pending)
            yield group
    # spacious | For each row with free seats give [row,start column,length] of the longest free run. Closest run midpoint to row center wins ties then leftmost.
    result=[]
    for i,g in groups(runs(free),lambda x:x[0]).items():
        result.append(list(min(g,key=lambda x:(-x[2],abs(2*x[1]+x[2]-w),x[1]))))
    yield 'spacious',sorted(result)
    # orphans | Return coordinates of free seats with no horizontal free neighbor but at least one vertical free neighbor.
    yield 'orphans',sorted([i,j] for i,j,n in runs(free) if n==1 and adj((i,j))&free)
    # islands | For each connected component of free seats give [first row,first column,size,number of distinct neighboring held seats]. Use lexicographically first seat.
    yield 'islands',sorted([*min(g),len(g),len({q for p in g for q in adj(p)&held})] for g in components(free))
    # squeeze | Give [row,column,number of sold neighbors] for free seats having at least two sold neighbors. Order by decreasing count then coordinates.
    yield 'squeeze', sorted([list(p)+[len(adj(p)&sold)] for p in free if len(adj(p)&sold)>=2],key=lambda x:(-x[2],x[:2]))
    # duo | Return [row,left column] of every adjacent horizontal free pair whose sale leaves no single free seat fragment in its original run.
    yield 'duo',[[i,j+k] for i,j,n in runs(free) for k in range(n-1) if k!=1 and n-2-k!=1]
    # paths | Give [row,column,shortest steps] for free seats that can reach any aisle by stepping through neighboring free seats then onto an aisle.
    d={p:0 for p in aisle}
    queue=sorted(aisle)
    for p in queue:
        for q in adj(p)&free:
            if q not in d:
                d[q]=d[p]+1
                queue.append(q)
    yield 'paths',sorted([*p,d[p]] for p in free if p in d)
    # box_sets | Give [row,column,free count] at the top left of every 2 by 2 square containing only free or held seats with at least two free seats.
    result=[]
    for i,j in a:
        square={(i,j),(i+1,j),(i,j+1),(i+1,j+1)}
        if square<=free|held and len(square&free)>=2:
            result.append([i,j,len(square&free)])
    yield 'box_sets',result
    # release | For each held seat give [row,column,new free run length] for releasing only it. Include only lengths of at least three.
    result=[]
    for i,j in held:
        n=next(n for r,c,n in runs(free|{(i,j)}) if r==i and c<=j<c+n)
        if n>=3:
            result.append([i,j,n])
    yield 'release',sorted(result)
    # sold_edges | For each sold component give [first row,first column,size,perimeter] using lexicographically first seat. Include grid boundary edges and all edges against non-sold cells.
    yield 'sold_edges',sorted([*min(g),len(g),sum(4-len(adj(p)&g) for p in g)] for g in components(sold))
    # curtains | Return [column,first sold row,free seats strictly below first sold row] for columns with sales.
    yield 'curtains',[[j,r,sum(c==j and i>r for i,c in free)] for j in range(w) for r in [min((i for i,c in sold if c==j),default=-1)] if r>=0]
    # mirrors | For each row give [row,mismatched mirrored seat pairs,pairs of free mirrored seats]. Ignore center cells and any pair containing an aisle.
    result=[]
    for i,r in enumerate(rows):
        pairs=[(r[j],r[-1-j]) for j in range(w//2) if '#' not in (r[j],r[-1-j])]
        result.append([i,sum(x!=y for x,y in pairs),pairs.count(('.','.'))])
    yield 'mirrors',result
    # quiet | For each row with free seats choose the free seat farthest from any sold seat by nearest sold distance. Break ties by smallest column. Give [row,column,distance], using -1 if no sales.
    yield 'quiet',sorted([*p,near(p,sold)] for g in groups(free,lambda p:p[0]).values() for p in [min(g,key=lambda p:(-near(p,sold),p))])
    # blocked | Give [row,column,held count] for sold seats with no aisle in the same row to their left. Count held seats strictly to their left on that row.
    yield 'blocked',sorted([i,j,rows[i][:j].count('H')] for i,j in sold if '#' not in rows[i][:j])
    # tiers | For each run of non-aisle seats give [row,start column,free count,sold count] if it contains at least one of each.
    yield 'tiers',[[i,j,r.count('.'),r.count('X')] for i,j,n in runs(a.keys()-aisle) for r in [rows[i][j:j+n]] if '.' in r and 'X' in r]
    # stagger | Choose free seats greedily in row then column order, skipping any with a previously chosen neighbor. Return chosen coordinates.
    chosen=set()
    for p in sorted(free):
        if not adj(p)&chosen:
            chosen.add(p)
    yield 'stagger',sorted(map(list,chosen))
    # stairways | For each column give [column,longest consecutive vertical free run length,count of runs of that length]. Skip columns without free seats.
    yield 'stairways',[[j,max(ns),ns.count(max(ns))] for j in range(w) for ns in [[n for v,n in streaks(r[j] for r in rows) if v=='.']] if ns]
    # escort | Give [sold row,sold column,free row,free column] for each sold seat with a free seat within distance two. Choose nearest then smallest coordinates. Reuse allowed.
    yield 'escort', sorted([*p,*min(free,key=lambda q:(dist(p,q),q))] for p in sold if free and near(p,free)<=2)
    # clusters | Give [size,component count,number of those components touching an aisle by edge] by size of connected held components.
    yield 'clusters',sorted([n,len(gs),sum(any(adj(p)&aisle for p in g) for g in gs)] for n,gs in groups(components(held),len).items())
    # balance | Give [row,left free count minus right free count,left sold count minus right sold count] ignoring center seats. Sort by decreasing absolute free imbalance then row.
    result=[]
    for i,r in enumerate(rows):
        result.append([i,*[r[:w//2].count(c)-r[w-w//2:].count(c) for c in '.X']])
    yield 'balance',sorted(result,key=lambda x:(-abs(x[1]),x[0]))
    # triples | For each row fitting at least one horizontal free triple give [row,maximum number of disjoint triples,total free seats left after packing].
    yield 'triples',[[i,n,r.count('.')-n*3] for i,r in enumerate(rows) for n in [sum(k//3 for v,k in streaks(r) if v=='.')] if n]
    # exposure | For each aisle cell with at least one neighboring free seat give [row,column,free neighbors,sold neighbors].
    yield 'exposure',sorted([*p,len(adj(p)&free),len(adj(p)&sold)] for p in aisle if adj(p)&free)
    # corners | Give [row,column,diagonal sold count] for free seats with diagonal sold neighbors but no edge neighboring sold seats. Diagonals touch at corners.
    yield 'corners',sorted([i,j,n] for i,j in free if not adj((i,j))&sold for n in [sum(abs(i-r)==abs(j-c)==1 for r,c in sold)] if n)
    # crossovers | For each neighboring pair of rows with free seats aligned in at least one column give [upper row,number of columns free in both,longest consecutive sequence of these columns].
    yield 'crossovers',[[i,sum(ns),max(ns)] for i in range(h-1) for ns in [[n for v,n in streaks(x==y=='.' for x,y in zip(rows[i],rows[i+1])) if v]] if ns]
    # viewlines | For each free seat give [row,column,consecutive free seats directly ahead toward row zero] if at least one. Stop at first non-free cell.
    result=[]
    for i,j in free:
        n=0
        while (i-n-1,j) in free:
            n+=1
        if n:
            result.append([i,j,n])
    yield 'viewlines',sorted(result)


def cases():
    for solve in (bookings,schedule,seating):
        for seed in range(10):
            rng=Random(701+seed)
            pick=rng.choice
            num=rng.randint
            rows=[]
            if seed and solve is bookings:
                for _ in range(40+seed*5):
                    n=num(1,8)
                    rows.append([pick('ABCDE'),pick('QRS'),n,pick([9,12,15,24,30]),pick([0,0,n,num(0,n)])])
                rows.append(['Z','T',3,12,3])
            elif seed and solve is schedule:
                for _ in range(17+seed):
                    s=num(0,17)*3
                    rows.append(dict(room=pick('QRS'),actor=pick('ABCDEF'),start=s,end=min(60,s+num(1,5)*3)))
            elif seed:
                rows=[''.join(pick('.....XXHH#') for _ in range(seed+7)) for _ in range(8)]
            for name,expected in solve(rows):
                yield name,deepcopy(rows),expected
