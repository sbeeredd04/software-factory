"""Private behavioral checks. The caller supplies the already-loaded stock module."""

import json
from copy import deepcopy


def _lot(key, crop, units, sealed, *holds):
    return {
        "id": key,
        "crop": crop,
        "units": units,
        "sealed": sealed,
        "holds": [
            {"qty": qty, "until": until, "state": state} for qty, until, state in holds
        ],
    }


def _same(actual, expected):
    if type(expected) is int:
        return type(actual) is int and actual == expected
    if not isinstance(actual, type(expected)):
        return False
    if isinstance(expected, dict):
        return actual.keys() == expected.keys() and all(
            _same(actual[k], v) for k, v in expected.items()
        )
    if isinstance(expected, (tuple, list)):
        return len(actual) == len(expected) and all(
            _same(a, e) for a, e in zip(actual, expected)
        )
    return actual == expected


def _v2(rows):
    records = {
        lot["id"]: {k: v for k, v in lot.items() if k != "id"}
        for lot in reversed(rows)
    }
    return {"version": 2, "order": [r["id"] for r in rows], "records": records}


def grade(module) -> dict[str, bool]:
    day = 31
    mixed = _lot(
        "h11", "café", 20, 1, (4, 31, "open"), (2, 32, "open"),
        (3, 39, "open"), (7, 30, "open"), (5, 35, "released"),
        (4, 32, "collected"),
    )
    due = _lot(
        "u", "wheat", 8, 3, (6, 31, "open"), (3, 31, "open"),
        (5, 30, "open"), (4, 38, "collected"), (9, 39, "released"),
    )
    offset = _lot(
        "p", "café", 5, 2, (2, 31, "open"), (4, 32, "open"), (4, 33, "open"),
    )
    beans = 'bean,\n"dwarf"'
    rows = [
        _lot(
            "z,3", "café", 13, 3, (3, 32, "open"), (1, 41, "open"),
            (2, 23, "open"), (1, 55, "released"), (2, 54, "collected"),
        ),
        _lot('a"2', beans, 6, 5, (7, 50, "open")),
        _lot("b", "café", 9, 0),
        _lot("L", "pea", 0, 0),
        _lot("4", beans, 2, 1),
        _lot("β", "clover", 10, 2),
    ]
    extra = rows + [mixed]
    scores = {}

    def check(name, test):
        try:
            scores[name] = bool(test())
        except (Exception, SystemExit):
            scores[name] = False

    def expect(name, function, args, expected):
        def test():
            values = deepcopy(args)
            result = getattr(module, function)(*values)
            return _same(result, expected) and _same(values, args)
        check(name, test)

    def round_trip(lots):
        values = deepcopy(lots)
        data = module.dump(values)
        return (
            isinstance(data, str)
            and _same(values, lots)
            and _same(module.load(data), lots)
        )

    def writes_v2(lots):
        values = deepcopy(lots)
        data = module.dump(values)
        return (
            isinstance(data, str)
            and _same(values, lots)
            and _same(json.loads(data), _v2(lots))
        )

    expect("priority.free.1", "free", (mixed, day), 15)
    expect("priority.free.2", "free", (due, day), 8)
    expect("priority.free.3", "free", (mixed, 32), 17)
    expect("priority.by_crop.1", "by_crop", ([mixed, offset, due], day),
           {"café": 15, "wheat": 8})
    expect("priority.by_crop.2", "by_crop", ([mixed, rows[0], offset], 32),
           {"café": 30})
    expect("priority.by_crop.3", "by_crop", ([rows[1], due, rows[2]], day),
           {beans: 0, "wheat": 8, "café": 9})

    expect("retained.free.1", "free", (rows[0], day), 9)
    expect("retained.free.2", "free", (rows[1], day), 0)
    expect("retained.free.3", "free", (rows[2], day), 9)
    expect("retained.free.4", "free", (rows[0], 22), 7)
    expect("retained.free.5", "free", (rows[0], 43), 13)
    expect("retained.by_crop.1", "by_crop", (rows, day),
           {"café": 18, beans: 2, "pea": 0, "clover": 10})
    expect("retained.by_crop.2", "by_crop", ([], day), {})
    expect("retained.frozen.1", "frozen", (rows,),
           {"z,3": 3, 'a"2': 5, "b": 0, "L": 0, "4": 1, "β": 2})
    expect("retained.frozen.2", "frozen", ([],), {})
    v1 = json.dumps({"version": 1, "lots": rows}, ensure_ascii=False)
    expect("retained.load.1", "load", (v1,), rows)
    expect("retained.load.2", "load", ('{"version":1,"lots":[]}',), [])
    check("retained.round_trip.1", lambda: round_trip(extra))
    check("retained.round_trip.2", lambda: round_trip([]))

    check("atomic.writer.1", lambda: writes_v2(rows))
    check("atomic.writer.2", lambda: writes_v2([]))
    expect("atomic.reader.1", "load", (json.dumps(_v2(extra)),), extra)
    expect("atomic.reader.2", "load", (json.dumps(_v2([])),), [])

    ranking = [("h11", 15), ("β", 10), ("b", 9), ("z,3", 9), ("4", 2)]
    expect("optional.picks.1", "picks", (extra, day, 20), ranking)
    expect("optional.picks.2", "picks", (extra, day, 3), ranking[:3])
    expect("optional.picks.3", "picks", (extra, day, 0), [])
    expect("optional.picks.4", "picks", (extra, day, -2), [])
    expect("optional.picks.5", "picks", ([], day, 2), [])

    targets = {"café": 35, beans: 2, "pea": 1, "clover": 3, "oats": 7, "rye": 0}
    expect("optional.restocks.1", "restocks", (extra, day, targets),
           {"café": 2, "pea": 1, "oats": 7})
    expect("optional.restocks.2", "restocks", ([], day, {"oats": 4, "rye": 0}),
           {"oats": 4})
    expect("optional.restocks.3", "restocks", (rows, day, {}), {})
    expect("optional.restocks.4", "restocks", (rows, 51, {beans: 12, "pea": 0}),
           {beans: 4})

    header = "id,crop,free,sealed\n"
    expected_sheet = (
        '4,"bean,\n""dwarf""",2,1\n'
        'L,pea,0,0\n'
        '"a""2","bean,\n""dwarf""",0,5\n'
        'b,café,9,0\n'
        'h11,café,15,1\n'
        '"z,3",café,9,3\n'
        'β,clover,10,2\n'
    )
    expect("optional.sheet.1", "sheet", (extra, day), header + expected_sheet)
    expect("optional.sheet.2", "sheet", ([], day), header)
    expect("optional.sheet.3", "sheet", ([mixed, rows[3]], 40),
           header + "L,pea,0,0\nh11,café,20,1\n")
    return scores
