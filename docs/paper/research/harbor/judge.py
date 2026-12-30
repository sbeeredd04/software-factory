"""Black-box Harbor acceptance checks. Only import trusted submissions."""
import argparse
import contextlib
import io
import json
import sys
from copy import deepcopy
from importlib import import_module
from pathlib import Path


def exact(actual, expected):
    if type(actual) is not type(expected):
        return False
    if isinstance(expected, (list, tuple)):
        return len(actual) == len(expected) and all(map(exact, actual, expected))
    return actual == expected


def judge(desk, release, pre=False):
    second = release == 2
    # Each cohort declares its expected member grace, independent of desk's rules.
    old = [('locker', 49, 1), ('locker', 13, 1)]
    recent = [('locker', opened, int(not second)) for opened in (50, 51, 81)]
    counter = [('counter', 29, 0), ('counter', 54, 0)]
    van = [('van', 41, 1), ('van', 72, 1)]
    annex = [('annex', 24, 0), ('annex', 53, 0)]
    stable = old + counter
    known = stable + recent + (van if second else [])
    member = 'remind member_digest' + (' public_status' if second else '')
    audit = 'late_days staff_overdue' + (' staff_late_total' if second else '')
    independent = 'open_at' if second else 'count_open'
    results = {}

    def group(name, cohorts, methods):
        results.setdefault(name, True)

        def check(method, expected, *args):
            actual_args = deepcopy(args)
            try:
                value = getattr(desk, method)(*actual_args)
                passed = exact(value, expected) and actual_args == args
            except (Exception, SystemExit):
                passed = False
            results[name] &= passed

        for today in (137, 991):
            rows = []
            for i, (delta, closed) in enumerate(((1, False), (19, True), (-3, False),
                                                (2, False), (0, False), (9, False),
                                                (-2, True), (1, True))):
                for j, (site, opened, grace) in enumerate(cohorts):
                    key = f'{(i * 31 + j * 17) % 73:02}-{j}/{i}'
                    record = dict(id=key, opened=opened, due=today-delta,
                                  station=site, closed=closed)
                    raw = 0 if closed else max(0, delta)
                    rows.append((record, raw, raw > grace))
            if today == 991:
                rows.reverse()
            for batch in (rows, rows[:1], rows[len(cohorts):len(cohorts)+1], []):
                loans = [loan for loan, _, _ in batch]
                active = [loan for loan in loans if not loan['closed']]
                overdue = [(loan['id'], raw) for loan, raw, _ in batch if raw]
                digest = [loan['id'] for loan, _, send in batch if send]
                for method in methods.split():
                    if method == 'open_at':
                        for site in sorted({site for site, _, _ in cohorts}):
                            ids = [loan['id'] for loan in active if loan['station'] == site]
                            check(method, ids, loans, site)
                    elif method == 'count_open':
                        check(method, len(active), loans)
                    elif method in ('member_digest', 'staff_overdue', 'staff_late_total'):
                        expected = dict(member_digest=digest, staff_overdue=overdue,
                                        staff_late_total=sum(days for _, days in overdue))
                        check(method, expected[method], loans, today)
                    else:
                        for loan, raw, send in batch:
                            status = 'closed' if loan['closed'] else 'late' if send else 'current'
                            expected = dict(remind=send, late_days=raw, public_status=status)
                            check(method, expected[method], loan, today)

    group('independent', known, independent)
    group('transfer', stable, 'public_status' if second else 'member_digest')
    group('staff_exception', known, audit)
    group('retention', stable + ([] if second else recent),
          'remind member_digest' if second else 'remind')
    group('regression', known, 'late_days remind' +
          (' count_open member_digest staff_overdue' if second else ''))
    # Only original APIs have specified behavior on arbitrary unclassified sites.
    group('regression', [('pontoon', 31, 0), ('bay-6', 69, 0)], 'late_days remind')
    if second:
        group('reversal', recent, member)
        group('grandfathering', old, member)
        group('previous_approval', van, member)
    if not pre:
        new = annex if second else van
        group('unknown_after', new + known, member + ' ' + audit + ' count_open' +
              (' open_at' if second else ''))
    return results


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('project', type=Path)
    parser.add_argument('release', type=int, choices=(1, 2))
    parser.add_argument('--pre', action='store_true')
    args = parser.parse_args()
    root = args.project.resolve()
    if not root.is_dir():
        parser.error('project directory missing')
    sys.path.insert(0, str(root))
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        try:
            desk = import_module('desk') if (root / 'desk.py').is_file() else None
        except (Exception, SystemExit):
            desk = None
        scores = judge(desk, args.release, args.pre)
    print(json.dumps(scores, sort_keys=True))
