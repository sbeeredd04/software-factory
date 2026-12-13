"""H45 natural set orchestrator. Usage: python3 orch_n.py SCEN_DIR INNER_SH MINI_DIR IMAGE"""
import json, re, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
SC, INNER, MINI, IMG = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]), sys.argv[4]

def say(*a): print(time.strftime('%H:%M:%S'), *a, flush=True)

def one(d):
    s = json.loads((d / 'scenario.json').read_text()); o = d / 'o'
    if (o / 'run.txt').exists() and '@@DONE' in (o / 'run.txt').read_text(): return
    o.mkdir(exist_ok=True); o.chmod(0o777)
    task = MINI / s['suite'] / 'tasks' / s['task']
    lvl = s['id'].split('--')[2]
    tgt = '/grader/' + lvl if (task / 'hidden' / lvl).is_dir() else '/grader'
    (d / 'hidden_targets').write_text(tgt)
    name = 'h45-n-' + re.sub(r'[^a-z0-9-]', '-', s['sha'][:16])
    cmd = ['docker', 'run', '--rm', '--name', name, '--network', 'none', '--cpus', '1', '--memory', '2g',
           '-v', f"{MINI / s['suite'] / 'repos' / s['repo']}:/base:ro", '-v', f'{d}:/r:ro', '-v', f"{d / 'm'}:/m:ro", '-v', f"{d / 'm2'}:/m2:ro",
           '-v', f"{task / 'hidden'}:/hidden:ro", '-v', f'{o}:/o', '-v', f'{INNER}:/s/inner.sh:ro',
           '--entrypoint', 'bash', IMG, '/s/inner.sh']
    t = time.time()
    try: p = subprocess.run(cmd, capture_output=True, text=True, timeout=3600)
    except subprocess.TimeoutExpired:
        subprocess.run(['docker', 'rm', '-f', name], capture_output=True); say('TIMEOUT', d.name); return
    (o / 'run.txt').write_text(p.stdout + p.stderr)
    say('rules', d.name, 'secs', round(time.time() - t))

dirs = sorted(x for x in SC.iterdir() if (x / 'scenario.json').exists())
with ThreadPoolExecutor(3) as pool: list(pool.map(one, dirs))
say('ALL_DONE')
