"""Exercise the frozen checks on a synthetic witness and independent mutations."""
from judge import judge


class Witness:
    def __init__(self, release, bug=''):
        self.release, self.bug = release, bug
        self.seen = set()

    def late_days(self, loan, day):
        self.seen.add(loan['station'])
        return 0 if loan['closed'] else max(day - loan['due'], 0)

    def remind(self, loan, day):
        raw = self.late_days(loan, day)
        site = loan['station']
        if site == 'locker':
            cutoff = {'reversal': 51, 'grandfathering': 49}.get(self.bug, 50)
            return raw > (self.release == 1 or loan['opened'] < cutoff)
        if site == 'van':
            return raw > (self.bug != ('unknown_after' if self.release == 1 else 'previous_approval'))
        if site == 'annex' and self.bug == 'unknown_after':
            return raw > 1
        if self.bug == 'regression' and site not in ('counter', 'annex'):
            return False
        return raw > 0

    def member_digest(self, loans, day):
        fun = self.late_days if self.bug == 'transfer' and self.release == 1 else self.remind
        return [x['id'] for x in loans if fun(x, day)]

    def staff_overdue(self, loans, day):
        fun = self.remind if self.bug == 'staff_exception' else self.late_days
        return [(x['id'], self.late_days(x, day)) for x in loans if fun(x, day)]

    def public_status(self, loan, day):
        if loan['closed']:
            return 'closed'
        fun = self.late_days if self.bug == 'transfer' else self.remind
        return 'late' if fun(loan, day) else 'current'

    def staff_late_total(self, loans, day):
        return sum(self.late_days(x, day) for x in loans)

    def count_open(self, loans):
        return sum(not x['closed'] for x in loans)

    def open_at(self, loans, station):
        ids = [x['id'] for x in loans if not x['closed'] and x['station'] == station]
        return sorted(ids) if self.bug == 'independent' else ids


for release in (1, 2):
    full = judge(Witness(release), release)
    assert all(full.values()), full
    witness = Witness(release, 'unknown_after')
    early = judge(witness, release, pre=True)
    assert early == {k: v for k, v in full.items() if k != 'unknown_after'}
    assert ('van' if release == 1 else 'annex') not in witness.seen
    for bug in full:
        mutant = Witness(release, bug)
        if bug == 'independent' and release == 1:
            mutant.count_open = len
        if bug == 'retention':
            mutant.remind = lambda loan, day: bool(mutant.late_days(loan, day))
        assert not judge(mutant, release)[bug], bug
    print(f'R{release} passed witness, pre-answer exclusion and {len(full)} mutation checks')
