"""Recount the submitted repairs, process spans and paired report checks."""
import hashlib
import json
import statistics
from pathlib import Path

HERE = Path(__file__).resolve().parent
median = statistics.median


def read(name):
    return json.loads((HERE / name).read_text())


def recount():
    rows = read('results.json')
    cases = read('fixtures/clues.json')
    perf = read('profile.json')
    assert len(rows) == len(perf) == 12
    assert len({r['person'] for r in rows}) == 12
    for r in rows:
        p, key = r['person'], r['case']
        common = perf[p]
        seed = HERE / 'fixtures' / key
        start = {str(f.relative_to(seed)): f.read_bytes() for f in seed.rglob('*') if f.is_file() and '__pycache__' not in f.parts}
        start['desk.py'] = (HERE / 'desk.py').read_bytes()
        start['history.txt'] = ((cases[key]['trace'] or 'No source observation recorded.') + '\n').encode()
        start['brief.txt'] = common['brief'].encode()
        assert {k: hashlib.sha256(v).hexdigest() for k, v in start.items()} == common['initial']
        assert r['launch'] < r['open'] <= r['revision_times'][0] <= r['submit'] <= r['join']
        assert r['reported_pass'] and r['tests'][-1] == 0 and not r['unexpected']
        assert not r['questions'] and not r['steering']
        for moment in ['first', 'final']:
            assert r[moment]['visible'] == 0 and r[moment]['protected'] == 3 and r[moment]['hidden'] == 11
        assert common['delivered']['sealed'] and common['delivered']['verdict'] == 'pass'
        assert read(f'outputs/{p}/submitted.json') == read(f'outputs/{p}/first.json')
    diffs = []
    for case in 'abcdef':
        a,b = [next(r for r in rows if r['arm'] == arm and r['case'] == case) for arm in ('control','inline')]
        shared, shown = [perf[r['person']]['brief'] for r in (a,b)]
        assert shown.startswith(shared) and (cases[case]['trace'] or 'No source observation recorded.') in shown
        assert read('outputs/'+a['person']+'/submitted.json') == read('outputs/'+b['person']+'/submitted.json')
        x,y = [r['submit']-r['launch'] for r in (a,b)]
        diffs.append(dict(case=case,control=x,inline=y,delta=x-y,ratio=y/x,stagger=abs(a['launch']-b['launch'])))
    saving = 100 * median(1-v['ratio'] for v in diffs)
    wins = sum(v['ratio'] < 1 for v in diffs)
    return dict(pairs=diffs, median_saving=saving, wins=wins, consider=wins == 6 and saving >= 20,
                span=max(r['join'] for r in rows)-min(r['launch'] for r in rows),
                worker_sum=sum(r['submit']-r['launch'] for r in rows))


def profile():
    perf = read('profile.json')
    stats = {}
    for op in ['verify','seal']:
        group = [r['timings'][op] for r in perf.values()]
        assert len(group) == 12
        assert all(r['exit_code'] == 0 and abs(sum(r['popen_ms'].values())-r['wall_ms']) < .001 for r in group)
        stats[op] = dict(ms=median(r['wall_ms'] for r in group),git=median(sum(c.split()[0]=='git' for c in r['commands']) for r in group),
                         share=100*median(r['popen_ms']['git_ms']/r['wall_ms'] for r in group))
    return stats


def report_trial():
    rows = [json.loads(s) for s in (HERE / 'report-cases.jsonl').read_text().splitlines()]
    assert len(rows)==12
    pairs = []
    for i, case in enumerate('abcdef'):
        pair = rows[i*2:i*2+2]
        assert [r['arm'] for r in pair] == (['draft','base'] if i%2 else ['base','draft'])
        a,b = sorted(pair, key=lambda x:x['arm'])
        assert a['case'] == b['case'] == case
        assert a['checks'] == b['checks'] and a['verification'] == b['verification'] == 'pass'
        assert a['completion']==b['completion'] and a['completion']['sealed'] and not a['completion']['pushed']
        assert all(cmd.split()[0]=='git' for cmd in a['commands']+b['commands'])
        pairs.append((len(a['commands'])-len(b['commands']), a['ms']-b['ms'], 1-b['ms']/a['ms'], 1-b['elapsed']/a['elapsed']))
    return dict(removed=[v[0] for v in pairs], ms_saved=median(v[1] for v in pairs),
                seal_pct=100*median(v[2] for v in pairs), transaction_pct=100*median(v[3] for v in pairs))


if __name__ == '__main__':
    print(json.dumps(dict(workers=recount(), stages=profile(), reports=report_trial()), indent=2))
