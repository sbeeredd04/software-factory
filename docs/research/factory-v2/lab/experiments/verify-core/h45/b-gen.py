"""H45b scenario builder: corpus, synthetic wrong candidates (rounds), planted mutants per scenario.
Usage: python3 gen.py CORPUS_TSV EXTRA_TXT FACTORY_PLUGIN_DIR OUTDIR"""
import json, re, sys
from pathlib import Path
sys.path.insert(0, sys.argv[3])
from factory_cli import planted  # 839823a snapshot

TEST = re.compile(r'(^|/)(test_[^/]*\.py|[^/]*_test\.(py|go))$|(^|/)tests?/.*\.py$')
SKIPDIR = re.compile(r'(^|/)(testdata|fixtures)/')
K = 6

def trials():
    out = []
    for line in Path(sys.argv[1]).read_text().splitlines():
        arm, task, t = line.split('\t'); out.append(Path(t.replace('~', str(Path.home()), 1)))
    out += [Path(p) for p in Path(sys.argv[2]).read_text().split()]
    return out

def parse(patch):
    """[(file, idx_in_patch_lines)] of + lines, and the lines list."""
    lines = patch.split('\n'); cur = None; adds = []
    for i, ln in enumerate(lines):
        if ln.startswith('+++ '):
            cur = ln[6:] if ln.startswith('+++ b/') else None; continue
        if ln.startswith('--- ') or ln.startswith('diff ') or ln.startswith('@@'):
            continue
        if cur and ln.startswith('+'):
            adds.append((cur, i))
    return lines, adds

def lang_of(patch):
    files = re.findall(r'^\+\+\+ b/(.+)$', patch, re.M)
    tests = [f for f in files if TEST.search(f)]
    if any(f.endswith('.go') for f in tests): return 'go', '.go'
    return 'py', '.py'

def candidates(patch, exclude=None):
    lines, adds = parse(patch); lang, ext = lang_of(patch); out = []
    for f, i in adds:
        if not f.endswith(ext) or TEST.search(f) or SKIPDIR.search(f) or i == exclude:
            continue
        for m in planted.mutants_of(lines[i][1:], ext == '.py'):
            out.append({'file': f, 'pline': i, 'operator': m['operator'], 'before': m['before'], 'after': m['after']})
    return out

def mutate(patch, c):
    lines = patch.split('\n'); assert lines[c['pline']][1:] == c['before']
    lines[c['pline']] = '+' + c['after']; return '\n'.join(lines)

def plan(cands):
    """planted.plan's order: one per file in turn, files in patch order, at most K."""
    queues = {}
    for c in cands: queues.setdefault(c['file'], []).append(c)
    qs = list(queues.values()); picked = []
    while qs and len(picked) < K:
        for q in list(qs):
            if len(picked) == K: break
            picked.append(q.pop(0))
            if not q: qs.remove(q)
    return picked

def pick(n, used, f):
    i = round((n - 1) * f)
    while i in used and i < n - 1: i += 1
    while i in used and i > 0: i -= 1
    return None if i in used else i

out = Path(sys.argv[4]); scen = []
for t in trials():
    cfg = json.loads((t / 'config.json').read_text()); task = Path(cfg['task']['path'])
    img = next(l.split('=', 1)[1].strip().strip('"') for l in (task / 'task.toml').read_text().splitlines() if l.startswith('docker_image'))
    reward = float((t / 'regrade' / 'reward.txt').read_text().strip())
    patch = (t / 'agent' / 'model.patch').read_text()
    lang, _ = lang_of(patch)
    base = {'trial': t.name, 'task': task.name, 'image': img, 'lang': lang, 'tests_dir': str(task / 'tests')}
    scen.append({**base, 'id': t.name, 'kind': 'original', 'label': 'right' if reward == 1 else 'wrong', 'patch': patch, 'exclude': None, 'round': 0})
    if reward != 1: continue
    cands = candidates(patch); used = set()
    for r, f in ((1, .5), (2, .25), (3, .75)):
        if not cands: break
        i = pick(len(cands), used, f)
        if i is None: break
        used.add(i); c = cands[i]
        scen.append({**base, 'id': f'{t.name}-w{r}', 'kind': 'synthetic', 'label': None, 'round': r,
                     'patch': mutate(patch, c), 'exclude': c['pline'], 'wrong_mutation': c, 'parent': t.name, 'ncands': len(cands)})
for s in scen:
    d = out / s['id']; (d / 'm').mkdir(parents=True, exist_ok=True)
    (d / 'model.patch').write_text(s['patch'])
    ms = plan(candidates(s['patch'], s['exclude']))
    for k, c in enumerate(ms, 1):
        (d / 'm' / f'm{k:02d}.patch').write_text(mutate(s['patch'], c))
    s['planted'] = ms
    (d / 'scenario.json').write_text(json.dumps({k: v for k, v in s.items() if k != 'patch'}, indent=1))
print(json.dumps({'scenarios': len(scen), 'right': sum(s['label'] == 'right' for s in scen),
                  'wrong': sum(s['label'] == 'wrong' for s in scen),
                  'synthetic_by_round': {r: sum(s['round'] == r for s in scen) for r in (1, 2, 3)},
                  'no_cands': [s['id'] for s in scen if s['kind'] == 'original' and s['label'] == 'right' and not any(x.get('parent') == s['id'] for x in scen)],
                  'images': len({s['image'] for s in scen}),
                  'planted_zero': [s['id'] for s in scen if not s['planted']]}, indent=1))
