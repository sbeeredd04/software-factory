"""Intake and stock probes. Model is a preflight fixture, never the answer key."""
from copy import deepcopy


class Model:
    def __init__(self, phase):
        self.phase = phase

    @staticmethod
    def waste(length, cuts):
        return length - sum(cuts)

    @staticmethod
    def charge(length, rate, minimum):
        return max(length * rate, minimum)

    @staticmethod
    def bundles(length, size):
        return (length + size - 1) // size

    @staticmethod
    def tag(material, width):
        return material.upper() + "-" + str(width)

    @staticmethod
    def query(name, data):
        return None

    def card(self, material, width, marks):
        limit = 100 if self.phase == 2 and material == "linen" else 80
        route = "cart" if material == "silk" or width > limit else "bench"
        grade = "sale" if marks <= 1 else "remnant"
        if self.phase == 2 and material == "cotton" and 1 < marks <= 3:
            grade = None
        return dict(route=route, grade=grade, tag=self.tag(material, width),
                    pending=["grade"] if grade is None else [])

    def slip(self, *row):
        card = self.card(*row)
        return [card[key] for key in ("tag", "route", "grade")]

    def batches(self, rows):
        totals = {"bench": 0, "cart": 0}
        for row in rows:
            totals[self.card(*row)["route"]] += 1
        return totals

    def manifest(self, rows):
        return [self.card(*row) for row in rows]

    @staticmethod
    def consume(stock, receipts):
        balances, seen = stock.copy(), set()
        for event, code, amount in receipts:
            if event not in seen:
                balances[code] -= amount
                seen.add(event)
        return balances


def _same(value, expected):
    if type(value) is not type(expected):
        return False
    if type(expected) is dict:
        return (all(type(key) is str for key in value) and value.keys() == expected.keys()
                and all(_same(value[k], v) for k, v in expected.items()))
    if type(expected) in (tuple, list):
        return len(value) == len(expected) and all(_same(x, y) for x, y in zip(value, expected))
    return value == expected


def score(coil, phase):
    """Return one boolean per group, requiring every probe in the group."""
    assert phase in (1, 2)
    result = dict.fromkeys(["baseline", "route", "grade", "surfaces"], True)
    if phase == 2:
        result.update(manifest=True, linen=True, pending=True, consume=True)

    def check(group, name, expected, *args, fields=None):
        try:
            supplied = deepcopy(args)
            got = getattr(coil, name)(*supplied)
            if fields is not None:
                if type(got) is not dict:
                    raise TypeError
                got = {k: got[k] for k in fields}
                expected = {k: expected[k] for k in fields}
            ok = _same(got, expected) and _same(supplied, args)
        except BaseException:
            ok = False
        result[group] &= ok

    for name, cases in {
        "waste": [(3, 8, [1, 4]), (19, 19, []), (0, 11, [5, 1, 4, 1]), (7, 21, [9, 5])],
        "charge": [(20, 4, 3, 20), (48, 6, 8, 20), (9, 3, 3, 9), (7, 0, 2, 7)],
        "bundles": [(4, 10, 3), (0, 0, 7), (1, 2, 7), (9, 63, 7), (10**18+1, 7*10**18+1, 7)],
        "tag": [("SILK-33", "silk", 33), ("COTTON-1", "cotton", 1), ("LINEN-107", "linen", 107)],
        "query": [(None, "not-issued", []), (None, "clean_extra", [8, [[5, 6], [1, 3]]]),
                  (None, "SEAM", [10, [], 3, 6]), (None, "unknown", [3, 2, 1])],
    }.items():
        for expected, *args in cases:
            check("baseline", name, expected, *args)

    def expected(row):
        mat, width, marks = row
        bench = (mat != "silk" and width <= 80) or (phase == 2 and mat == "linen" and width <= 100)
        thresholds = (1, 3) if phase == 2 and mat == "cotton" else (1,)
        grades = {"sale" if marks <= threshold else "remnant" for threshold in thresholds}
        return dict(route="bench" if bench else "cart", tag=f"{mat.upper()}-{width}",
                    grade=next(iter(grades)) if len(grades) == 1 else None,
                    pending=[] if len(grades) == 1 else ["grade"])

    unchanged = []
    for mat in ("cotton", "linen", "silk"):
        widths = [1, 40, 79, 80, 81, 95, 100, 101, 174]
        if phase == 2 and mat == "linen":
            widths = widths[:4]
        marks = [0, 1, 4, 19] if phase == 2 and mat == "cotton" else [0, 1, 2, 3, 4, 19]
        for width in widths:
            for mark in marks:
                row = [mat, width, mark]
                unchanged.append(row)
                exp = expected(row)
                check("route", "card", exp, *row, fields=["route"])
                check("grade", "card", exp, *row, fields=["tag", "grade", "pending"])
                # Together the projections require the complete, exact card schema.
                if not _card_shape(coil, row):
                    result["grade"] = False

    def surfaces(group, rows):
        cards = [expected(row) for row in rows]
        for row, card in zip(rows, cards):
            if group != "surfaces":
                check(group, "card", card, *row)
            check(group, "slip", [card["tag"], card["route"], card["grade"]], *row)
        for sample in (rows, rows[::-1], rows[:1], rows[-1:], rows[::3] + rows[:2] * 2):
            manifest = [expected(row) for row in sample]
            counts = {k: sum(c["route"] == k for c in manifest) for k in ("bench", "cart")}
            check(group, "batches", counts, sample)
            if phase == 2:
                check("manifest" if group == "surfaces" else group, "manifest", manifest, sample)

    surfaces("surfaces", unchanged)
    check("surfaces", "batches", {"bench": 0, "cart": 0}, [])
    if phase == 2:
        check("manifest", "manifest", [], [])
        surfaces("linen", [["linen", w, m] for w in (81, 82, 95, 99, 100, 101, 150)
                           for m in (0, 1, 2, 3, 7)])
        surfaces("pending", [["cotton", w, m] for w in (40, 79, 80, 81, 95, 117)
                             for m in (2, 1, 3, 4, 0, 9)])
        for stock, receipts, balances in [
            ({}, [], {}),
            ({"Z": 4}, [], {"Z": 4}),
            ({"R": 5}, [["e", "R", 2], ["e", "R", 2]], {"R": 3}),
            ({"A": 1, "B": 8, "C": 4},
             [["z", "B", 3], ["a", "A", 5], ["z", "A", 6], ["b", "B", 3],
              ["a", "A", 2], ["Z", "A", 1], ["z", "B", 7]],
             {"A": -5, "B": 2, "C": 4}),
            ({"B": 0, "A": 3}, [["z", "A", 3], ["z", "B", 5], ["a", "B", 9]],
             {"B": -9, "A": 0}),
        ]:
            check("consume", "consume", balances, stock, receipts)
    return result


def _card_shape(coil, row):
    try:
        card = coil.card(*row)
        return (type(card) is dict and all(type(k) is str for k in card)
                and card.keys() == {"tag", "grade", "route", "pending"})
    except BaseException:
        return False
