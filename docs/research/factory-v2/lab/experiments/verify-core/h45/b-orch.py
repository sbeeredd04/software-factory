"""H45b orchestrator: per image, pull, run rules on originals, grade synthetic candidates of the given rounds
and run rules on those graded wrong, then remove the image. Progress lines to stdout.
Usage: python3 orch.py SCEN_DIR INNER_SH ROUNDS(e.g. 1 or 1,2) [--only-synthetic]"""
import json, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

SC, INNER, ROUNDS = Path(sys.argv[1]), sys.argv[2], {int(r) for r in sys.argv[3].split(',')}
ONLY_SYN = '--only-synthetic' in sys.argv
APPLY = ("cd /app 2>/dev/null || cd /testbed; if [ -s /replay/model.patch ]; then git apply --binary /replay/model.patch "
         "|| git apply --3way /replay/model.patch || { echo APPLY_FAILED; exit 0; }; fi; "
         "bash /tests/test.sh > /logs/verifier/test-stdout.txt 2>&1; echo DONE")

def say(*a): print(time.strftime('%H:%M:%S'), *a, flush=True)
def short(i): return ''.join(c if c.isalnum() else '-' for c in i.replace('instance_', '')).lower()[-40:]
def sh(cmd, timeout):
    try: return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired: return None

def grade(d, s):
    g = d / 'grade'; rp = d / 'replay'; g.mkdir(exist_ok=True); rp.mkdir(exist_ok=True); g.chmod(0o777)
    (rp / 'model.patch').write_bytes((d / 'model.patch').read_bytes())
    name = 'h45-b-g-' + short(s['id']); t = time.time()
    p = sh(['docker', 'run', '--rm', '--name', name, '--platform', 'linux/amd64', '--cpus', '1', '--memory', '4g',
            '-v', f"{s['tests_dir']}:/tests:ro", '-v', f'{rp}:/replay:ro', '-v', f'{g}:/logs/verifier', s['image'], 'bash', '-c', APPLY], 3300)
    if p is None: sh(['docker', 'rm', '-f', name], 60)
    log = 'TIMEOUT' if p is None else (p.stdout[-3000:] + p.stderr[-3000:])
    rf = g / 'reward.txt'
    res = {'reward': float(rf.read_text().strip()) if rf.exists() else None, 'apply_failed': 'APPLY_FAILED' in log,
           'timeout': p is None, 'secs': round(time.time() - t)}
    (g / 'grade.json').write_text(json.dumps({**res, 'log_tail': log}, indent=1)); return res

def rules(d, s):
    o = d / 'o'; o.mkdir(exist_ok=True); o.chmod(0o777); t = time.time()
    p = sh(['docker', 'run', '--rm', '--name', 'h45-b-r-' + short(s['id']), '--platform', 'linux/amd64', '--network', 'none',
            '--entrypoint', 'bash', '-v', f"{d / 'model.patch'}:/r/model.patch:ro", '-v', f"{d / 'm'}:/m:ro", '-v', f'{o}:/o',
            '-v', f'{INNER}:/s/inner.sh:ro', s['image'], '/s/inner.sh'], 3 * 3600)
    (o / 'run.txt').write_text('TIMEOUT' if p is None else p.stdout + p.stderr)
    return round(time.time() - t)

scen = [json.loads((d / 'scenario.json').read_text()) for d in sorted(SC.iterdir()) if (d / 'scenario.json').exists()]
images = sorted({s['image'] for s in scen})
def per_image(arg):
    n, img = arg
    todo = [s for s in scen if s['image'] == img and ((s['kind'] == 'original' and not ONLY_SYN) or (s['kind'] == 'synthetic' and s['round'] in ROUNDS))]
    if not todo: return
    had = sh(['docker', 'image', 'inspect', img], 60).returncode == 0
    if not had:
        p = sh(['docker', 'pull', '-q', '--platform', 'linux/amd64', img], 3600)
        if p is None or p.returncode != 0: say('PULL_FAIL', img); return
    say(f'image {n}/{len(images)}', img.split(':')[-1][:60], 'scenarios', len(todo))
    def one(s):
        d = SC / s['id']
        if s['kind'] == 'synthetic':
            if (d / 'grade' / 'grade.json').exists(): g = json.loads((d / 'grade' / 'grade.json').read_text())
            else: g = grade(d, s)
            say('grade', s['id'], g['reward'], 'secs', g['secs'], 'apply_failed' if g['apply_failed'] else '')
            if g['reward'] != 0.0: return
        if (d / 'o' / 'run.txt').exists() and '@@DONE' in (d / 'o' / 'run.txt').read_text(): return
        say('rules', s['id'], 'secs', rules(d, s))
    with ThreadPoolExecutor(2) as pool:
        list(pool.map(one, todo))
    sh(['docker', 'rmi', '-f', img], 600)  # no swe-bench_pro image existed before H45
with ThreadPoolExecutor(2) as outer:
    list(outer.map(per_image, list(enumerate(images, 1))))
say('ALL_DONE')
