"""H45n primary arm (9295496): mutants from whole-file text at head, filtered to the lines the diff adds,
ordered as 9295496's planted.plan (files a test is named after first, one per file in turn, K=6).
Usage: FACTORY_PLUGIN_DIR=<9295496 plugin dir> python3 gen2_n.py SCEN_DIR MINI_DIR"""
import difflib, json, os, re, shutil, subprocess, sys, tempfile
from pathlib import Path
sys.path.insert(0, os.environ['FACTORY_PLUGIN_DIR'])
from factory_cli import fair_base, planted  # 9295496

def added_lines(patch):
    """{path: set of new-side line numbers of + lines}."""
    out, cur, n = {}, None, 0
    for ln in patch.split('\n'):
        if ln.startswith('+++ '):
            cur = ln[6:] if ln.startswith('+++ b/') else None; continue
        if ln.startswith('diff ') or ln.startswith('--- '): continue
        m = re.match(r'@@ -\d+(?:,\d+)? \+(\d+)(?:,\d+)? @@', ln)
        if m: n = int(m.group(1)); continue
        if cur is None: continue
        if ln.startswith('+'): out.setdefault(cur, set()).add(n); n += 1
        elif ln.startswith('-'): pass
        else: n += 1
    return out

SC, MINI = Path(sys.argv[1]), Path(sys.argv[2]); summary = {'scenarios': 0, 'zero': 0, 'total': 0}
for d in sorted(x for x in SC.iterdir() if (x / 'scenario.json').exists()):
    s = json.loads((d / 'scenario.json').read_text()); patch = (d / 'model.patch').read_text()
    tmp = Path(tempfile.mkdtemp()); tree = tmp / 'w'
    shutil.copytree(MINI / s['suite'] / 'repos' / s['repo'], tree)
    subprocess.run(['git', 'apply', str(d / 'model.patch')], cwd=tree, check=True, capture_output=True)
    adds = added_lines(patch); files = sorted(adds)
    named = {planted._stem(p) for p in files if fair_base.testish(p)} - {''}
    sources = sorted((p for p in files if planted._source(p, ('.py',))), key=lambda p: (Path(p).stem not in named, p))
    queues = []
    for p in sources:
        text = (tree / p).read_text(encoding='utf-8')
        found = [m for m in planted.mutants_of(text, True) if m['line'] in adds[p]]
        if found: queues.append([{**m, 'file': p, 'text': text} for m in found])
    picked = []
    while queues and len(picked) < planted.K:
        for q in list(queues):
            if len(picked) == planted.K: break
            picked.append(q.pop(0))
            if not q: queues.remove(q)
    md = d / 'm2'; shutil.rmtree(md, ignore_errors=True); md.mkdir()
    for k, m in enumerate(picked, 1):
        lines = m['text'].split('\n'); lines[m['line'] - 1] = m['after']
        diff = difflib.unified_diff(m['text'].splitlines(True), '\n'.join(lines).splitlines(True), f"a/{m['file']}", f"b/{m['file']}")
        (md / f'm{k:02d}.patch').write_text(''.join(diff))
    s['planted_new'] = [{k: v for k, v in m.items() if k != 'text'} for m in picked]
    s['plant_mode'] = 'checkout'  # mutated in place in the container's clean checkout, restored by git between runs
    (d / 'scenario.json').write_text(json.dumps(s, indent=1))
    shutil.rmtree(tmp)
    summary['scenarios'] += 1; summary['zero'] += not picked; summary['total'] += len(picked)
print(summary)
