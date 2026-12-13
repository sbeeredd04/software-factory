"""Planted-mutant planner shared by H45b and the natural set (copied from h45/b gen.py)."""
import re, sys, os
sys.path.insert(0, os.environ['FACTORY_PLUGIN_DIR'])
from factory_cli import planted  # 839823a snapshot

TEST = re.compile(r'(^|/)(test_[^/]*\.py|[^/]*_test\.(py|go))$|(^|/)tests?/.*\.py$')
SKIPDIR = re.compile(r'(^|/)(testdata|fixtures)/')
K = 6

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

