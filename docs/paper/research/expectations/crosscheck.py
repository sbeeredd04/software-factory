"""Exploratory independent finite policy checks. Never used to select workers or amend the gate."""
from itertools import product
import json
import subprocess
import sys
from pathlib import Path
from prepare import ROOT, SLOTS

DOMAINS = {
    'loom': ('quiet study archive','adult scholar junior','weekend weekday','morning evening'),
    'dock': ('metro island inland','drum crate','clean cracked soiled','overdue prompt')
}


def expected(app, case, amended):
    a,b,c,d = case.split('_')
    if app == 'loom':
        advance = 3 if b == 'junior' else 7
        if b == 'scholar' and a != 'archive':
            advance = 21 if amended and c == 'weekday' else 14
        pages = dict(adult=10, junior=5, scholar=20)[b]
        slot = 45 if a == 'archive' else 90
        if a == 'quiet' and (not amended or c=='weekday'):
            slot = 60
        return dict(slot_minutes=slot, advance_days=advance,
                    check_in='kiosk' if a!='archive' and b!='junior' else 'desk',
                    print_pages=0 if a=='archive' else min(pages,10 if d=='evening' else 20))
    rebate = 0 if c=='cracked' else 1500 if b=='crate' else 3000
    wash = 0 if c!='soiled' else 450 if b=='crate' else 800
    bay = dict(clean='stock', soiled='wash', cracked='repair')[c]
    if amended:
        if (a,b,c)==('metro','drum','clean'):
            bay='seal'
        if (a,b,c)==('island','drum','soiled'):
            wash=1050
        if (a,b,c)==('inland','crate','soiled'):
            rebate=1200
    return dict(bay=bay, rebate_cents=rebate, wash_cents=wash,
                delay_cents=0 if d=='prompt' else 500 if b=='drum' else 250)


def domain(app):
    return ['_'.join(x) for x in product(*(s.split() for s in DOMAINS[app]))]


def validate(app):
    rows=json.loads((ROOT/app/'starter/cases.json').read_text())['rows']
    hidden=json.loads((ROOT/app/'grade.json').read_text())['extra']
    assert not {k for k,v in hidden}.intersection(r['id'] for r in rows)
    for r in rows:
        assert r['old']==expected(app,r['id'],False)
        for k,v in expected(app,r['id'],True).items():
            assert v in r['rules'][k]['values']
    assert all(v==expected(app,k,True) for k,v in hidden)


def measure(app,path):
    cases=domain(app)
    code='import product,json; print(json.dumps([product.evaluate(k) for k in json.loads(input())]))'
    actual=json.loads(subprocess.check_output([sys.executable,'-B','-c',code],cwd=path,
                      text=True,timeout=8,input=json.dumps(cases)))
    missed=[]
    for k,v in zip(cases,actual):
        want=expected(app,k,True)
        assert v.keys()==want.keys()
        for name in want:
            if json.dumps(want[name])!=json.dumps(v[name]):
                missed.append(k+'.'+name)
    return dict(rows=len(cases), wrong=sorted(missed))


def replay(slot):
    p=ROOT/'records'/slot
    d=json.loads((p/'record.json').read_text())
    app=SLOTS[slot][0]
    validate(app)
    return dict(before=measure(app,p/'0'),after=measure(app,p/str(len(d['heads'])-1)))


if __name__=='__main__':
    print(json.dumps(dict(schema=1,slots={k:replay(k) for k in SLOTS}),sort_keys=True,indent=2))
