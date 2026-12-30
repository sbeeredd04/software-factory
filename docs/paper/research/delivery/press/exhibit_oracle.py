"""Independent expected results for the six sales report families."""

from collections import Counter, defaultdict
from copy import deepcopy
from random import Random


def _quotes(events):
    day = income = lost = 0
    status, version, value, buyer, qty, due, born = {}, Counter(), {}, {}, {}, {}, {}
    changes, swaps, sales, waits, lapses, reopened, ignored, curve = [], [], [], [], [], [], [], []
    sold, booked = Counter(), Counter()
    for i, (action, *args) in enumerate(events):
        if action == "tick":
            day += 1
            for q in sorted(status):
                if status[q] == 1 and due[q] == day:
                    status[q] = 4
                    lapses.append((day, q, value[q]))
                    lost += value[q]
        else:
            q = args[0]
            if action == "offer" and status.get(q) != 2:
                _, b, n, p, life = args
                if q in status:
                    changes.append((i, q, n*p - value[q]))
                    if buyer[q] != b:
                        swaps.append((i, q, buyer[q], b))
                    if status[q] in (3, 4):
                        reopened.append((i, q))
                status[q], buyer[q], qty[q], value[q], due[q], born[q] = 1, b, n, n*p, day+life, day
                version[q] += 1
            elif status.get(q) != 1:
                ignored.append(i)
            elif action == "take":
                status[q] = 2
                b = buyer[q]
                sales.append((i, q, b, value[q]))
                waits.append((q, day-born[q]))
                sold[b] += qty[q]
                booked[b] += value[q]
                income += value[q]
            else:
                status[q] = 3
                lost += value[q]
        curve.append(sum(value[q] for q in status if status[q] == 1))

    live = sorted(q for q in status if status[q] == 1)
    options = defaultdict(list)
    for q in live:
        options[buyer[q]].append((value[q], q))
    return dict(
        status=sorted(status.items()), versions=sorted(version.items()),
        open=[(q, buyer[q], qty[q], value[q]) for q in live],
        due=sorted((due[q]-day, q) for q in live), next=[q for q in live if due[q] == day+1],
        pipeline=sorted((b, sum(v for v, _ in rows)) for b, rows in options.items()),
        choices=sorted((b, min(rows)[1]) for b, rows in options.items()),
        revisions=changes, swaps=swaps, sales=sales, wait=sorted(waits),
        booked=sorted((b, sold[b], booked[b]) for b in sold), income=income, lapses=lapses,
        lost=lost, reopened=reopened, ignored=ignored, curve=curve, peak=max(curve, default=0),
        rank=sorted(live, key=lambda q: (-value[q], due[q], q)),
    )


def _subscriptions(events):
    issue = worst = 0
    plans, pending, paused = {}, {}, set()
    credit, paid, missed, streak, last, shipped, spent, skips = [Counter() for _ in range(8)]
    changes, ship, short, run = [], [], [], []
    for action, *args in events:
        if action == "issue":
            issue += 1
            count = revenue = 0
            for s in sorted(plans):
                if s in paused:
                    skips[s] += 1
                    continue
                n, p = plans[s]
                if s in pending:
                    old = n*p
                    n, p = plans[s] = pending.pop(s)
                    changes.append((issue, s, n*p - old))
                cost = n*p
                if credit[s] < cost:
                    short.append((issue, s, cost-credit[s]))
                    missed[s] += 1
                    streak[s] += 1
                    worst = max(worst, streak[s])
                    continue
                streak[s] = 0
                last[s] = issue
                ship.append((issue, s, n, cost))
                credit[s] -= cost
                shipped[s] += n
                spent[s] += cost
                count += n
                revenue += cost
            run.append((issue, count, revenue))
            continue
        s = args[0]
        if action == "start":
            plans.setdefault(s, tuple(args[1:]))
        elif s in plans:
            if action == "pay":
                paid[s] += args[1]
                credit[s] += args[1]
            elif action == "pause":
                paused.add(s)
            elif action == "resume":
                paused.discard(s)
            else:
                pending[s] = tuple(args[1:])
    ids = sorted(plans)
    active = sorted(plans.keys() - paused)
    topup, forecast = [], 0
    for s in active:
        n, p = pending.get(s, plans[s])
        if credit[s] < n*p:
            topup.append((s, n*p-credit[s]))
        else:
            forecast += n

    def rows(data):
        return [(s, data[s]) for s in ids]

    return dict(
        active=active, paused=sorted(paused), credit=rows(credit),
        plans=[(s, *plans[s]) for s in ids], queue=sorted((s, *pending[s]) for s in pending),
        changes=changes, paid=rows(paid), ship=ship, short=short, run=run,
        sales=[(s, shipped[s], spent[s]) for s in ids], revenue=sum(spent.values()),
        skips=rows(skips), misses=rows(missed), streak=rows(streak), worst=worst,
        last=rows(last), topup=topup, forecast=forecast,
        rank=sorted(ids, key=lambda s: (-spent[s], -shipped[s], s)),
    )


