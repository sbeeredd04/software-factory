SCHEMA = 2


def banner():
    return 'Refnud console'


def reconcile(events):
    accepted = {}
    receipts = set()
    repeats = []
    for event in events:
        key = event['payment'], event['op']
        receipt = event['receipt']
        if key in accepted:
            if accepted[key] != event:
                raise ValueError('conflicting replay')
            repeats.append(receipt)
        elif receipt in receipts:
            raise ValueError('receipt belongs to another adjustment')
        else:
            receipts.add(receipt)
            accepted[key] = event.copy()
    return accepted, repeats


def unique(events):
    return list(reconcile(events)[0].values())


def balance(events, payment):
    return sum(e['cents'] for e in unique(events) if e['payment'] == payment)


def staff(events):
    summary = {}
    for event in unique(events):
        payment = event['payment']
        count, total = summary.get(payment, (0, 0))
        summary[payment] = count + 1, total + event['cents']
    return sorted((payment, *values) for payment, values in summary.items())


def export(events, version=1):
    if version not in (1, 2):
        raise ValueError('unsupported schema')
    fields = ('payment', 'op', 'cents')
    if version == 2:
        fields = ('receipt', *fields)
    return [tuple(event[field] for field in fields) for event in unique(events)]


def pending(expected, events):
    accepted, _ = reconcile(events)
    return [key for key in expected if key not in accepted]


def adjustments(events, limit):
    return sorted(unique(events), key=lambda e: (-e['cents'], e['payment'], e['op']))[:limit]


def audit(events):
    return reconcile(events)[1]


def settle(journal, payment, op, cents):
    event = journal.find(payment, op)
    if event is None:
        event = journal.issue(payment, op, cents)
    elif event['cents'] != cents:
        raise ValueError('amount mismatch')
    return event.copy()


def recover(journal, requests):
    successful, unresolved = [], []
    for request in requests:
        try:
            successful.append(settle(journal, *request))
        except (TimeoutError, InterruptedError):
            unresolved.append(request)
    return unique(successful), unresolved
