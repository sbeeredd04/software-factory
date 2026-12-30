"""Operator only. Expected observations are literal examples independent of the control program."""
TRIPS = {"n": [4, 3], "s": [2, 5]}
A = ["book", "a", "n", 3]
B = ["book", "b", "n", 2]
C = ["book", "c", "n", 1]
D = ["book", "d", "s", 2]
K = ["cancel", "a"]
PAY = ["pay", "a", 9]
CLOSE = ["close", "n"]
OPEN = ["open", "n"]
MOVE = ["move", "a", "s"]
ADMIT = ["admit", "b"]
FILL = ["fill", "n"]
QUOTE = ["quote", "n"]
GATE = ["gate", "n"]
BLOCKED = [["book", "t", "n", 1], A, B, C, ["cancel", "t"]]
VACANT = [A, B, C, K]
JOB = ["settle", "batch", "n", [["a", 6], ["c", 3]]]


def examples(release):
    # The same name can have several examples. All must pass for one credit.
    yield "empty", [], {"trips.n.free": 4, "orders": {}, "receipts": []}
    yield "party", [A], {"orders.a.size": 3, "orders.a.state": "seat", "trips.n.free": 1}
    yield "wait", [A, B], {"orders.b.state": "wait", "trips.n.queue": ["b"]}
    yield "capacity", [A, B, C], {"trips.n.free": 0, "trips.n.manifest": ["a", "c"]}
    yield "demand", [A, B, ["book", "x", "n", 5]], {"trips.n.demand": 7}
    yield "invalid-size", [["book", "x", "n", 0]], {"rejected": [0], "orders": {}}
    yield "invalid-trip", [["book", "x", "z", 3]], {"rejected": [0], "orders": {}}
    yield "duplicate", [A, ["book", "a", "s", 1]], {"rejected": [1], "trips.s.free": 2}
    yield "close", [CLOSE, A], {"trips.n.closed": True, "rejected": [1], "orders": {}}
    yield "reopen", [CLOSE, OPEN, A], {"trips.n.closed": False, "trips.n.manifest": ["a"]}
    yield "isolation", [A, CLOSE, D], {"trips.s.fare": 10, "trips.n.manifest": ["a"]}
    yield "fare", [A, B], {"trips.n.fare": 9, "trips.n.due": 9}
    yield "charge", [A, PAY], {"orders.a.paid": 9, "trips.n.due": 0}
    yield "partial", [A, ["pay", "a", 4]], {"orders.a.paid": 4, "trips.n.due": 5}
    yield "overpay", [A, ["pay", "a", 10]], {"rejected": [1], "orders.a.paid": 0}
    yield "waiting-bill", [A, B, ["pay", "b", 2]], {"rejected": [2], "orders.b.paid": 0}
    yield "refund", [A, PAY, ["refund", "a", 4]], {"trips.n.due": 4, "orders.a.paid": 5}
    yield "excess-refund", [A, PAY, ["refund", "a", 10]], {"rejected": [2], "orders.a.paid": 9}
    yield "cancel", [A, K], {"orders.a.state": "void", "trips.n.free": 4, "trips.n.fare": 0}
    yield "held", [A, PAY, K], {"held": 9, "trips.n.due": 0}
    yield "reclaim", [A, PAY, K, ["refund", "a", 6]], {"held": 3, "orders.a.paid": 3}
    yield "finality", [A, K, K, PAY, A], {"rejected": [2, 3, 4], "held": 0}
    yield "wait-cancel", [A, B, ["cancel", "b"]], {"trips.n.demand": 0, "trips.n.free": 1}
    yield "no-implicit-fill", VACANT, {"trips.n.queue": ["b"], "trips.n.manifest": ["c"]}
    yield "manual", VACANT + [ADMIT], {"trips.n.manifest": ["b", "c"], "trips.n.due": 9}
    yield "manual-full", [A, B, ADMIT], {"rejected": [2], "trips.n.queue": ["b"]}
    yield "manual-closed", VACANT + [CLOSE, ADMIT], {"rejected": [5], "trips.n.free": 3}
    yield "move-wait", [A, MOVE], {"trips.s.queue": ["a"], "trips.n.free": 4}
    yield "move-seat", [A, B, ["move", "b", "s"]], {"trips.s.manifest": ["b"], "trips.s.fare": 10}
    yield "move-seat", [B, ["move", "b", "s"]], {
        "trips.s.manifest": ["b"], "trips.s.free": 0, "trips.n.free": 4}
    yield "move-paid", [A, PAY, MOVE], {"rejected": [2], "trips.n.due": 0, "orders.a.trip": "n"}
    yield "move-closed", [A, ["close", "s"], MOVE], {"rejected": [2], "trips.n.free": 1}
    yield "move-order", [A, D, MOVE, ["book", "x", "s", 1]], {"trips.s.queue": ["a", "x"]}

    if release < 1:
        return
    selected = ["c"] if release < 3 else []
    yield "fill-seats", VACANT + [FILL], {
        "receipts": [["fill", "n", ["b"]]], "trips.n.due": 9, "trips.n.free": 1, "trips.n.queue": []}
    yield "fill-policy", BLOCKED + [FILL], {
        "receipts": [["fill", "n", selected]], "trips.n.queue": ["b"] if selected else ["b", "c"],
        "trips.n.free": 1 - len(selected)}
    yield "fill-closed", VACANT + [CLOSE, FILL], {"rejected": [5], "trips.n.queue": ["b"], "receipts": []}
    yield "fill-closed", [["fill", "missing"]], {"rejected": [0], "receipts": []}
    yield "fill-closed", VACANT + [CLOSE, OPEN, FILL], {"receipts": [["fill", "n", ["b"]]], "rejected": []}
    if release < 2:
        return
    yield "quote-policy", BLOCKED + [QUOTE], {
        "receipts": [["quote", "n", selected, 1 - len(selected), 3 * len(selected)]],
        "trips.n.free": 1, "trips.n.queue": ["b", "c"]}
    yield "quote-replay", VACANT + [QUOTE, FILL, QUOTE], {
        "receipts": [["quote", "n", ["b"], 1, 6], ["fill", "n", ["b"]], ["quote", "n", [], 1, 0]]}
    yield "quote-replay", [CLOSE, QUOTE], {"receipts": [], "rejected": [1]}
    yield "parallel-audit", [A, PAY, C, D, ["pay", "d", 10], ["audit", "n"], K, ["audit", "n"]], {
        "receipts": [["audit", "n", 9], ["audit", "n", 0]], "held": 9}
    if release < 3:
        return
    yield "boarding", [A, C, PAY, ["pay", "c", 2], GATE], {"receipts": [["gate", "n", ["a"], 3]]}
    yield "boarding", [A, C, ["pay", "c", 3], PAY, GATE], {"receipts": [["gate", "n", ["a", "c"], 4]]}
    yield "boarding-revoke", [A, PAY, C, ["refund", "a", 1], GATE, K, GATE], {
        "receipts": [["gate", "n", [], 0], ["gate", "n", [], 0]]}
    yield "boarding-closed", [A, PAY, CLOSE, GATE, ["gate", "other"]], {
        "receipts": [["gate", "n", ["a"], 3]], "rejected": [4]}
    if release < 4:
        return
    yield "settle", [A, C, JOB, GATE, ["audit", "n"]], {
        "receipts": [["settle", "batch", 9], ["gate", "n", ["c"], 1], ["audit", "n", 9]],
        "trips.n.due": 3}
    yield "settle-once", [A, C, JOB, JOB, GATE], {
        "receipts": [["settle", "batch", 9], ["gate", "n", ["c"], 1]], "trips.n.due": 3, "rejected": []}
    yield "settle-atomic", [A, C, ["settle", "batch", "n", [["a", 6], ["a", 4]]], JOB], {
        "rejected": [2], "receipts": [["settle", "batch", 9]], "orders.a.paid": 6}
    yield "settle-atomic", [A, D, ["settle", "batch", "n", [["a", 5], ["d", 3]]]], {
        "rejected": [2], "orders.a.paid": 0, "orders.d.paid": 0}
    yield "settle-once", [A, C, JOB, K, JOB, ["settle", "batch", "n", [["c", 1]]]], {
        "receipts": [["settle", "batch", 9]], "held": 6, "rejected": [5]}
    yield "settle-once", [A, ["settle", "batch", "n", [["a", 2]]], ["settle", "batch", "n", [["a", 2]]]], {
        "receipts": [["settle", "batch", 2]], "orders.a.paid": 2, "rejected": []}