def _discounts(events):
    terms, quota, version, live = {}, {}, {0: -1}, {}
    history, ties, caps, returns, restored, stale, invalid, curve = [[] for _ in range(8)]
    for i, (action, *args) in enumerate(events):
        if action == "set":
            d, threshold, percent, cap, uses = args
            terms[d] = threshold, percent, cap
            quota[d], version[d] = uses, i
        elif action == "buy":
            b, gross = args
            choices = {0: 0}
            for d, (threshold, percent, cap) in terms.items():
                if quota[d] and gross >= threshold:
                    choices[d] = min(cap, gross*percent//100)
            savings = max(choices.values())
            winners = sorted(d for d in choices if choices[d] == savings)
            d = winners[0]
            if d:
                quota[d] -= 1
                if len(winners) > 1:
                    ties.append((i, d, len(winners)))
                if gross*terms[d][1]//100 > savings:
                    caps.append(i)
            history.append((i, b, d, savings, gross-savings))
            live[i] = b, d, savings, gross-savings, version[d]
        elif args[0] in live:
            sale = args[0]
            b, d, savings, net, v = live.pop(sale)
            returns.append((i, sale, net))
            if d and version[d] == v:
                restored.append((i, d))
                quota[d] += 1
            elif d:
                stale.append((i, d))
        else:
            invalid.append(i)
        curve.append(sum(row[3] for row in live.values()))

    gross_by, discount_by, net_by, uses, saved, pairs = [Counter() for _ in range(6)]
    for b, d, saving, net, _ in live.values():
        gross_by[b] += net+saving
        discount_by[b] += saving
        net_by[b] += net
        uses[d] += 1
        saved[d] += saving
        if d:
            pairs[b, d] += 1

    def rank(i):
        _, _, saving, net, _ = live[i]
        return -saving, -saving-net, i

    return dict(
        terms=sorted((d, *terms[d]) for d in terms), quota=sorted(quota.items()),
        empty=sorted(d for d in terms if not quota[d]), history=history, ties=ties, caps=caps,
        plain=[i for i in live if not live[i][1]],
        live=[(i, live[i][0], live[i][3]) for i in live], returns=returns, restored=restored,
        stale=stale, invalid=invalid,
        buyers=sorted((b, gross_by[b], discount_by[b], net_by[b]) for b in gross_by),
        codes=sorted((d, uses[d], saved[d]) for d in terms), revenue=sum(net_by.values()),
        saved=sum(saved.values()), refunded=sum(row[2] for row in returns), curve=curve,
        best=sorted(live, key=rank), repeat=sorted({b for (b, d), n in pairs.items() if n >= 2}),
    )


def _rides(events):
    capacity, state, arrival, weight, priority, owner, start, wait = [{} for _ in range(8)]
    load, count, work, hauled, done, delivered, peak = [Counter() for _ in range(7)]
    assign, fit, finishes, drops, ignored, backlog = [[] for _ in range(6)]

    def queue():
        return sorted((j for j in state if state[j] == 1), key=lambda j: (-priority[j], arrival[j]))

    for i, (action, key, *args) in enumerate(events):
        if action == "add" and key not in capacity:
            capacity[key] = args[0]
        elif action == "job" and key not in state:
            state[key], arrival[key] = 1, i
            weight[key], priority[key] = args
        elif (action == "finish" and state.get(key) == 2
              or action == "cancel" and state.get(key) in (1, 2)):
            j = key
            c = owner.get(j, 0)
            if c:
                count[c] -= 1
                load[c] -= weight[j]
            else:
                wait[j] = i - arrival[j]
            if action == "finish":
                state[j] = 3
                finishes.append((i, j, c, i-start[j]))
                done[c] += 1
                delivered[c] += weight[j]
            else:
                state[j] = 4
                drops.append((i, j, c))
        else:
            ignored.append(i)
        for j in queue():
            options = [(cap-load[c], c) for c, cap in capacity.items() if cap-load[c] >= weight[j]]
            if not options:
                continue
            free, c = min(options)
            owner[j], start[j], wait[j], state[j] = c, i, i-arrival[j], 2
            work[c] += 1
            hauled[c] += weight[j]
            count[c] += 1
            load[c] += weight[j]
            peak[c] = max(peak[c], load[c])
            assign.append((i, j, c))
            fit.append((i, j, c, free-weight[j]))
        backlog.append(sum(weight[j] for j in queue()))
    for j in queue():
        wait[j] = len(events)-arrival[j]
    ids = sorted(capacity)
    return dict(
        capacity=[(c, capacity[c], capacity[c]-load[c]) for c in ids],
        load=[(c, count[c], load[c]) for c in ids], status=sorted(state.items()), waiting=queue(),
        board=sorted((owner[j], j) for j in state if state[j] == 2), assign=assign, fit=fit,
        wait=sorted(wait.items()), delays=sorted(j for j in owner if wait[j]),
        longest=max(wait.values(), default=0), finishes=finishes, drops=drops, ignored=ignored,
        work=[(c, work[c], hauled[c]) for c in ids], done=[(c, done[c], delivered[c]) for c in ids],
        peaks=[(c, peak[c]) for c in ids], idle=[c for c in ids if not load[c]],
        large=sorted(j for j in queue() if weight[j] > max(capacity.values(), default=0)),
        backlog=backlog, rank=sorted(ids, key=lambda c: (-delivered[c], -done[c], c)),
    )


def _returns(events):
    units, total, requests, state, born = [{} for _ in range(5)]
    pending, accepted, paid = Counter(), Counter(), Counter()
    ignored, denied, approved, lag, sends, excess, curve = [[] for _ in range(7)]

    def value(o, extra=0):
        return total[o]*(accepted[o]+extra)//units[o]

    def available(o):
        return units[o]-pending[o]-accepted[o]

    def debt(o):
        return value(o)-paid[o]

    for i, (action, key, *args) in enumerate(events):
        if action == "sale" and key not in units:
            units[key], total[key] = args
        elif (action == "ask" and key not in state and args[0] in units
              and args[1] <= available(args[0])):
            o, n = requests[key] = tuple(args)
            state[key], born[key] = 1, i
            pending[o] += n
        elif action in ("deny", "ok") and state.get(key) == 1:
            o, n = requests[key]
            pending[o] -= n
            lag.append((key, i-born[key]))
            if action == "deny":
                state[key] = 3
                denied.append((i, key, n))
            else:
                state[key] = 2
                approved.append((i, key, o, value(o, n)-value(o)))
                accepted[o] += n
        elif action == "send" and key in units and debt(key):
            amount = min(debt(key), args[0])
            paid[key] += amount
            sends.append((i, key, amount, debt(key)))
            if args[0] > amount:
                excess.append((i, args[0]-amount))
        else:
            ignored.append(i)
        curve.append(sum(map(debt, units)))
    ids = sorted(units)
    unpaid = [(o, debt(o)) for o in ids if debt(o)]
    return dict(
        stock=[(o, available(o), pending[o], accepted[o]) for o in ids],
        state=sorted((r, *requests[r], state[r]) for r in state),
        pending=[r for r in state if state[r] == 1], exhausted=[o for o in ids if not available(o)],
        closed=[o for o in ids if accepted[o] == units[o] and not debt(o)], ignored=ignored,
        denied=denied, approved=approved, lag=sorted(lag),
        value=[(o, value(o), paid[o], debt(o)) for o in ids], sends=sends, excess=excess,
        unpaid=unpaid, paid=sum(paid.values()), due=sum(map(debt, ids)),
        risk=[(o, value(o, pending[o])-value(o)) for o in ids if pending[o]],
        net=[(o, total[o]-value(o)) for o in ids], curve=curve, peak=max(curve, default=0),
        rank=sorted((o for o, _ in unpaid), key=lambda o: (-debt(o), o)),
    )


def _points(events):
    day = 0
    holdings, expires = {}, {}
    earned, spent, incoming, outgoing, expired = [Counter() for _ in range(5)]
    loss, moves, cost, split, ignored, curve = [[] for _ in range(6)]
    for i, (action, *args) in enumerate(events):
        if action == "tick":
            day += 1
            for a, wallet in sorted(holdings.items()):
                lost = sum(wallet.pop(k) for k in list(wallet) if expires[k] == day)
                if lost:
                    loss.append((day, a, lost))
                    expired[a] += lost
        elif action == "earn":
            a, n, life = args
            expires[i] = day+life
            holdings.setdefault(a, Counter())[i] = n
            earned[a] += n
        else:
            a, n = args[0], args[-1]
            wallet = holdings.get(a, {})
            if sum(wallet.values()) < n or action == "move" and a == args[1]:
                ignored.append(i)
            else:
                if action == "move":
                    b = args[1]
                    moves.append((i, a, b, n))
                    outgoing[a] += n
                    incoming[b] += n
                    holdings.setdefault(b, Counter())
                else:
                    spent[a] += n
                for index, k in enumerate(sorted(wallet, key=lambda k: (expires[k], k))):
                    take = min(n, wallet[k])
                    if action == "move":
                        holdings[b][k] += take
                    else:
                        cost.append((i, k, take))
                    wallet[k] -= take
                    if not wallet[k]:
                        del wallet[k]
                    if index == 1:
                        split.append(i)
                    n -= take
                    if not n:
                        break
        curve.append(sum(sum(w.values()) for w in holdings.values()))
    ids = sorted(holdings)
    balance = {a: sum(holdings[a].values()) for a in ids}
    lots = sorted((a, expires[k], k, n) for a in ids for k, n in holdings[a].items())
    due, soon, owners, left = [Counter() for _ in range(4)]
    for a, expiry, k, n in lots:
        due[expiry] += n
        owners[k] += 1
        left[k] += n
        if expiry == day+1:
            soon[a] += n
    return dict(
        balance=sorted(balance.items()), lots=lots, expiry=sorted(due.items()), next=sorted(soon.items()),
        earned=[(a, earned[a]) for a in ids], spent=[(a, spent[a]) for a in ids],
        flow=[(a, incoming[a], outgoing[a]) for a in ids], expired=[(a, expired[a]) for a in ids],
        loss=loss, moves=moves, cost=cost, split=split, ignored=ignored,
        empty=[a for a in ids if not balance[a]], shared=sorted(k for k in owners if owners[k] > 1),
        left=[(k, left[k]) for k in expires], total=sum(balance.values()), curve=curve,
        peak=max(curve, default=0), rank=sorted(ids, key=lambda a: (-balance[a], -spent[a], a)),
    )


# Each pair explores a different ordering of dependent operations. Sample
# prefixes for intermediate state and permutations for missing prerequisites.
_TICK = ("tick",)
_ISSUE = ("issue",)
_STREAMS = (
    ("quote", _quotes, [
        ("take", 4), ("offer", 4, 2, 3, 6, 2), ("offer", 3, 2, 2, 9, 2),
        ("offer", 1, 7, 1, 19, 3), _TICK, ("offer", 1, 2, 2, 10, 2),
        _TICK, ("take", 4), ("offer", 4, 8, 1, 4, 2), ("take", 1),
        ("drop", 4), ("offer", 4, 2, 3, 2, 2), ("take", 4), ("offer", 4, 5, 1, 2, 3),
        ("drop", 1), ("offer", 7, 6, 5, 8, 1), ("offer", 2, 6, 2, 20, 2),
    ], [
        ("offer", 8, 5, 2, 4, 1), ("drop", 8), ("drop", 8),
        ("offer", 8, 3, 5, 1, 1), _TICK, ("offer", 1, 7, 1, 2, 3),
        ("offer", 4, 7, 2, 3, 3), ("offer", 8, 3, 7, 4, 2),
        ("offer", 8, 3, 7, 4, 2), _TICK, ("take", 8), _TICK, ("take", 4), _TICK,
    ]),
    ("sub", _subscriptions, [
        _ISSUE, ("pay", 2, 12), ("start", 2, 3, 4), ("start", 1, 1, 5),
        ("pay", 1, 10), _ISSUE, ("pause", 2), ("plan", 2, 1, 1), _ISSUE,
        ("plan", 2, 2, 3), ("resume", 2), _ISSUE, ("pay", 2, 6), _ISSUE,
        ("start", 2, 2, 2), ("plan", 1, 2, 2), ("pay", 1, 4), ("pause", 2),
    ], [
        ("start", 8, 3, 3), ("start", 4, 1, 9), ("pay", 4, 18), ("pay", 8, 18),
        _ISSUE, ("plan", 8, 1, 6), ("plan", 4, 3, 3), _ISSUE,
        ("pause", 8), ("pause", 4), _ISSUE, ("plan", 8, 5, 1), ("resume", 8),
        ("pay", 8, 2), _ISSUE, _ISSUE, _ISSUE,
    ]),
    ("deal", _discounts, [
        ("buy", 7, 19), ("set", 4, 20, 50, 10, 2), ("set", 1, 20, 25, 12, 1),
        ("buy", 3, 40), ("buy", 3, 40), ("refund", 3), ("buy", 3, 40),
        ("set", 1, 20, 25, 12, 1), ("refund", 6), ("refund", 6),
        ("refund", 0), ("buy", 3, 20), ("buy", 3, 20), ("buy", 1, 20), ("refund", 99),
    ], [
        ("set", 5, 1, 1, 4, 2), ("buy", 8, 1), ("buy", 8, 100), ("buy", 8, 117),
        ("set", 5, 2, 100, 20, 3), ("buy", 8, 13), ("buy", 7, 4), ("refund", 2),
        ("set", 2, 3, 90, 20, 3), ("buy", 7, 31), ("buy", 8, 30), ("refund", 9),
        ("refund", 10), ("buy", 2, 29),
    ]),
    ("ride", _rides, [
        ("job", 8, 3, 2), ("job", 3, 3, 2), ("job", 2, 10, 5), ("job", 6, 2, 4),
        ("finish", 8), ("add", 4, 5), ("add", 2, 4), ("job", 7, 2, 3),
        ("cancel", 8), ("finish", 3), ("cancel", 2), ("finish", 7),
        ("add", 4, 9), ("job", 3, 1, 2), ("cancel", 3), ("job", 5, 8, 2),
    ], [
        ("add", 9, 8), ("add", 1, 5), ("add", 4, 5), ("job", 3, 5, 2),
        ("job", 2, 4, 5), ("job", 9, 7, 9), ("job", 7, 5, 4),
        ("job", 6, 1, 3), ("job", 8, 4, 7), ("finish", 9), ("finish", 3),
        ("cancel", 2), ("job", 5, 4, 6), ("finish", 5),
    ]),
    ("return", _returns, [
        ("ask", 3, 2, 1), ("sale", 2, 6, 10), ("ask", 3, 2, 2),
        ("ask", 1, 2, 3), ("ask", 4, 2, 2), ("ok", 1), ("send", 2, 3),
        ("deny", 3), ("ask", 4, 2, 2), ("ok", 4), ("ask", 2, 2, 1),
        ("ok", 2), ("send", 2, 8), ("ok", 3), ("send", 2, 1), ("sale", 2, 4, 6),
    ], [
        ("sale", 8, 3, 2), ("sale", 3, 3, 11), ("ask", 9, 8, 1),
        ("ask", 2, 3, 1), ("ok", 9), ("ok", 2), ("send", 3, 1),
        ("ask", 6, 8, 2), ("ok", 6), ("ask", 2, 3, 2),
        ("ask", 5, 3, 1), ("ask", 1, 3, 1), ("ok", 5), ("deny", 1),
    ]),
    ("point", _points, [
        ("earn", 8, 5, 3), ("earn", 8, 2, 1), ("earn", 8, 3, 3),
        ("move", 8, 2, 4), ("move", 2, 8, 3), ("redeem", 8, 3),
        ("move", 8, 8, 2), ("move", 8, 7, 20), _TICK, ("earn", 2, 3, 2),
        ("move", 8, 2, 5), ("redeem", 2, 5), _TICK, _TICK, ("redeem", 8, 1),
    ], [
        ("redeem", 7, 1), ("earn", 1, 6, 1), ("move", 1, 7, 3), ("earn", 7, 4, 1),
        ("earn", 7, 7, 2), ("move", 7, 4, 4), ("redeem", 4, 1), _TICK,
        ("move", 7, 3, 7), ("earn", 7, 2, 3), ("move", 3, 4, 2),
        ("redeem", 3, 3), _TICK, _TICK, ("redeem", 7, 2),
    ]),
)


def cases():
    """Yield independent (function name, event list, exact result) triples."""
    rng = Random(216)
    for prefix, evaluate, first, second in _STREAMS:
        samples = [[]]
        for stream in (first, second):
            samples.extend(stream[:i] for i in range(1, len(stream)+1))
            samples.extend(rng.sample(stream, len(stream)) for _ in range(3))
        for events in samples:
            for suffix, result in evaluate(events).items():
                yield f"{prefix}_{suffix}", deepcopy(events), result
