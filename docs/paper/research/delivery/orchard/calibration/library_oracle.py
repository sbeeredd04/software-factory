"""Deterministic circulation, print and reservation examples."""
from collections import Counter, defaultdict
from copy import deepcopy
from itertools import combinations, groupby
from random import Random


def groups(rows, key):
    result = defaultdict(list)
    for row in rows:
        result[key(row)].append(row)
    return dict(sorted(result.items()))


def runs(values):
    return [(k, len(list(g))) for k, g in groupby(values)]


# ## Circulation
# Each row is a tuple `(card, title, branch, start, due, back)`. The first three fields are string codes. Day numbers satisfy 0 <= start < due <= 40. Today is day 40. A return day back is in [start,40] or None for an open loan. Use day 40 as the end for open loans. Late days are max(0,end - due). On time means returned by the due day. Rows represent independent copies.
def loans(data):
    rows = [(i, c, t, b, s, d, r, 40 if r is None else r,
             max(0, (40 if r is None else r) - d))
            for i, (c,t,b,s,d,r) in enumerate(data, 1)]
    cards = groups(rows, lambda x:x[1])
    titles = groups(rows, lambda x:x[2])
    branches = groups(rows, lambda x:x[3])
    opened = [x for x in rows if x[6] is None]
    returned = [x for x in rows if x[6] is not None]

    # - `recall_order` returns open late IDs by decreasing late days then card.
    yield "recall_order", [x[0] for x in sorted(opened, key=lambda x:(-x[8],x[1])) if x[8]]
    # - `desk_fines` returns (card,cents) for positive returned fines. Each loan costs 15 cents per late day after the first two, capped at 90 cents per loan.
    yield "desk_fines", [(c,f) for c,g in cards.items() if (f:=sum(min(90,max(0,x[8]-2)*15) for x in g if x[6] is not None))]
    # - `branch_leader` returns (branch,title) for each branch's most borrowed title. Break ties by more distinct cards then title.
    def leader(g):
        return min((-len(v),-len({x[1] for x in v}),t) for t,v in groups(g, lambda x:x[2]).items())[2]
    yield "branch_leader", [(b,leader(g)) for b,g in branches.items()]
    # - `repeat_readers` returns (card,title,count) where count of loans of this title by this card is at least two.
    yield "repeat_readers", sorted((c,t,n) for (c,t),n in Counter((x[1],x[2]) for x in rows).items() if n>=2)
    # - `early_shelf` returns IDs of books returned at least three days early, by decreasing days saved then branch.
    yield "early_shelf", [x[0] for x in sorted(returned,key=lambda x:(x[7]-x[5],x[3])) if x[5]-x[7]>=3]
    # - `due_batches` returns (due,branch,list of open IDs) for each due day and branch with open loans.
    yield "due_batches", [(d,b,[x[0] for x in g]) for (d,b),g in groups(opened,lambda x:(x[5],x[3])).items()]
    # - `busy_readers` returns (card,peak) where peak is the maximum number of simultaneous loans on any day in [start,end). Include zero.
    yield "busy_readers", [(c,max(sum(x[4]<=d<x[7] for x in g) for d in range(40))) for c,g in cards.items()]
    # - `popular_pairs` returns (title1,title2,distinct cards borrowing both) for each pair with at least one shared card. Use title1 < title2.
    counts = Counter(pair for g in cards.values() for pair in combinations(sorted({x[2] for x in g}),2))
    yield "popular_pairs", sorted((a,b,n) for (a,b),n in counts.items())
    # - `cross_branch_cards` returns (card,sorted distinct branch list) for cards borrowing from multiple branches.
    yield "cross_branch_cards", [(c,b) for c,g in cards.items() if len(b:=sorted({x[3] for x in g}))>1]
    # - `last_returns` returns (title,ID) for each title with returns. Choose latest back then earliest start.
    yield "last_returns", [(t,min(g,key=lambda x:(-x[7],x[4]))[0]) for t,g in groups(returned,lambda x:x[2]).items()]
    # - `return_streaks` returns (card,longest count) of consecutive on-time returns in back day then ID order, ignoring open loans. Include zero.
    yield "return_streaks", [(c,max([0]+[n for ok,n in runs(x[8]==0 for x in sorted(g,key=lambda x:x[7]) if x[6] is not None) if ok])) for c,g in cards.items()]
    # - `weekly_returns` returns (week,number returned,number returned late) for weeks with returns. Week is back // 7.
    yield "weekly_returns", [(w,len(g),sum(x[8]>0 for x in g)) for w,g in groups(returned,lambda x:x[7]//7).items()]
    # - `title_turnaround` returns (title,lower median of end - start) among returned loans only, omitting titles without returns. Lower median index is (n-1)//2 in sorted durations.
    yield "title_turnaround", [(t,sorted(x[7]-x[4] for x in g)[(len(g)-1)//2]) for t,g in groups(returned,lambda x:x[2]).items()]
    # - `lost_candidates` returns (branch,card,total late days) counting only open loans at least seven days late. Omit zero totals.
    yield "lost_candidates", [(b,c,sum(x[8] for x in g)) for (b,c),g in groups([x for x in opened if x[8]>=7],lambda x:(x[3],x[1])).items()]
    # - `checkout_gaps` returns (card,largest gap in days between successive start days) for cards with at least two loans. Include same-day gaps.
    gaps=[]
    for c,g in cards.items():
        starts=sorted(x[4] for x in g)
        if len(g)>=2:
            gaps.append((c,max(b-a for a,b in zip(starts,starts[1:]))))
    yield "checkout_gaps", gaps
    # - `clean_cards` returns cards with at least one return and no late days on any loan, ordered by decreasing number of returns then card.
    yield "clean_cards", [c for n,c in sorted((-sum(x[6] is not None for x in g),c) for c,g in cards.items() if any(x[6] is not None for x in g) and not any(x[8] for x in g))]
    # - `open_share` returns (branch,integer percent of loans still open rounded down) for every branch.
    yield "open_share", [(b,100*sum(x[6] is None for x in g)//len(g)) for b,g in branches.items()]
    # - `shared_checkouts` returns (day,title,sorted distinct card list) for starts of the same title on the same day by multiple cards.
    yield "shared_checkouts", [(d,t,v) for (d,t),g in groups(rows,lambda x:(x[4],x[2])).items() if len(v:=sorted({x[1] for x in g}))>1]
    # - `branch_transitions` returns (from branch,to branch,count) for changes between successive loans per card in start then ID order, aggregated over cards.
    edges=Counter()
    for g in cards.values():
        bs=[x[3] for x in sorted(g,key=lambda x:x[4])]
        edges.update((a,b) for a,b in zip(bs,bs[1:]) if a!=b)
    yield "branch_transitions", sorted((a,b,n) for (a,b),n in edges.items())
    # - `shelf_pressure` returns (title,distinct open cards,oldest open start) for titles with open loans, by decreasing card count then oldest start then title.
    yield "shelf_pressure", sorted([(t,len({x[1] for x in g}),min(x[4] for x in g)) for t,g in groups(opened,lambda x:x[2]).items()],key=lambda x:(-x[1],x[2],x[0]))
    # - `return_bursts` returns (branch,first day,final day) for each maximal run of at least two consecutive calendar days with returns there.
    bursts=[]
    for b,g in branches.items():
        days=sorted({x[6] for x in g if x[6] is not None})
        for _,seq in groupby(enumerate(days),lambda p:p[1]-p[0]):
            ds=[p[1] for p in seq]
            if len(ds)>1:
                bursts.append((b,ds[0],ds[-1]))
    yield "return_bursts", bursts
    # - `renewal_blockers` returns IDs of open loans whose card has another open late loan, in due then ID order.
    yield "renewal_blockers", [x[0] for x in sorted(opened,key=lambda x:x[5]) if any(y[1]==x[1] and y[0]!=x[0] and y[8] for y in opened)]
    # - `desk_balance` returns (day,starts minus returns) for days with nonzero net activity across all branches.
    yield "desk_balance", [(d,n) for d in range(41) if (n:=sum(x[4]==d for x in rows)-sum(x[6]==d for x in returned))]
    # - `title_reach` returns (title,distinct branch count,distinct card count) for the top three titles by decreasing branches then decreasing cards then title.
    yield "title_reach", sorted([(t,len({x[3] for x in g}),len({x[1] for x in g})) for t,g in titles.items()],key=lambda x:(-x[1],-x[2],x[0]))[:3]


# ## Print queues
# Each row is a dict with exactly these keys. `card` and `printer` are string codes, `minute` is arrival time (nonnegative integer), `pages` and `copies` are positive integers, `color` and `duplex` are booleans. Impressions = pages times copies. Each copy starts on a new sheet. Duplex uses two pages per sheet, rounding sheets up per copy. Charge 12 cents per color impression and 4 per monochrome impression. Each printer starts free at minute 0 and handles its own jobs in arrival then ID order without interruption. A job starts as soon as possible and takes one minute per sheet plus two extra minutes for a color job.
def printing(data):
    rows=[]
    free=Counter()
    for i,j in sorted(enumerate(data,1),key=lambda p:p[1]['minute']):
        c,p,m,n,k,a,b=(j[key] for key in 'card printer minute pages copies color duplex'.split())
        v=n*k
        h=((n+1)//2 if b else n)*k
        s=max(m,free[p])
        f=s+h+2*a
        free[p]=f
        rows.append((i,c,p,m,n,k,a,b,v,h,s,f,v*(12 if a else 4)))
    devices=groups(rows,lambda x:x[2])
    cards=groups(rows,lambda x:x[1])

    # - `print_schedule` returns (ID,start,finish) by start then ID.
    yield "print_schedule", sorted([(x[0],x[10],x[11]) for x in rows],key=lambda x:(x[1],x[0]))
    # - `paper_budget` returns (printer,total sheets,impressions minus sheets) for each printer.
    yield "paper_budget", [(p,sum(x[9] for x in g),sum(x[8]-x[9] for x in g)) for p,g in devices.items()]
    # - `print_credit` returns (card,total charge above a single 100 cent credit) for cards owing money.
    yield "print_credit", [(c,v-100) for c,g in cards.items() if (v:=sum(x[12] for x in g))>100]
    # - `color_ratio` returns (printer,integer percent of impressions in color rounded down).
    yield "color_ratio", [(p,100*sum(x[8] for x in g if x[6])//sum(x[8] for x in g)) for p,g in devices.items()]
    # - `idle_windows` returns (printer,start,stop) for positive idle intervals between consecutive jobs. Exclude initial and trailing idle time.
    yield "idle_windows", [(p,a[11],b[10]) for p,g in devices.items() for a,b in zip(g,g[1:]) if a[11]<b[10]]
    # - `wait_champions` returns (printer,ID,wait) for the longest wait at each printer, including zero. Wait equals start minus arrival. Tie by smallest ID.
    yield "wait_champions", [(p,i,-w) for p,g in devices.items() for w,i in [min((x[3]-x[10],x[0]) for x in g)]]
    # - `duplex_waste` returns (card,unused reverse sides) for odd-page duplex copies only. Omit zero.
    yield "duplex_waste", [(c,k) for c,g in cards.items() if (k:=sum(x[5] for x in g if x[7] and x[4]%2))]
    # - `print_swaps` returns (printer,count of switches between color and monochrome in processing order), including zero.
    yield "print_swaps", [(p,sum(a[6]!=b[6] for a,b in zip(g,g[1:]))) for p,g in devices.items()]
    # - `tray_refills` returns (printer,ID,refills during that job) when positive. Each tray starts with 20 sheets. Refill with 20 only when another sheet is needed. Order by printer then processing sequence.
    refills=[]
    for p,g in devices.items():
        stock=20
        for x in g:
            n=max(0,(x[9]-stock+19)//20)
            stock+=n*20-x[9]
            if n:
                refills.append((p,x[0],n))
    yield "tray_refills", refills
    # - `arrival_waves` returns (minute,number of jobs,total sheets) for arrival minutes with multiple jobs across all printers.
    yield "arrival_waves", [(m,len(g),sum(x[9] for x in g)) for m,g in groups(rows,lambda x:x[3]).items() if len(g)>1]
    # - `queue_depth` returns (printer,maximum number waiting simultaneously) using [arrival,start) intervals. Include zero.
    yield "queue_depth", [(p,max(sum(y[3]<=x[3]<y[10] for y in g) for x in g)) for p,g in devices.items()]
    # - `quick_jobs` returns IDs finishing within five minutes of arrival inclusive, ordered by finish then ID.
    yield "quick_jobs", [i for f,i in sorted((x[11],x[0]) for x in rows if x[11]-x[3]<=5)]
    # - `copy_discount` returns (card,total discount in cents) for positive discounts. Each job with at least three copies gets 10 percent of its charge rounded down separately.
    yield "copy_discount", [(c,n) for c,g in cards.items() if (n:=sum(x[12]//10 for x in g if x[5]>=3))]
    # - `device_loyalty` returns (card,printer) for each card's most used printer by job count then greater impression total then printer.
    yield "device_loyalty", [(c,min((-len(v),-sum(x[8] for x in v),p) for p,v in groups(g,lambda x:x[2]).items())[2]) for c,g in cards.items()]
    # - `parallel_prints` returns (smaller ID,larger ID,overlap minutes) for same-card jobs overlapping for positive time in [start,finish).
    yield "parallel_prints", sorted((min(x[0],y[0]),max(x[0],y[0]),n) for g in cards.values() for x,y in combinations(g,2) if (n:=min(x[11],y[11])-max(x[10],y[10]))>0)
    # - `ink_orders` returns (printer,color cartridges,monochrome cartridges) if supplied from scratch. Each cartridge covers 30 impressions of its type.
    yield "ink_orders", [(p,*[(sum(x[8] for x in g if x[6]==a)+29)//30 for a in (True,False)]) for p,g in devices.items()]
    # - `rush_cards` returns (card,maximum jobs submitted within any ten consecutive integer minutes) for maxima of at least two.
    yield "rush_cards", [(c,n) for c,g in cards.items() if (n:=max(sum(x[3]<=y[3]<x[3]+10 for y in g) for x in g))>=2]
    # - `simplex_savings` returns (ID,sheets saved by switching to duplex) for simplex jobs with positive savings, by decreasing savings then ID.
    yield "simplex_savings", [(i,-n) for n,i in sorted((-(x[4]//2)*x[5],x[0]) for x in rows if not x[7] and x[4]>=2)]
    # - `print_overtime` returns (printer,minutes spent processing at or after minute 60), excluding idle time and zero totals.
    yield "print_overtime", [(p,n) for p,g in devices.items() if (n:=sum(max(0,x[11]-max(60,x[10])) for x in g))]
    # - `counter_pickups` returns (card,first finish,last finish) for cards using multiple printers.
    yield "counter_pickups", [(c,min(x[11] for x in g),max(x[11] for x in g)) for c,g in cards.items() if len({x[2] for x in g})>1]
    # - `bulk_blockers` returns (ID,count of later jobs on that printer arriving strictly after this job's start and strictly before its finish) for positive counts.
    yield "bulk_blockers", sorted((x[0],n) for g in devices.values() for x in g if (n:=sum(x[10]<y[3]<x[11] for y in g)))
    # - `printer_load` returns (printer,busy minutes) by decreasing busy minutes then earlier last finish then printer.
    yield "printer_load", [(p,-n) for n,f,p in sorted((-sum(x[11]-x[10] for x in g),g[-1][11],p) for p,g in devices.items())]
    # - `quota_crossings` returns (card,ID) of the first job bringing cumulative impressions above 40 per card in arrival then ID order. Omit cards never crossing.
    crossings=[]
    for c,g in cards.items():
        total=0
        for x in g:
            total+=x[8]
            if total>40:
                crossings.append((c,x[0]))
                break
    yield "quota_crossings", crossings


# ## Meeting rooms
# Each row is a tuple `(room,card,start,end,size)`. Room and card are string codes. Time slots are integers with 0 <= start < end <= 48. Party size is a positive integer. Requests can overlap. Count all requests independently unless a rule says otherwise. Intervals are half-open [start,end). Touching intervals have zero overlap.
def rooms(data):
    rows=[(i,*row) for i,row in enumerate(data,1)]
    venues=groups(rows,lambda x:x[1])
    cards=groups(rows,lambda x:x[2])
    def overlap(x,y):
        return max(0,min(x[4],y[4])-max(x[3],y[3]))
    def spans(g):
        return [sum(x[3]<=t<x[4] for x in g) for t in range(48)]
    def blocks(g):
        pos=0
        for used,n in runs(k>0 for k in spans(g)):
            yield used,pos,pos+n
            pos+=n
    # - `room_conflicts` returns (room,smaller ID,larger ID,overlap length) for each overlapping pair in a room.
    yield "room_conflicts", [(r,x[0],y[0],n) for r,g in venues.items() for x,y in combinations(g,2) if (n:=overlap(x,y))]
    # - `double_bookings` returns (card,smaller ID,larger ID) for overlapping requests by a card in different rooms.
    yield "double_bookings", [(c,x[0],y[0]) for c,g in cards.items() for x,y in combinations(g,2) if x[1]!=y[1] and overlap(x,y)]
    # - `room_occupancy` returns (room,count of slots covered by at least one request,number of slots covered by multiple requests).
    yield "room_occupancy", [(r,sum(n>0 for n in spans(g)),sum(n>1 for n in spans(g))) for r,g in venues.items()]
    # - `vacant_blocks` returns (room,start,end) for maximal free intervals of at least four slots during [0,48).
    yield "vacant_blocks", [(r,s,e) for r,g in venues.items() for a,s,e in blocks(g) if not a and e-s>=4]
    # - `peak_parties` returns (room,earliest slot of highest combined party size,that size).
    peaks=[]
    for r,g in venues.items():
        ns=[sum(x[5] for x in g if x[3]<=t<x[4]) for t in range(48)]
        peaks.append((r,ns.index(max(ns)),max(ns)))
    yield "peak_parties", peaks
    # - `room_acceptances` returns accepted IDs in input order. Per room greedily accept by earliest end then start then ID, skipping overlaps with accepted requests.
    keep=[]
    for g in venues.values():
        end=0
        for x in sorted(g,key=lambda x:(x[4],x[3])):
            if x[3]>=end:
                keep.append(x[0])
                end=x[4]
    yield "room_acceptances", sorted(keep)
    # - `booking_caps` returns rejected IDs in input order. Per card consider requests in input order and accept whenever total accepted duration would stay at or below 12 slots regardless of overlap.
    used=Counter()
    reject=[]
    for i,r,c,s,e,n in rows:
        if used[c]+e-s>12:
            reject.append(i)
        else:
            used[c]+=e-s
    yield "booking_caps", reject
    # - `adjacent_meetings` returns (room,ending ID,starting ID) for pairs where one ends exactly when another starts in the same room.
    yield "adjacent_meetings", [(r,x[0],y[0]) for r,g in venues.items() for x in g for y in g if x[4]==y[3]]
    # - `room_charges` returns (card,total cents) charging 5 per slot before slot 24 and 8 per slot thereafter, doubled for parties larger than six.
    yield "room_charges", [(c,sum((5 if t<24 else 8)*(2 if x[5]>6 else 1) for x in g for t in range(x[3],x[4]))) for c,g in cards.items()]
    # - `longest_sessions` returns (room,start,end) for the longest continuously occupied block per room, merging touching intervals. Choose earliest on ties.
    yield "longest_sessions", [(r,s,e) for r,g in venues.items() for _,s,e in [min((s-e,s,e) for a,s,e in blocks(g) if a)]]
    # - `meeting_turnover` returns (room,number of distinct starts,number of distinct ends).
    yield "meeting_turnover", [(r,len({x[3] for x in g}),len({x[4] for x in g})) for r,g in venues.items()]
    # - `card_presence` returns (card,number of distinct covered slots across rooms) by decreasing covered time then card.
    yield "card_presence", [(c,-n) for n,c in sorted((-sum(k>0 for k in spans(g)),c) for c,g in cards.items())]
    # - `room_alternatives` returns (ID,sorted list of other observed rooms with no request overlapping this interval). Include empty alternatives.
    yield "room_alternatives", [(x[0],[r for r,g in venues.items() if r!=x[1] and not any(overlap(x,y) for y in g)]) for x in rows]
    # - `largest_groups` returns (room,ID) for the largest party per room, preferring shorter duration then earlier start then ID.
    yield "largest_groups", [(r,min(g,key=lambda x:(-x[5],x[4]-x[3],x[3]))[0]) for r,g in venues.items()]
    # - `setup_crews` returns (start,crew count) summing one crew for each request starting then plus one extra per such party above eight.
    yield "setup_crews", [(t,sum(1+(x[5]>8) for x in g)) for t,g in groups(rows,lambda x:x[3]).items()]
    # - `crowded_slots` returns (slot,number of distinct occupied rooms) for slots with at least two rooms occupied.
    yield "crowded_slots", [(t,n) for t in range(48) if (n:=len({x[1] for x in rows if x[3]<=t<x[4]}))>=2]
    # - `cleanup_collisions` returns (earlier ID,later ID) in chronological role order for same-room pairs where the second starts one slot after the first ends. Sort tuples numerically by the two IDs.
    yield "cleanup_collisions", sorted((x[0],y[0]) for g in venues.values() for x in g for y in g if y[3]==x[4]+1)
    # - `attendance_volume` returns (room,sum of size times duration) for up to two rooms with highest sums then room code.
    yield "attendance_volume", [(r,-n) for n,r in sorted((-sum(x[5]*(x[4]-x[3]) for x in g),r) for r,g in venues.items())[:2]]
    # - `repeat_hosts` returns (room,card,number of requests,total duration) for cards requesting that room more than once.
    yield "repeat_hosts", [(r,c,len(g),sum(x[4]-x[3] for x in g)) for (r,c),g in groups(rows,lambda x:(x[1],x[2])).items() if len(g)>1]
    # - `room_capacity` returns (ID,people above capacity) where positive. Capacity is 6 for room codes beginning A and 10 otherwise. Evaluate each request alone.
    yield "room_capacity", [(i,k) for i,r,c,s,e,n in rows if (k:=n-(6 if r.startswith('A') else 10))>0]
    # - `closing_rooms` returns (room,latest end,sorted distinct cards ending then) by decreasing latest end then room.
    yield "closing_rooms", sorted([(r,t,sorted({x[2] for x in g if x[4]==t})) for r,g in venues.items() for t in [max(x[4] for x in g)]],key=lambda x:(-x[1],x[0]))
    # - `midday_split` returns (card,total requested slots before 24,total requested slots from 24 onward) for cards with positive totals on both sides.
    yield "midday_split", [(c,a,b) for c,g in cards.items() if (a:=sum(max(0,min(x[4],24)-x[3]) for x in g)) and (b:=sum(max(0,x[4]-max(x[3],24)) for x in g))]
    # - `room_priority` returns IDs by decreasing number of other overlapping requests in that room then decreasing party size then ID.
    yield "room_priority", [i for k,n,i in sorted((-sum(overlap(x,y)>0 for y in g),-x[5],x[0]) for g in venues.values() for x in g)]


def cases():
    for seed in range(12):
        rng=Random(seed)
        pick=rng.choice
        draw=rng.randint
        def card():
            return pick(['C1','C2','C10','C4','C6','C8'])
        books=[]
        jobs=[]
        bookings=[]
        for _ in range(24+seed):
            s=draw(0,34)
            d=min(40,s+draw(1,17))
            books.append((card(),pick('UVWXY'),pick('BDE'),s,d,pick([None,None,s,draw(s,d),draw(d,40),d])))
            jobs.append(dict(card=card(),printer=pick('PQR'),minute=draw(0,85),pages=draw(1,11),copies=draw(1,5),color=pick([True,False]),duplex=pick([True,False])))
            s=draw(0,46)
            bookings.append((pick(['A1','A2','B1','D4']),card(),s,min(48,s+draw(1,12)),draw(1,14)))
        books.extend([('C9','Z','D',6,11,10),('C2','Z','D',6,10,11),('C9','Z','B',1,8,7)])
        books.append((f'K{seed}','W','B',2,10,10))
        jobs.extend([dict(card='C9',printer='P',minute=0,pages=1+seed%3,copies=1,color=False,duplex=False)])
        for fn,inputs in [(loans,books),(printing,jobs),(rooms,bookings)]:
            for data in ([[],inputs] if seed==0 else [inputs]):
                for name,result in fn(data):
                    yield name,deepcopy(data),result
