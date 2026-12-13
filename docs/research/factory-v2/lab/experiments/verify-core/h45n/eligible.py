
"""H45n corpus: eligible natural trials from bench/results (mini vague, vague2, vague3)."""
import hashlib, json, re, subprocess, sys, tempfile, shutil, collections
from pathlib import Path
results, mini, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
SUITES = ['vague', 'vague2', 'vague3']
task_repo = {}
for s in SUITES:
    for t in (mini / s / 'tasks').iterdir():
        m = re.search(r'^repo\s*=\s*"([^"]+)"', (t / 'record.toml').read_text(), re.M)
        task_repo[t.name] = (s, m.group(1))
TEST = re.compile(r'(^|/)tests?/|(^|/)test_[^/]*\.py$|_test\.py$')
rows, seen = [], set()
stats = collections.Counter()
for jl in sorted(results.glob('*.jsonl')):
    if 'dryrun' in jl.name: continue
    stamp = jl.stem
    for l in jl.read_text().splitlines():
        try: r = json.loads(l)
        except ValueError: continue
        if 'hidden_pass' not in r or r.get('task') not in task_repo: continue
        stats['rows'] += 1
        if r.get('valid') is False: stats['invalid'] += 1; continue
        if r.get('hidden_pass') is None: stats['no_hidden'] += 1; continue
        if not r.get('visible_pass'): stats['visible_fail'] += 1; continue
        lv = r.get('level')
        name = f"{r['arm']}-{r['task']}-" + (f"{lv}-" if lv else '') + f"{r['trial']}-{stamp}.diff"
        df = results / stamp / name
        if not df.exists(): stats['no_diff'] += 1; continue
        diff = df.read_text(errors='replace')
        files = re.findall(r'^diff --git a/(\S+) b/', diff, re.M)
        tests = [f for f in files if TEST.search(f) and f.endswith('.py')]
        src = [f for f in files if f.endswith('.py') and not TEST.search(f)]
        if not tests or not src: stats['no_tests_or_src'] += 1; continue
        h = hashlib.sha256(diff.encode()).hexdigest()
        if h in seen: stats['duplicate'] += 1; continue
        seen.add(h)
        rows.append(dict(id=f"{r['task']}--{r['arm']}--{lv}--{r['trial']}--{stamp}", task=r['task'], suite=task_repo[r['task']][0], repo=task_repo[r['task']][1],
                         label='right' if r['hidden_pass'] else 'wrong', diff=str(df.relative_to(results)), sha=h, tests=tests, src=src))
# apply check against the current base repo
ok = []
for x in rows:
    base = mini / x['suite'] / 'repos' / x['repo']
    w = Path(tempfile.mkdtemp()); shutil.copytree(base, w / 'r')
    p = subprocess.run(['git', 'apply', '--check', str(results / x['diff'])], cwd=w / 'r', capture_output=True)
    if p.returncode != 0:
        subprocess.run(['git', 'init', '-q'], cwd=w / 'r')
        p = subprocess.run(['git', 'apply', '--check', str(results / x['diff'])], cwd=w / 'r', capture_output=True)
    shutil.rmtree(w)
    if p.returncode == 0: ok.append(x)
    else: stats['apply_fail'] += 1
json.dump(ok, open(out, 'w'), indent=0)
print(dict(stats)); print('eligible', len(ok))
c = collections.Counter((x['task'], x['label']) for x in ok)
for t in sorted({x['task'] for x in ok}): print(t, c[(t, 'right')], c[(t, 'wrong')])
