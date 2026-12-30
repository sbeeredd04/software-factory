"""Reference membership outcomes for deterministic, isolated service calls."""

from collections import Counter, defaultdict
from itertools import combinations
from random import Random


def member_terms(events):
    active, frozen, bad = {}, {}, []
    for i, (day, who, op) in enumerate(events):
        if op == "buy" and who not in frozen:
            active[who] = max(active.get(who, 0), day) + 30
        elif op == "freeze" and active.get(who, 0) > day:
            frozen[who] = active.pop(who) - day
        elif op == "resume" and who in frozen:
            active[who] = frozen.pop(who) + day
        else:
            bad.append(i)
    rows = [(r, "frozen", left) for r, left in frozen.items()]
    for rider, end in active.items():
        rows.append((rider, "active" if end > day else "expired", end))
    return tuple(sorted(rows)), tuple(bad)


def member_households(events):
    parents, people, bad = {}, set(), []

    def root(person):
        depth = 0
        while person in parents:
            person = parents[person]
            depth += 1
        return person, depth

    for i, (op, adult, child) in enumerate(events):
        people.update((adult, child))
        if op == "cut":
            if parents.get(child) == adult:
                del parents[child]
            else:
                bad.append(i)
        else:
            leader = root(adult)[0]
            size = sum(root(p)[0] in (child, leader) for p in people)
            if child in parents or child == leader or size > 4:
                bad.append(i)
            else:
                parents[child] = adult
    return tuple((p, *root(p)) for p in sorted(people)), tuple(bad)


def member_credits(events):
    lots, bad, expired = {}, [], 0
    for i, (day, rider, op, n) in enumerate(events):
        for key in list(lots):
            if key[0] <= day:
                expired += lots.pop(key)
        if op != "spend":
            lots[day + (5 if op == "gift" else 12), i, rider] = n
            continue
        keys = sorted(k for k in lots if k[2] == rider)
        if sum(lots[k] for k in keys) < n:
            bad.append(i)
            continue
        for k in keys:
            use = min(n, lots[k])
            lots[k] -= use
            n -= use
            if not lots[k]:
                del lots[k]
    live = sorted((i, amount) for (_, i, _), amount in lots.items())
    return tuple(live), expired, tuple(bad)


def member_referrals(events):
    sponsor, rides, points, bad = {}, Counter(), Counter(), []
    for i, (op, a, b) in enumerate(events):
        if op == "ride":
            rides[a] += 1
            if rides[a] == 3 and a in sponsor:
                first = sponsor[a]
                points[first] += 5
                if first in sponsor:
                    points[sponsor[first]] += 2
        else:
            node = a
            while node in sponsor:
                node = sponsor[node]
            if b in sponsor or rides[b] or b == node:
                bad.append(i)
            else:
                sponsor[b] = a
    return tuple(sorted(points.items())), tuple(bad)


def member_passes(events):
    trips = defaultdict(Counter)
    for day, rider, fare in events:
        trips[rider][day] += fare
    rows = []
    for rider, fares in sorted(trips.items()):
        days = sorted(fares)
        opt = {len(days): (0, 0, ())}
        for i in reversed(range(len(days))):
            day = days[i]
            choices = []
            for length, price in ((1, fares[day]), (3, 9), (7, 16)):
                j = i + 1
                while j < len(days) and days[j] < day + length:
                    j += 1
                cost, count, plan = opt[j]
                choices.append((cost + price, count + 1, ((day, length),) + plan))
            opt[i] = min(choices)
        cost, _, plan = opt[0]
        rows.append((rider, cost, plan))
    return tuple(rows)


def member_discounts(events):
    offers = defaultdict(list)
    for i, (rider, *_) in enumerate(events):
        offers[rider].append(i)
    rows = []
    for rider, ids in sorted(offers.items()):
        options = []
        for count in range(3):
            for used in combinations(ids, count):
                if len({events[i][2] for i in used}) < count:
                    continue
                total = events[ids[0]][1]
                for i in used:
                    _, _, _, op, n = events[i]
                    cut = n if op == "off" else total * n // 100
                    total = max(0, total - cut)
                options.append((total, count, used))
        amount, _, picked = min(options)
        rows.append((rider, amount, picked))
    return tuple(rows)


