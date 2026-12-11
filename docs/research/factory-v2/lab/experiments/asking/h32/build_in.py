import json, sys, tomllib
from pathlib import Path
repo, h31, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
runs = set(sys.argv[4].split(','))
RUN = {'20261211T120040Z': 'h28', '20261211T140407Z': 'h29', '20261211T140412Z': 'h29', '20261211T140417Z': 'h29', '20261211T141848Z': 'h30'}
keys = {json.loads(l)['id']: json.loads(l) for l in open(h31 / 'mkey.jsonl')}
with open(out, 'w') as f:
    for l in open(h31 / 'messages.jsonl'):
        m = json.loads(l)
        if RUN[keys[m['id']]['stamp']] not in runs: continue
        [td] = [p for p in repo.glob(f"bench/mini/*/tasks/{m['task']}") if (p / 'record.toml').exists()]
        reqs = tomllib.loads((td / 'record.toml').read_text()).get('requirement') or []
        f.write(json.dumps({'id': m['id'], 'msg': m['text'], 'reqs': [{'id': r['id'], 'text': r['text']} for r in reqs]}) + '\n')
