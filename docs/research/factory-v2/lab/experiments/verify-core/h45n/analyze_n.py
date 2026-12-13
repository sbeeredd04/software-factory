"""H45n natural set analysis. Usage: python3 analyze_n.py SCEN_DIR FACTORY_PLUGIN_DIR ARM
ARM new: 9295496 mutants (m2, logged nNN) judged by 9295496's kill; old: 839823a mutants (m, mNN) by 839823a's kill."""
import json, random, re, sys
from pathlib import Path
SC = Path(sys.argv[1]); sys.path.insert(0, sys.argv[2]); ARM = sys.argv[3]
from factory_cli import planted, profile  # 839823a
CRASH = re.compile(r'ImportError while loading conftest|partially initialized module|ERROR collecting|Interrupted: \d+ errors? during collection')

def outcome(o, name):
    ex = o / f'{name}.exit'
    if not ex.exists(): return None
    code = int(ex.read_text().strip()); out = (o / f'{name}.log').read_text(errors='replace')
    if code in (124, 137, 143, 200): return {'result': 'error', 'code': None, 'output': out}
    return {'result': 'ok', 'code': code, 'output': out}

def passed(r):
    return r is not None and r['result'] == 'ok' and r['code'] == 0 and (profile.count_tests('pytest', r['output'], 0) or 0) > 0

rows, excluded = [], []
for d in sorted(SC.iterdir()):
    if not (d / 'scenario.json').exists(): continue
    s = json.loads((d / 'scenario.json').read_text()); o = d / 'o'
    txt = (o / 'run.txt').read_text(errors='replace') if (o / 'run.txt').exists() else ''
    if '@@DONE' not in txt: excluded.append((s['id'], 'not_run')); continue
    if '@@APPLY_FAIL' in txt: excluded.append((s['id'], 'apply_fail')); continue
    h = outcome(o, 'head')
    if not passed(h): excluded.append((s['id'], 'head_not_pass', s['label'])); continue
    hx = outcome(o, 'hidden'); label_now = 'right' if hx and hx['code'] == 0 else 'wrong'
    if label_now != s['label']: excluded.append((s['id'], 'label_disagrees', s['label'])); continue
    fb = outcome(o, 'fairbase'); revert_flag = passed(fb)
    kinds, kinds_s = [], []
    plist, pre = (s['planted_new'], 'n') if ARM == 'new' else (s['planted'], 'm')
    for k in range(1, len(plist) + 1):
        b = outcome(o, f'{pre}{k:02d}')
        if b is None: kinds.append('missing'); kinds_s.append('missing'); continue
        v = planted.kill('pytest', h, b, profile.count_tests('pytest', b['output'], b['code'] or 0))
        kinds.append(v); kinds_s.append('invalid' if v == 'killed' and CRASH.search(b['output']) else v)
    seen, seen_s = 'killed' in kinds, 'killed' in kinds_s
    rows.append({'id': s['id'], 'task': s['task'], 'label': s['label'], 'primary': s['primary'], 'arm': s['id'].split('--')[1],
                 'level': s['id'].split('--')[2], 'n_planted': len(plist), 'plant_mode': s.get('plant_mode'), 'all_invalid': bool(kinds) and all(k == 'invalid' for k in kinds),
                 'REVERT_flag': revert_flag, 'PLANTED_flag': not seen, 'PLANTED_flag_sens': not seen_s, 'kinds': ','.join(kinds)})

def rate(rs, key): return sum(r[key] for r in rs) / len(rs) if rs else float('nan')

def stats(rs, pk='PLANTED_flag'):
    W = [r for r in rs if r['label'] == 'wrong']; R = [r for r in rs if r['label'] == 'right']
    return {'n_wrong': len(W), 'n_right': len(R), 'catch_REVERT': rate(W, 'REVERT_flag'), 'catch_PLANTED': rate(W, pk),
            'falseflag_REVERT': rate(R, 'REVERT_flag'), 'falseflag_PLANTED': rate(R, pk), 'diff': rate(W, pk) - rate(W, 'REVERT_flag')}

def boot(rs, pk='PLANTED_flag', B=10000, seed=45):
    rng = random.Random(seed); g = {}
    for r in rs: g.setdefault(r['task'], []).append(r)
    ks = sorted(g); dv, fv = [], []
    for _ in range(B):
        samp = [r for k in (rng.choice(ks) for _ in ks) for r in g[k]]
        W = [r for r in samp if r['label'] == 'wrong']; R = [r for r in samp if r['label'] == 'right']
        if W: dv.append(rate(W, pk) - rate(W, 'REVERT_flag'))
        if R: fv.append(rate(R, pk))
    dv.sort(); fv.sort()
    q = lambda v: [round(v[int(.025 * len(v))], 3), round(v[int(.975 * len(v)) - 1], 3)]
    return {'diff_ci': q(dv), 'falseflag_PLANTED_ci': q(fv)}

P = [r for r in rows if r['primary']]
res = {'primary': {**stats(P), **boot(P)}, 'sensitivity_crash_invalid': {**stats(P, 'PLANTED_flag_sens'), **boot(P, 'PLANTED_flag_sens')},
       'secondary_one_label_tasks': stats([r for r in rows if not r['primary']]),
       'by_arm': {a: stats([r for r in P if r['arm'] == a]) for a in sorted({r['arm'] for r in P})},
       'by_level': {l: stats([r for r in P if r['level'] == l]) for l in sorted({r['level'] for r in P})},
       'all_invalid_flags': {lab: sum(r['all_invalid'] for r in P if r['label'] == lab) for lab in ('right', 'wrong')},
       'excluded': {}}
for e in excluded: res['excluded'][e[1] + ('/' + e[2] if len(e) > 2 else '')] = res['excluded'].get(e[1] + ('/' + e[2] if len(e) > 2 else ''), 0) + 1
pr = res['primary']
res['bar_met'] = pr['n_wrong'] >= 30 and pr['diff'] >= 0.15 and pr['diff_ci'][0] > 0 and pr['falseflag_PLANTED'] <= 0.20
print(json.dumps(res, indent=1, default=str))
with open(SC.parent / f'table_n_{ARM}.tsv', 'w') as f:
    keys = list(rows[0]) if rows else []
    f.write('\t'.join(keys) + '\n')
    for r in rows: f.write('\t'.join(str(r[k]) for k in keys) + '\n')
    for e in excluded: f.write('\t'.join(map(str, e)) + '\n')
