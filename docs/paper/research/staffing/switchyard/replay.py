"""Compare paired actions and the report that would actually stay on screen."""
from pathlib import Path
import json
import runpy
import sys

from design.cases import cases, truth
import linked
from transition import advance, oracle

ROOT=Path(__file__).resolve().parent
def save(file,data):
    file.write_text(json.dumps(data,indent=2,sort_keys=True)+'\n')

def load(file):
    return json.loads(file.read_bytes())

def readers(plugin):
    sys.path.insert(0,str(plugin))
    return dict(ticket=runpy.run_path(str(ROOT/'ticket.py'))['compare'],linked=linked.compare)

def action(signal):
    return {'unknown':'hold','no_new_evidence':'keep'}.get(signal,'check')

def changes(data,key,reader):
    state=data['initial']
    rows=[]
    exits={}
    conflicting=False
    for n,(event,expected) in enumerate(zip(data['events'],key,strict=True),1):
        after=advance(state,event)
        decision=oracle(state,after)
        if decision!=expected:
            raise ValueError((n,decision,expected))
        if event['kind']=='job' and event['ticket']=='desk':
            if exits.setdefault(event['job'],event['exit'])!=event['exit']:
                conflicting=True
        signal=reader(state,after)['signal']
        rows.append(dict(step=n,event=event,signal=signal,suggested=action(signal),
                         required=expected['action'],status=expected['status'],raw_conflict=conflicting))
        state=after
    return rows

def evaluate(rows,answers):
    current='pending'
    results=[]
    for step,selected in zip(rows,answers,strict=True):
        if selected=='check':
            current=step['status']
        if selected=='hold':
            current='unknown'
        required=step['required']
        match=selected==required
        results.append(dict(step=step['step'],choice=selected,display=current,correct=match,
            stale=current!=step['status'],unneeded=selected=='check' and required=='keep',
            missed=required=='check' and not match,invalid_clearance=required=='hold' and not match,
            wrong_hold=selected=='hold' and required!='hold',raw_conflict=step['raw_conflict']))
    return results

def summarize(records):
    return {key:sum(r[key] for r in records) for key in
            ('correct','stale','unneeded','missed','invalid_clearance','wrong_hold')} | dict(
            count=len(records),checks=sum(r['choice']=='check' for r in records))

def score(rows,choices):
    results=evaluate(rows,choices)
    return dict(overall=summarize(results),prior=summarize([r for r in results if not r['raw_conflict']]),
                trace=results)

def packet(data,rows):
    return dict(schema=1,initial=data['initial'],
                cards=[{'step':r['step'],'event':r['event'],'suggestion':r['suggested']} for r in rows],
                status=[r['status'] for r in rows])
