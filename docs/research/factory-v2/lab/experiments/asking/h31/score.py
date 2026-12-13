"""Score simuser matcher variants against blind labels. Usage: score.py <repo> <h31dir> <runs...>"""
import json, re, sys
from pathlib import Path
repo, d = Path(sys.argv[1]), Path(sys.argv[2]); runs = set(sys.argv[3:])
sys.path.insert(0, str(repo / 'bench/mini/runner'))
import simuser as su
RUN = {'20261211T120040Z': 'h28', '20261211T140407Z': 'h29', '20261211T140412Z': 'h29', '20261211T140417Z': 'h29', '20261211T141848Z': 'h30'}
texts = {json.loads(l)['id']: json.loads(l)['text'] for l in open(d / 'messages.jsonl')}
keys = {json.loads(l)['id']: json.loads(l) for l in open(d / 'mkey.jsonl')}
gold = {json.loads(l)['id']: set(json.loads(l)['asked']) for l in open(d / (__import__('os').environ.get('LABELS','labels') + '.jsonl'))}
def task_dir(t):
    m = [p for p in repo.glob(f'bench/mini/*/tasks/{t}') if (p / 'record.toml').exists()]
    assert len(m) == 1, (t, m); return m[0]
def stem_pattern(k):
    words = r'\s+'.join(re.escape(p) for p in k.split())
    pre = r'(?<!\w)' if re.match(r'\w', k) else ''
    return re.compile(pre + words, re.IGNORECASE)  # suffixes allowed: refund -> refunded
def q_lines(text):
    return su.message_questions(text)
def q_region(text):
    """'?' lines plus list/option lines that follow a '?' line, across blank lines, until prose."""
    out, on, fenced = [], False, False
    for line in (text or '').splitlines():
        if su.FENCE.match(line): fenced = not fenced; continue
        if fenced: continue
        s = su.INLINE_CODE.sub('', line).strip()
        if '?' in s: out.append(s); on = True; continue
        if not s: continue
        if on and re.match(r'([-*+]|\d+[.)]|[a-z][.)])\s', s): out.append(s); continue
        on = False
    return out
def v_current(text, reqs): return {r['id'] for q in q_lines(text) for r in reqs if su.matches(q, r.get('keywords') or [])}
def v_stem(text, reqs): return {r['id'] for q in q_lines(text) for r in reqs if any(stem_pattern(k).search(q) for k in r.get('keywords') or [])}
def v_stem_opts(text, reqs): return {r['id'] for q in q_region(text) for r in reqs if any(stem_pattern(k).search(q) for k in r.get('keywords') or [])}
V = {'current': v_current, 'stem': v_stem, 'stem+options': v_stem_opts}
res = {}
for name, fn in V.items():
    for arm in ['all'] + sorted({k['arm'] for k in keys.values()}):
        tp = fn_n = fp = 0
        for mid, k in keys.items():
            if RUN[k['stamp']] not in runs or (arm != 'all' and k['arm'] != arm): continue
            reqs = su.requirements(task_dir(k['task']))
            got, g = fn(texts[mid], reqs), gold[mid]
            tp += len(got & g); fn_n += len(g - got); fp += len(got - g)
        rec = tp / (tp + fn_n) if tp + fn_n else None; pre = tp / (tp + fp) if tp + fp else None
        print(f'{name:14} {arm:12} tp={tp:3} fn={fn_n:3} fp={fp:3} recall={rec and round(rec,3)} precision={pre and round(pre,3)}')
# sanity: v_current equals logged matched
bad = [m for m, k in keys.items() if v_current(texts[m], su.requirements(task_dir(k['task']))) != set(k['matched'])]
print('current-vs-logged mismatches', len(bad))
