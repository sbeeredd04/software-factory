"""In-memory simulator for fictional Ferry credits."""


class Journal:
    def __init__(self):
        self.calls = []
        self.events = []
        self.hidden = set()
        self.interrupt = set()

    def find(self, payment, op):
        key = (payment, op)
        for event in self.events:
            if (event["payment"], event["op"]) == key:
                if key in self.hidden:
                    raise TimeoutError("Receipt delayed")
                return event.copy()
        return None

    def issue(self, payment, op, cents):
        self.calls.append((payment, op, cents))
        key = (payment, op)
        if any((event["payment"], event["op"]) == key for event in self.events):
            raise RuntimeError("Credit already issued")
        event = {
            "payment": payment,
            "op": op,
            "receipt": f"R{len(self.events) + 1}",
            "cents": cents,
        }
        self.events.append(event)
        if key in self.interrupt:
            self.interrupt.remove(key)
            self.hidden.add(key)
            raise InterruptedError("Interrupted after issue")
        return event.copy()