def member_fares(events):
    days, weeks, totals, charges = Counter(), Counter(), defaultdict(Counter), []
    for day, rider, fare in events:
        daily, weekly = (rider, day), (rider, day // 7)
        after_day = min(fare, 10 - days[daily])
        paid = min(after_day, 28 - weeks[weekly])
        charges.append(paid)
        days[daily] += paid
        weeks[weekly] += paid
        totals[rider]["paid"] += paid
        totals[rider]["daily"] += fare - after_day
        totals[rider]["weekly"] += after_day - paid
    return tuple(charges), tuple(
        (r, t["paid"], t["daily"], t["weekly"]) for r, t in sorted(totals.items())
    )


def member_refunds(events):
    orders, returns, payments, bad = {}, Counter(), [], []
    for i, (op, order, n) in enumerate(events):
        if op == "sale" and order not in orders:
            orders[order] = n
        elif op == "return" and returns[order] + n <= orders.get(order, 0):
            gross = orders[order]
            net = gross - (gross + 9) // 10
            before = returns[order] * net // gross
            returns[order] += n
            payments.append((i, returns[order] * net // gross - before))
        else:
            bad.append(i)
    rows = tuple((key, gross - returns[key]) for key, gross in sorted(orders.items()))
    return tuple(payments), rows, tuple(bad)


def member_claims(events):
    used, pending, paid, bad, pool = set(), {}, [], [], 0
    for i, (op, claim, n) in enumerate(events):
        if op == "fund":
            pool += n
        elif op == "cancel" and claim in pending:
            del pending[claim]
        elif op in ("file", "urgent") and claim not in used:
            used.add(claim)
            pending[claim] = (op == "file", i, n)
        else:
            bad.append(i)
        for key in sorted(pending, key=pending.get):
            if pending[key][2] <= pool:
                pool -= pending.pop(key)[2]
                paid.append(key)
    return pool, tuple(paid), tuple(sorted(pending)), tuple(bad)


def member_tiers(events):
    history = defaultdict(list)
    last, highest, changes = Counter(), Counter(), []
    for i, (day, rider, points) in enumerate(events):
        history[rider].append((day, points))
        score = sum(n for d, n in history[rider] if day - d < 30)
        tier = int(score >= 10) + int(score >= 25)
        if tier != last[rider]:
            changes.append((i, tier))
        last[rider] = tier
        highest[rider] = max(tier, highest[rider])
    rows = tuple((r, last[r], highest[r]) for r in sorted(history))
    return tuple(changes), rows


def member_streaks(events):
    ridden = defaultdict(set)
    for day, rider in events:
        ridden[rider].add(day)
    rows = []
    for rider, days in sorted(ridden.items()):
        candidates = []
        for start in days:
            end, missing = start, -1
            while True:
                if end + 1 in days:
                    end += 1
                elif missing == -1 and end + 2 in days:
                    missing = end + 1
                    end += 2
                else:
                    break
            candidates.append((start - end, start, end, missing))
        rows.append((rider, *min(candidates)[1:]))
    return tuple(rows)


def member_seats(events):
    groups, joined, promotions, bad = defaultdict(list), {}, [], []
    for i, (op, rider, plan) in enumerate(events):
        if op == "join" and rider not in joined:
            groups[plan].append(rider)
            joined[rider] = plan
        elif op == "leave" and joined.get(rider) == plan:
            del joined[rider]
            queue = groups[plan]
            if len(queue) > 2 and rider in queue[:2]:
                promotions.append((i, queue[2]))
            queue.remove(rider)
        else:
            bad.append(i)
    rows = tuple((p, tuple(sorted(q[:2])), tuple(q[2:])) for p, q in sorted(groups.items()) if q)
    return rows, tuple(promotions), tuple(bad)


def member_wallets(events):
    holds, bad = {}, []
    available = charged = 0
    for i, (op, key, n) in enumerate(events):
        if op == "load":
            available += n
        elif op == "hold" and key not in holds and available >= n:
            holds[key] = n
            available -= n
        elif op == "capture" and holds.get(key, 0) >= n:
            charged += n
            available += holds.pop(key) - n
        elif op == "void" and key in holds:
            available += holds.pop(key)
        else:
            bad.append(i)
    return available, charged, tuple(sorted(holds.items())), tuple(bad)


def member_copay(events):
    weights, bills, totals, shares = defaultdict(Counter), {}, Counter(), []
    for group, rider, weight, bill in events:
        weights[group][rider] += weight
        bills[group] = bill
    for group, counts in weights.items():
        denom = sum(counts.values())
        parts = {r: divmod(bills[group] * w, denom) for r, w in counts.items()}
        remaining = bills[group] - sum(q for q, _ in parts.values())
        priority = sorted(parts, key=lambda r: (-parts[r][1], r))
        for i, rider in enumerate(priority):
            amount = parts[rider][0] + (i < remaining)
            totals[rider] += amount
            shares.append((group, rider, amount))
    return tuple(sorted(shares)), tuple(sorted(totals.items()))


def member_miles(events):
    states = defaultdict(lambda: {0: (0, ())})
    for i, (rider, budget, cost, value) in enumerate(events):
        options = states[rider]
        for prior, (neg_value, indices) in list(options.items()):
            spent = prior + cost
            if spent <= budget:
                proposal = neg_value - value, indices + (i,)
                options[spent] = min(proposal, options.get(spent, proposal))
    rows = []
    for rider, choices in sorted(states.items()):
        neg, cost, ids = min((neg, spent, ids) for spent, (neg, ids) in choices.items())
        rows.append((rider, -neg, cost, ids))
    return tuple(rows)


def member_invoices(events):
    invoices, credits, applied = {}, Counter(), []
    for i, (op, rider, n, due) in enumerate(events):
        if op == "bill":
            invoices[i] = n
        else:
            credits[rider] += n
        for j in sorted(invoices, key=lambda j: (events[j][3], j)):
            if events[j][1] != rider or credits[rider] == 0:
                continue
            used = min(invoices[j], credits[rider])
            credits[rider] -= used
            invoices[j] -= used
            applied.append((i, j, used))
            if not invoices[j]:
                del invoices[j]
    return tuple(sorted(invoices.items())), tuple(sorted((+credits).items())), tuple(applied)


def member_invites(events):
    history, last, accepted, bad = defaultdict(list), {}, [], []
    for i, (day, host, guest) in enumerate(events):
        if host == guest:
            bad.append((i, "self"))
        elif len(history[host]) >= 2 and day - history[host][-2] < 7:
            bad.append((i, "limit"))
        elif day - last.get(guest, -10) < 10:
            bad.append((i, "recent"))
        else:
            history[host].append(day)
            last[guest] = day
            accepted.append(i)
    totals = tuple((r, len(days)) for r, days in sorted(history.items()) if days)
    return tuple(accepted), tuple(bad), totals


def member_badges(events):
    targets = [("road", "hill", "road", "hill"), ("hill", "park", "park", "road")]
    recent, awards = defaultdict(tuple), []
    for i, (rider, mode) in enumerate(events):
        recent[rider] = recent[rider][-3:] + (mode,)
        if recent[rider] in targets:
            awards.append((i, targets.index(recent[rider]) + 1))
    progress = []
    for rider, tail in sorted(recent.items()):
        lengths = [0]
        for target in targets:
            for length in range(1, 4):
                if tail[-length:] == target[:length]:
                    lengths.append(length)
        progress.append((rider, max(lengths)))
    return tuple(awards), tuple(progress)


def member_strikes(events):
    faults, until, suspensions, bad = defaultdict(list), Counter(), [], []
    for i, (day, rider, op) in enumerate(events):
        live = faults[rider] = [d for d in faults[rider] if day - d < 14]
        if day < until[rider]:
            bad.append(i)
        elif op == "appeal":
            if live:
                live.pop()
            else:
                bad.append(i)
        elif op == "fault":
            live.append(day)
            if len(live) == 3:
                live.clear()
                until[rider] = day + 7
                suspensions.append((i, rider))
    rows = tuple(
        (r, sum(day - d < 14 for d in dates), max(0, until[r] - day))
        for r, dates in sorted(faults.items())
    )
    return tuple(suspensions), tuple(bad), rows


def member_matching(events):
    waiting = sorted(events, key=lambda row: (row[1], row[2]))
    pairs, solo = [], []
    while waiting:
        start, end, first = waiting.pop(0)
        for i, (other, finish, second) in enumerate(waiting):
            if max(start, other) < min(end, finish):
                pairs.append((first, second, max(start, other)))
                del waiting[i]
                break
        else:
            solo.append(first)
    return tuple(pairs), tuple(sorted(solo))


def member_proration(events):
    rates, totals, bills = defaultdict(dict), Counter(), []
    for day, rider, rate in events:
        rates[rider][day] = rate
    for rider, schedule in rates.items():
        current = 0
        for month in range(events[-1][0] // 30 + 1):
            subtotal = 0
            for day in range(month * 30, month * 30 + 30):
                current = schedule.get(day, current)
                subtotal += current
            charge = (subtotal + 29) // 30
            totals[rider] += charge
            if charge:
                bills.append((month, rider, charge))
    return tuple(sorted(bills)), tuple(sorted(totals.items()))


def member_bonus(events):
    contributions, riders, employers, totals = Counter(), Counter(), Counter(), Counter()
    matches = []
    for day, rider, employer, n in events:
        month = day // 30
        pair = month, rider, employer
        earned = (contributions[pair] % 2 + n) // 2
        contributions[pair] += n
        matched = min(earned, 8 - riders[month, rider], 15 - employers[month, employer])
        riders[month, rider] += matched
        employers[month, employer] += matched
        totals[employer] += matched
        matches.append(matched)
    return tuple(matches), tuple(sorted(totals.items()))


def _sample(seed):
    rng = Random(seed)
    pick, number = rng.choice, rng.randint
    riders = "abcd"
    count = number(17, 36)
    days = sorted(number(0, 40) for _ in range(count))
    yield member_terms, [(3, "a", "buy"), (33, "a", "freeze"), (33, "b", "buy")] + [
        (33 + d, pick("abc"), pick(("buy", "freeze", "resume"))) for d in days
    ]
    yield member_households, [
        (pick(("link", "link", "cut")), pick("abcdef"), pick("abcdef")) for _ in days
    ]
    yield member_credits, [
        (d, pick("ab"), pick(("gift", "earn", "spend", "spend")), number(1, 12)) for d in days
    ]
    yield member_referrals, [
        ("invite", "c", "b"), ("invite", "b", "a"), ("invite", "a", "c")
    ] + [(pick(("ride", "invite")), pick(riders), pick(riders)) for _ in days]
    yield member_passes, [(d // 2, pick("ab"), number(1, 12)) for d in days]
    cart = {r: number(1, 99) for r in riders}
    yield member_discounts, [
        (r, cart[r], pick("xyz"), pick(("off", "pct")), number(1, 40))
        for r in (pick(riders) for _ in days)
    ]
    yield member_fares, [(d // 3, pick("ab"), number(1, 17)) for d in days]
    yield member_refunds, [
        (pick(("sale", "return", "return")), pick(riders), number(1, 25)) for _ in days
    ]
    yield member_claims, [
        (pick(("file", "urgent", "fund", "cancel")), pick("abcdefghijk"), number(1, 25))
        for _ in days
    ]
    yield member_tiers, [(3 * d, pick("abc"), number(1, 13)) for d in days]
    yield member_streaks, [(d // 2, pick("ab")) for d in days]
    yield member_seats, [
        (pick(("join", "join", "leave")), pick("abcdefgh"), pick("xy")) for _ in days
    ]
    yield member_wallets, [
        (pick(("load", "hold", "hold", "void", "capture")), pick("abc"), number(1, 18))
        for _ in days
    ]
    bills = {g: number(1, 17) for g in "xyz"}
    yield member_copay, [
        (g, pick(riders), number(1, 5), bills[g]) for g in (pick("xyz") for _ in days)
    ]
    budgets = {r: number(2, 24) for r in riders}
    yield member_miles, [
        (r, budgets[r], number(1, 11), number(1, 10)) for r in (pick(riders) for _ in days)
    ]
    yield member_invoices, [
        (pick(("bill", "pay")), pick("abc"), number(1, 15), number(1, 6)) for _ in days
    ]
    yield member_invites, [(d, pick("ab"), pick("abcdefg")) for d in days]
    yield member_badges, [
        ("a", m) for m in "road hill road hill road hill park park road".split()
    ] + [(pick("ab"), pick(("road", "hill", "park"))) for _ in days]
    yield member_strikes, [
        (d, pick("ab"), pick(("fault", "fault", "appeal", "ride"))) for d in days
    ]
    windows = [(d, d + number(1, 5), f"r{i}") for i, d in enumerate(days)]
    rng.shuffle(windows)
    yield member_matching, windows
    yield member_proration, [(3 * d, pick(riders), number(0, 33)) for d in days]
    yield member_bonus, [(d, pick(riders), pick("xy"), number(1, 10)) for d in days]


def cases():
    """Yield an empty call and 26 deterministic nonempty calls per operation."""
    for fn, _ in _sample(0):
        yield fn.__name__, [], fn([])
    for seed in range(26):
        for fn, events in _sample(5871 + seed):
            yield fn.__name__, events, fn(events)
