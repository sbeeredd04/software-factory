import json, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
inp, prompt_path, out = sys.argv[1], sys.argv[2], sys.argv[3]
tpl = open(prompt_path).read()
rows = [json.loads(l) for l in open(inp)]
def one(r):
    reqs = '\n'.join(f"{q['id']}: {q['text']}" for q in r['reqs'])
    p = tpl.replace('{REQS}', reqs).replace('{MSG}', r['msg'])
    for attempt in range(3):
        pr = subprocess.run(['claude', '-p', '--output-format', 'json', '--max-turns', '1', '--permission-mode', 'dontAsk',
                             '--model', __import__('os').environ.get('JUDGE_MODEL', 'claude-haiku-5-5')], input=p, capture_output=True, text=True, timeout=180)
        try:
            d = json.loads(pr.stdout)
            m = re.search(r'\{.*\}', d.get('result') or '', re.S)
            asked = json.loads(m.group(0))['asked']
            valid = {q['id'] for q in r['reqs']}
            return {'id': r['id'], 'asked': sorted(set(asked) & valid), 'cost': d.get('total_cost_usd'), 'ok': True}
        except Exception as e:
            err = f'{type(e).__name__}: {(pr.stdout or pr.stderr)[-300:]}'
    return {'id': r['id'], 'asked': [], 'cost': None, 'ok': False, 'err': err}
with ThreadPoolExecutor(6) as ex, open(out, 'w') as f:
    for res in ex.map(one, rows):
        f.write(json.dumps(res) + '\n'); f.flush()
print('done', len(rows))
