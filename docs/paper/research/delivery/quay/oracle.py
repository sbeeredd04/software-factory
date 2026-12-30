"""Independent terminal report definitions. Read no worker files here."""
from collections import Counter
from itertools import accumulate, groupby
import random


def fixtures():
    yield []
    yield [(1, "dock", "solo", -4)]
    yield [(1, "B", "a", 0), (1, "B", "a", 0), (1, "A", "z", -3),
           (2, "A", "z", 3), (4, "B", "z", 4), (4, "A", "a", -7),
           (4, "C", "z", 2), (4, "A", "a", -7), (7, "B", "z", 0)]
    rng = random.Random(1081)
    for count in [2, 7, 11, 23, 54, 80]:
        days = sorted(rng.randint(1, 15) for _ in range(count))
        yield [(day, rng.choice(["A", "B", "Z", "AA"]), rng.choice(["r", "s", "zz", "rt"]),
                rng.randint(-4, 4)) for day in days]


def reference(rows):
    def mode(items):
        return min(items, key=lambda a: (-items.count(a), a))

    def groups(ix):
        return {key: [r for r in rows if r[ix] == key] for key in sorted({r[ix] for r in rows})}

    def add(**values):
        for key, value in values.items():
            out[key] = value

    def group(key, **values):
        for name, value in values.items():
            out.setdefault(name, {})[key] = value

    def edges(seq):
        return list(zip(seq, seq[1:]))

    out = {}
    docks, users, days = map(groups, [1, 2, 0])
    for dock, part in docks.items():
        ds, _, us, units = zip(*part)
        balances = list(accumulate(units, initial=0))
        group(dock, footfall=len(part), received=sum(max(x, 0) for x in units),
              dispatched=-sum(min(x, 0) for x in units), idle=units.count(0),
              dock_span=max(ds)-min(ds)+1, dock_users=sorted(set(us)), dock_days=sorted(set(ds)),
              dock_last=part[-1], dock_peak=max(balances), dock_low=min(balances),
              below=sum(x < 0 for x in balances), recovery=sum(x < 0 <= y for x, y in edges(balances)),
              quiet_gap=max([0] + [y-x-1 for x, y in edges(ds)]),
              bursts=sum(key == dock for key, _ in groupby(r[1] for r in rows)))
    for user, part in users.items():
        ds, places, _, units = zip(*part)
        shifts = [key for key, _ in groupby(places)]
        group(user, loads=sum(units), gross=sum(map(abs, units)), calls=list(places),
              routes=shifts, switches=len(shifts)-1, home=mode(places), carrier_days=len(set(ds)),
              best=max(part, key=lambda r: abs(r[3])),
              counterparties=sorted({r[2] for r in rows if r[1] in places} - {user}),
              direct=edges(places),
              carrier_net_days={d: sum(r[3] for r in part if r[0] == d) for d in set(ds)},
              fresh=[d for i, d in enumerate(ds) if places[i] not in places[:i]],
              absence=max([0] + [b-a for a, b in edges(ds)]),
              distance=sum(abs(b-a) for a, b in edges(units)))
    for d, part in days.items():
        _, places, names, units = zip(*part)
        close = [r for r in rows if r[0] <= d]
        group(d, totals=sum(units), daily_flow=(sum(max(x, 0) for x in units), -sum(min(x, 0) for x in units)),
              busiest=mode(places), daily_users=len(set(names)), closes=sum(r[3] for r in close),
              snapshots={k: sum(r[3] for r in close if r[1] == k) for k in {r[1] for r in close}},
              daily_range=(min(units), max(units)), repeats=len(part)-len(set(zip(places, names))),
              new_docks=sorted(k for k in set(places) if docks[k][0][0] == d),
              returners=sorted(set(names) & {r[2] for r in days.get(d-1, [])}),
              daily_winners=sorted(k for k in set(places) if sum(r[3] for r in part if r[1] == k) > 0),
              double_shift=sorted({r[2] for r in part if r[3] > 0} & {r[2] for r in part if r[3] < 0}))
    vals = [r[3] for r in rows]
    pairs = [r[1:3] for r in rows]
    net = list(accumulate(vals))
    rises = [1] * len(vals)
    for i in range(1, len(vals)):
        if vals[i] > vals[i-1]:
            rises[i] += rises[i-1]
    zeros = [list(group) for flag, group in groupby(range(len(vals)), key=lambda i: vals[i] == 0) if flag]
    add(missing=sorted(set(range(min(days, default=0), max(days, default=0))) - days.keys()),
        balanced_days=[d for d in days if out["totals"][d] == 0], running=net,
        underwater=[i for i, x in enumerate(net) if x < 0],
        records=[i for i, x in enumerate(net) if x > max([0]+net[:i])],
        drawdown=max([0]+[max([0]+net[:i])-x for i, x in enumerate(net)]),
        duplicate_rows=[r for i, r in enumerate(rows) if r in rows[:i]],
        first_pairs=list(dict.fromkeys(pairs)),
        pair_net={k: sum(r[3] for r in rows if r[1:3] == k) for k in set(pairs)},
        pair_runs=[(*k, len(list(g))) for k, g in groupby(pairs)],
        adjacent=dict(Counter(edges([r[1] for r in rows]))),
        inversions=sum(x > y for i, x in enumerate(vals) for y in vals[i+1:]),
        plateaus=[(g[0], g[-1]) for g in zeros], longest_rise=max(rises, default=0),
        stranded=sorted(k for k in docks if sum(r[3] for r in docks[k]) < 0),
        last_out=[r for i, r in enumerate(rows) if r[3] < 0 and not any(t[1] == r[1] and t[3] < 0 for t in rows[i+1:])])
    return out


def core(rows):
    return {"manifest": [r[::2] for r in rows],
            "ledger": {k: sum(r[-1] for r in rows if r[1] == k) for k in {r[1] for r in rows}}}


def later():
    a, b, z, x, y = [(1, "A", "r", u) for u in (2, -4, 0, None, 6)]
    c, d, e = (1, "B", "r", 4), (1, "A", "s", 3), (2, "A", "r", None)
    for raw, kept in [([a, c, d, b, c, x], [a, c, d, c]), ([a, z, x], [a]), ([a, e], [a]),
                      ([x, x, y], [y]), ([a, c, x, x, y], [c, y]), ([a, b, x, x], []),
                      ([c, d, x], [c, d]), ([], []), ([z], [z])]:
        yield raw, dict(core(kept), resolve=kept)
