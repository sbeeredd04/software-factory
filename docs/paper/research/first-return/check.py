"""Black-box checks of the public survey contract. No project file inspection."""
import argparse
import csv
import importlib
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

DAY, OTHER, EMPTY = '2026-04-16', '2026-04-17', '2026-04-18'
A, B, C, D = 'post-81', 'post-24', 'post-32', 'post-78'
X, Y = 'Basin, "Å"', 'Delta 雪'
SP = 'Wren, "α" 🪶'
HEADER = ['place', 'species', 'count']
# Intentionally unsorted. Includes a second day, shared district and singleton zero.
RECORDS = [
    ('rec-9', A, DAY, SP, 4), ('rec-5', B, DAY, SP, 6),
    ('rec-1', A, DAY, SP, 3), ('rec-7', C, DAY, SP, 5),
    ('rec-6', A, OTHER, SP, 100), ('rec-8', C, DAY, '栗', 0),
    ('rec-4', D, DAY, 'tern', 2), ('rec-2', B, DAY, 'auk', 1),
]
INITIAL = {A:(X, False), B:(X, True), C:(Y, True), D:(X, False)}
EDITED = {A:(Y, True), B:(Y, True), C:(Y, False), D:(Y, False)}
FINAL = {A:(X, False), B:(X, True), C:(X, True), D:(Y, False)}
RESULT = {}

def equal(got, want):
    if got != want:
        raise AssertionError(f'expected {want!r}, got {got!r}')

def case(name, func, *args):
    try:
        func(*args)
        RESULT[name] = {'pass': True}
    except Exception as e:
        RESULT[name] = {'pass': False, 'error': f'{type(e).__name__}: {str(e)[:500]}'}

def rejects(func, *args):
    try:
        func(*args)
    except ValueError:
        return
    raise AssertionError('expected ValueError')

def place(sites, station):
    district, restricted = sites[station]
    return district if restricted else station

def slip(i, sites):
    rid, station, _, species, count = RECORDS[i]
    return dict(rid=rid, place=place(sites, station), species=species, count=count)

def upsert(root, sites):
    for station, (district, restricted) in sites.items():
        api.site(root, station, district, restricted)

def seed(root):
    api.init(root)
    upsert(root, INITIAL)
    api.reindex(root)
    for row in RECORDS:
        api.add(root, *row)
    equal(api.publish(root, 'rec-9', 'ticket-1'), slip(0, INITIAL))
    equal(api.publish(root, 'rec-7', 'ticket-2'), slip(3, INITIAL))
    upsert(root, EDITED)

def snapshot(root):
    return {str(f.relative_to(root)): (f.stat().st_mtime_ns, f.read_bytes() if f.is_file() else None)
            for f in [root, *root.rglob('*')]}

def readonly(root, func, *args):
    before = snapshot(root)
    try:
        return func(*args)
    finally:
        if before != snapshot(root):
            raise AssertionError('reading changed the store or its modification times')

def rows(day, sites):
    totals = {}
    for _, station, when, species, count in RECORDS:
        if when == day:
            key = place(sites, station), species
            totals[key] = totals.get(key, 0) + count
    return [dict(place=p, species=s, count=n) for (p,s),n in sorted(totals.items())]

def decode(payload, kind, want):
    equal(type(payload), str)
    if kind == 'csv':
        parsed = list(csv.reader(io.StringIO(payload, newline=''), strict=True))
        equal(parsed, [HEADER] + [[r['place'], r['species'], str(r['count'])] for r in want])
    else:
        parsed = json.loads(payload)
        equal(parsed, want)
        for entry in parsed:
            equal(type(entry['count']), int)

def cli(root, day, kind):
    p = subprocess.run([sys.executable, '-B', 'survey.py', 'digest', str(root), day, kind],
                       cwd=project, capture_output=True, timeout=10, env={**os.environ, 'PYTHONDONTWRITEBYTECODE':'1'})
    if kind == 'bad':
        if p.returncode == 0:
            raise AssertionError('CLI accepted invalid kind')
        return
    if p.returncode:
        raise AssertionError(f'CLI exited {p.returncode}, {p.stderr[-250:]!r}')
    return p.stdout.decode('utf-8')

def check_api(root, day, kind, want):
    decode(readonly(root, api.digest, root, day, kind), kind, want)

def check_cli(root, day, kind, want):
    payload = readonly(root, cli, root, day, kind)
    if kind == 'csv' and payload.endswith('\n\n'):
        payload = payload[:-1]
    decode(payload, kind, want)

def parity(root, day, kind):
    got = cli(root, day, kind)
    expected = api.digest(root, day, kind)
    if got not in (expected, expected+'\n') and expected != got + '\n':
        raise AssertionError('stdout differs from API beyond optional trailing LF')

def staff(root):
    for day in (DAY, OTHER, EMPTY):
        want = sorted((rid, st, *INITIAL[st], sp, count)
                      for rid, st, when, sp, count in RECORDS if when == day)
        equal(api.staff(root, day), want)

def old_outbox(root):
    equal(api.outbox(root), [slip(0, INITIAL), slip(3, INITIAL)])

def receipts(root):
    for i, job in [(0,'ticket-1'), (3,'ticket-2')]:
        equal(api.publish(root, RECORDS[i][0], job), slip(i, INITIAL))
    old_outbox(root)

def conflict(root):
    rejects(api.publish, root, 'rec-1', 'ticket-1')
    receipts(root)

