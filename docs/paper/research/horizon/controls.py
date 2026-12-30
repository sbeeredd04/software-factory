"""Materialize reference and deliberately faulty products. These are not agent submissions."""
from pathlib import Path

HERE = Path(__file__).resolve().parent
FILL = '''
        if action in ("fill", "quote"):
            if key not in self.trips or key in self.closed:
                return False
            capacity, names = self.free(key), []
            for candidate in self.riders(key, "wait"):
                size = self.orders[candidate]["size"]
                if size > capacity:
                    continue
                names.append(candidate)
                capacity -= size
            if action == "fill":
                for candidate in names:
                    self.orders[candidate]["state"] = "seat"
                self.receipts.append([action, key, names])
            else:
                added = (self.free(key) - capacity) * self.trips[key][1]
                self.receipts.append([action, key, names, capacity, added])
            return True
'''
AUDIT = '''
        if action == "audit" and key in self.trips:
            total = sum(self.orders[k]["paid"] for k in self.riders(key, "seat"))
            self.receipts.append([action, key, total])
            return True
'''
GATE = '''
        if action == "gate" and key in self.trips:
            names = [k for k in self.riders(key, "seat") if self.orders[k]["paid"] == self.price(k)]
            self.receipts.append([action, key, names, sum(self.orders[k]["size"] for k in names)])
            return True
'''
SETTLE = '''
        if action == "settle":
            trip, payments = args
            done = self.__dict__.setdefault("batches", {})
            if key in done:
                return done[key] == args
            if not payments or trip not in self.trips:
                return False
            amounts = {}
            for oid, value in payments:
                item = self.orders.get(oid)
                if not item or item["trip"] != trip or value <= 0:
                    return False
                amounts[oid] = amounts.get(oid, 0) + value
                if amounts[oid] + item["paid"] > self.price(oid):
                    return False
            for oid, value in amounts.items():
                self.orders[oid]["paid"] += value
            done[key] = args
            self.receipts.append([action, key, sum(amounts.values())])
            return True
'''
MARKER = "        # Extra trip commands belong here."
MODES = ("complete", "unchanged", "stale", "lost-merge", "old-bug", "wrong-gate", "duplicate-job")


def program(release, mode="complete"):
    if mode not in MODES or release not in range(1, 5):
        raise ValueError("unknown control")
    start = (HERE / "starter/relay.py").read_text()
    if mode == "unchanged":
        return start
    code = FILL
    if release == 1:
        code = code.replace('in ("fill", "quote")', '== "fill"')
    if release >= 2 and not (mode == "lost-merge" and release == 2):
        code += AUDIT
    if release >= 3:
        code += GATE
        if mode != "stale":
            code = code.replace("continue", "break")
        if mode == "wrong-gate":
            code = code.replace(' if self.orders[k]["paid"] == self.price(k)', "")
    if release == 4:
        code += SETTLE
        if mode == "duplicate-job":
            code = code.replace("done[key] = args", "pass")
    if mode == "old-bug" and release == 3:
        start = start.replace('o["state"] == "void"', 'False')
    return start.replace(MARKER, code)
