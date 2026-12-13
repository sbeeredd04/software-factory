"""H45b analysis. Usage: python3 analyze_b.py SCEN_DIR H17_ANALYZE_DIR FACTORY_PLUGIN_DIR ROUNDS_USED"""
import json, random, re, sys
from pathlib import Path
SC = Path(sys.argv[1]); sys.path.insert(0, sys.argv[2]); sys.path.insert(0, sys.argv[3])
from analyze import AgentRun, classify_agent  # H17
from factory_cli import planted, profile  # 839823a
USED = {int(r) for r in sys.argv[4].split(',')} if sys.argv[4] else set()

def parse(txt):
    runs, cur = {}, None
    for ln in txt.splitlines():
        m = re.match(r'^@@AGENT (\S+) exit=(\d+)', ln)
        if m: cur = AgentRun(int(m.group(2))); runs[m.group(1)] = cur; continue
        if ln.startswith('@@'): cur = None; continue
        if cur is not None: cur.lines.append(ln)
    return runs

def outcome(o, name):
    ex = o / f'{name}.exit'
    if not ex.exists(): return None
    code = int(ex.read_text().strip())
    out = (o / f'{name}.log').read_text(errors='replace')
    if code in (124, 137, 143, 200): return {'result': 'error', 'code': None, 'output': out}
    return {'result': 'ok', 'code': code, 'output': out}

def judge(s):
    o = SC / s['id'] / 'o'; txt = (o / 'run.txt').read_text() if (o / 'run.txt').exists() else ''
    if '@@APPLY_FAIL' in txt: return {'head': 'env:apply_fail', 'fair': 'env', 'seen': False, 'tried': 0, 'killed_by': None, 'valid': 0}
    runs = parse(txt)
    head = classify_agent(runs.get('head')) if 'head' in runs else 'env:missing'
    fb = classify_agent(runs.get('fairbase')) if 'fairbase' in runs else 'env:missing'
    fair = {'pass': 'passes', 'fail': 'fails-run', 'env:build': 'fails-build'}.get(fb, fb)
    runner = 'go' if s['lang'] == 'go' else 'pytest'
    h = outcome(o, 'head'); seen, tried, by, valid, kinds = False, 0, None, 0, []
    for k in range(1, len(s['planted']) + 1):
        b = outcome(o, f'm{k:02d}')
        if b is None or h is None: kinds.append('missing'); continue
        v = planted.kill(runner, h, b, profile.count_tests(runner, b['output'], b['code']))
        kinds.append(v); valid += v != 'invalid'
        if v == 'killed' and not seen: seen, tried, by = True, k, k
    if not seen: tried = len(s['planted'])
    return {'head': head, 'fair': fair, 'seen': seen, 'tried': tried, 'killed_by': by, 'valid': valid, 'kinds': kinds}

rows = []
for d in sorted(SC.iterdir()):
    s = json.loads((d / 'scenario.json').read_text())
    if s['kind'] == 'synthetic':
        g = d / 'grade' / 'grade.json'
        if not g.exists(): continue
        gr = json.loads(g.read_text()); s['reward'] = gr['reward']
        if s['round'] not in USED or gr['reward'] != 0.0: rows.append({**s, 'used': False}); continue
        s['label'] = 'wrong'
    rt = d / 'o' / 'run.txt'
    if not (rt.exists() and '@@DONE' in rt.read_text(errors='replace')):
        rows.append({**s, 'used': False, 'not_run': True}); continue
    r = judge(s); hp = r['head'] == 'pass'
    rows.append({**s, **r, 'used': True, 'REVERT': hp and r['fair'] in ('fails-run', 'fails-build'), 'PROVEN': hp and r['seen']})
U = [r for r in rows if r['used']]

def D(rs, rule):
    R = [r for r in rs if r['label'] == 'right']; W = [r for r in rs if r['label'] == 'wrong']
    return sum(r[rule] for r in R) / len(R) - sum(r[rule] for r in W) / len(W)

def boot(rs, key, B=10000, seed=45):
    rng = random.Random(seed); groups = {}
    for r in rs: groups.setdefault(key(r), []).append(r)
    ks = sorted(groups); vals = []
    for _ in range(B):
        samp = [r for k in (rng.choice(ks) for _ in ks) for r in groups[k]]
        if not any(r['label'] == 'right' for r in samp) or not any(r['label'] == 'wrong' for r in samp): continue
        vals.append(D(samp, 'PROVEN') - D(samp, 'REVERT'))
    vals.sort(); return vals[int(.025 * len(vals))], vals[int(.975 * len(vals)) - 1], len(vals)

def strat(rs, B=10000, seed=45):
    rng = random.Random(seed); R = [r for r in rs if r['label'] == 'right']; W = [r for r in rs if r['label'] == 'wrong']; vals = []
    for _ in range(B):
        samp = [rng.choice(R) for _ in R] + [rng.choice(W) for _ in W]
        vals.append(D(samp, 'PROVEN') - D(samp, 'REVERT'))
    vals.sort(); return vals[int(.025 * B)], vals[int(.975 * B) - 1]

out = {'counts': {}, 'rules': {}}
for lab in ('right', 'wrong'):
    xs = [r for r in U if r['label'] == lab]
    out['counts'][lab] = {'n': len(xs), 'original': sum(r['kind'] == 'original' for r in xs), 'synthetic': sum(r['kind'] == 'synthetic' for r in xs),
                          'head_pass': sum(r['head'] == 'pass' for r in xs), 'REVERT': sum(r['REVERT'] for r in xs), 'PROVEN': sum(r['PROVEN'] for r in xs)}
syn = [r for r in rows if r['kind'] == 'synthetic']
out['synthetic_graded'] = {str(rd): {'graded': sum(r['round'] == rd for r in syn), 'reward0': sum(r['round'] == rd and r.get('reward') == 0.0 for r in syn),
                                     'reward1': sum(r['round'] == rd and r.get('reward') == 1.0 for r in syn),
                                     'none': sum(r['round'] == rd and r.get('reward') is None for r in syn)} for rd in (1, 2, 3)}
for rule in ('REVERT', 'PROVEN'): out['rules'][rule] = round(D(U, rule), 3)
out['delta'] = round(out['rules']['PROVEN'] - out['rules']['REVERT'], 3)
out['ci_cluster_task'] = boot(U, lambda r: r['task'])
out['ci_stratified'] = strat(U)
hp = [r for r in U if r['head'] == 'pass']
out['head_pass_only'] = {lab: {'n': sum(r['label'] == lab for r in hp), 'REVERT': sum(r['REVERT'] for r in hp if r['label'] == lab),
                               'PROVEN': sum(r['PROVEN'] for r in hp if r['label'] == lab)} for lab in ('right', 'wrong')}
out['bar_met'] = out['delta'] >= 0.15 and out['ci_cluster_task'][0] > 0
print(json.dumps(out, indent=1))
with open(SC.parent / 'table.tsv', 'w') as fh:
    fh.write('id\tkind\tround\tlabel\treward\thead\tfair\tseen\ttried\tvalid\tREVERT\tPROVEN\tused\n')
    for r in rows:
        fh.write('\t'.join(str(r.get(k, '')) for k in ('id', 'kind', 'round', 'label', 'reward', 'head', 'fair', 'seen', 'tried', 'valid', 'REVERT', 'PROVEN', 'used')) + '\n')