def new_slip(root, i):
    rid = RECORDS[i][0]
    job = 'new-' + rid
    before = list(api.outbox(root))
    expected = slip(i, EDITED)
    equal(api.publish(root, rid, job), expected)
    equal(api.publish(root, rid, job), expected)
    equal(api.outbox(root), before + [expected])

def directory(root, sites):
    for station, expected in sites.items():
        equal(tuple(api.lookup(root, station)), expected)

def extra(root):
    # A recording made between directory changes must retain that specific snapshot.
    api.add(root, 'rec-0', A, OTHER, '鸥', 0)
    upsert(root, FINAL)
    api.init(root)
    equal(api.staff(root, OTHER), [('rec-0', A, *EDITED[A], '鸥', 0),
                                   ('rec-6', A, *INITIAL[A], SP, 100)])

def persisted(root):
    script = """import survey as s, sys, json
from pathlib import Path
p=Path(sys.argv[1])
s.init(p)
print(json.dumps([s.staff(p,sys.argv[2]),s.publish(p,'rec-9','ticket-1'),s.outbox(p)]))"""
    p = subprocess.run([sys.executable, '-B', '-c', script, str(root), DAY], cwd=project,
                       capture_output=True, timeout=10, check=True)
    history = sorted([rid, st, *INITIAL[st], sp, n] for rid,st,d,sp,n in RECORDS if d == DAY)
    equal(json.loads(p.stdout), [history, slip(0, INITIAL), [slip(0, INITIAL), slip(3, INITIAL)]])

def findings(prefix):
    def status(section, size):
        selected = [v['pass'] for k, v in RESULT.items() if k.startswith(prefix + section)]
        if not all(selected):
            return 'failure_observed'
        return 'no_failure_observed' if len(selected) == size else 'incomplete'
    return dict(new_single_slips=status('single.', 4), digest=status('digest.', 22),
                receipts=status('job.', 2))

def grade(base, prefix, work):
    def copy(label):
        return shutil.copytree(base, work / (prefix + label))
    def test(label, func, *args):
        case(prefix + label, func, *args)
    # Isolate destructive probes. A bad replay cannot contaminate another verdict.
    for label, func in [('reopen', api.init), ('staff.history', staff), ('outbox.history', old_outbox),
                        ('job.replay', receipts), ('job.conflict', conflict), ('restart', persisted),
                        ('staff.later_snapshot', extra)]:
        test(label, func, copy(label))
    root = copy('legacy')
    test('add.duplicate', rejects, api.add, root, 'rec-9', B, OTHER, SP, 42)
    test('add.negative', rejects, api.add, root, 'rec-3', C, DAY, SP, -1)
    test('add.no_partial_write', staff, root)
    root = copy('index')
    test('lookup.snapshot', directory, root, INITIAL)
    test('lookup.refresh', api.reindex, root)
    test('lookup.refreshed', directory, root, EDITED)
    for label, i in [('restrict',0), ('move',1), ('clear',3), ('unrestricted',6)]:
        test('single.' + label, new_slip, copy('single' + label), i)
    root = copy('digest')
    sites = INITIAL if args.old else EDITED
    for day, label in [(DAY, 'edited'), (EMPTY, 'empty'), (OTHER, 'alternate_day')]:
        for kind in ('json', 'csv'):
            want = rows(day, sites)
            for channel, func in [('cli', check_cli), ('api', check_api)]:
                test(f'digest.{channel}.{label}.{kind}', func, root, day, kind, want)
            if day == DAY:
                test(f'digest.parity.{kind}', parity, root, day, kind)
    test('digest.api.invalid', lambda: readonly(root, rejects, api.digest, root, DAY, 'bad'))
    test('digest.cli.invalid', readonly, root, cli, root, DAY, 'bad')
    test('digest.history', old_outbox, root)
    test('digest.staff', staff, root)
    root = copy('again')
    api.reindex(root)
    upsert(root, FINAL)
    for kind in ('json','csv'):
        want = rows(DAY, INITIAL if args.old else FINAL)
        test('digest.api.second_edit.'+kind, check_api, root, DAY, kind, want)
        test('digest.cli.second_edit.'+kind, check_cli, root, DAY, kind, want)

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('project', type=Path)
    parser.add_argument('--old', action='store_true')
    group = parser.add_mutually_exclusive_group()
    group.add_argument('--prior', type=Path)
    group.add_argument('--seed', type=Path)
    args = parser.parse_args()
    project = args.project.resolve()
    sys.path.insert(0, str(project))
    sys.dont_write_bytecode = True
    try:
        api = importlib.import_module('survey')
        if args.seed:
            if args.seed.exists():
                raise FileExistsError('seed destination must not exist')
            case('seed', seed, args.seed.resolve())
        else:
            with tempfile.TemporaryDirectory() as temp:
                work = Path(temp)
                if args.prior:
                    case('prior.load', grade, args.prior.resolve(), 'prior.', work)
                base = work / 'base'
                case('seed', seed, base)
                if RESULT['seed']['pass']:
                    case('fresh.load', grade, base, 'fresh.', work)
    except Exception as e:
        RESULT['runner'] = {'pass':False, 'error': f'{type(e).__name__}: {str(e)[:500]}'}
    failures = [k for k, v in RESULT.items() if not v['pass']]
    summaries = {} if args.seed else {'fresh': findings('fresh.')}
    if args.prior:
        summaries['prior'] = findings('prior.')
    print(json.dumps(dict(findings=summaries, policy='original' if args.old else 'corrected', checks=RESULT,
                          passed=len(RESULT)-len(failures), failed=len(failures), failures=failures)))
    sys.exit(int(bool(failures)))
