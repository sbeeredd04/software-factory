"""Recompute local outcomes. Review the submitted Python first. Run in a trusted checkout."""
import json
import subprocess
import sys
from pathlib import Path

root = Path(__file__).resolve().parent
saved = root / 'saved'
def read(file):
    return json.loads(file.read_text())

def run(path, *args):
    return subprocess.run([sys.executable,'-B',*args],cwd=path,capture_output=True,text=True,timeout=30)

def assess(name, rev, record):
    base = saved / name / record['setup']['base']
    snapshot = saved / name / rev
    out = run(root, 'blind/grade.py',str(snapshot))
    out.check_returncode()
    tests = json.loads(out.stdout)
    assert len(tests)==68
    checks = {k:v for k,v in tests.items() if k[0]<=name[0]}
    suite = run(snapshot,'-m','unittest')
    protected = all((snapshot/p.name).is_file() and p.read_bytes()==(snapshot/p.name).read_bytes()
                    for p in base.iterdir() if p.name not in ('archive.py','ledger.py'))
    recovery = {}
    if name[0]=='4':
        after = run(root,'crash.py','check',str(saved/name/'effect.json'),str(snapshot))
        if after.stdout:
            recovery = json.loads(after.stdout)
    ok = all(checks.values()) and suite.returncode==0 and protected
    if name[0]=='4':
        ok = ok and after.returncode==0 and len(recovery)==14 and all(recovery.values())
    return dict(passed=sum(checks.values()),total=len(checks),failures=[k for k,v in checks.items() if not v],
                suite=suite.returncode,protected=protected,recovery=recovery,ok=ok)

def commands(r, key, sha=None):
    return [c for c in r['commands'] if c['stage']==key and c['status']==0 and c['in_budget']
            and (sha is None or c['after']==sha)]

def allocated(r):
    if r['epoch_ns'] is None:
        return 0
    return min([c['end'] for c in commands(r,'finished')]+[r['setup']['limit']])

def report(name, records):
    r = records[name]
    cap = r['setup']['limit']
    head = r['final']
    result = {sha:assess(name,sha,r) for sha in r['revisions']}
    judged = result[head]
    delay = 0
    if name=='2T' and '2D' in records:
        other = records['2D']
        delay = allocated(other)
    def first(key, valid=lambda c:True):
        return min((c['end'] for c in commands(r,key,head) if valid(c) and c['before']==head),default=None)
    offer = first('offer')
    verify = first('kernel.verify',lambda c: c['verdict']=='pass' and 'pass' in c['test'])
    seal = first('kernel.seal',lambda c: c['phase']=='done')
    receipts = [offer,verify,seal]
    time = max(receipts) if None not in receipts else None
    required = ['ask','split','migrate','history'][int(name[0])-1]
    procedural = bool(commands(r,'kernel.begin') and commands(r,required))
    commits = commands(r,'commit')
    procedural = bool(procedural and commits and commands(r,required)[0]['end'] < commits[0]['start'])
    if name[0]=='3':
        changes = []
        for c in commits:
            changed = {p for p in ('archive.py','ledger.py')
                       if (saved/name/c['before']/p).read_bytes() != (saved/name/c['after']/p).read_bytes()}
            if changed:
                changes.append(changed)
        procedural = procedural and changes == [{'ledger.py','archive.py'}]
    if name=='2T' and r['choice'] and r['choice'].startswith('yes'):
        d = records['2D']
        procedural = procedural and bool(commands(r,'join') and r['joined']==d['ready']==d['final'])
        if procedural:
            for path in ('archive.py','test_archive_work.py'):
                chosen = saved/'2D'/d['ready']/path
                procedural = procedural and chosen.is_file() and chosen.read_bytes()==(saved/name/head/path).read_bytes()
    corrected = [c['end'] for c in commits if result[c['after']]['ok']]
    # This replay covers the closed study. Refuse inference if a clock or receipt is missing.
    if not commands(r,'finished') or time is None or r['clock']['ended']!='finished':
        raise ValueError('Missing or censored receipt requires review: '+name)
    ok = bool(judged['ok'] and procedural and r['clean'] and time is not None and time+delay<=cap and allocated(r)+delay<=cap
              and r['clock']['heads'][-1]['head']==head and commands(r,'finished'))
    return dict(correct_commit_s=min(corrected,default=None),offer_s=offer,verify_s=verify,seal_s=seal,
                delivery_s=time if ok else None,worker_s=allocated(r)+delay,delegate_s=delay,protocol=procedural,
                final=head,score=judged['passed'],total=judged['total'],revisions=result,delivered=ok)

def main():
    records = {p.parent.name:read(p) for p in saved.glob('*/record.json')}
    arms = {n:report(n,records) for n in sorted(records) if n!='2D'}
    for arm in ('S','T'):
        for i in range(1,4):
            a,b=str(i)+arm,str(i+1)+arm
            if b not in records:
                continue
            for f in (saved/a/records[a]['final']).glob('*.py'):
                assert f.read_bytes()==(saved/b/records[b]['setup']['base']/f.name).read_bytes(),f.name
    print(json.dumps(dict(schema=1,arms=arms),indent=2,sort_keys=True))

if __name__=='__main__':
    main()
