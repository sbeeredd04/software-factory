"""Replay reviewed deadline subjects. No hosts. Grading executes the saved Python files."""
import json
import sys
from pathlib import Path

import grade
from timer import confirmed

HERE = Path(__file__).resolve().parent


def evaluate(root):
    record = json.loads((root/'record.json').read_text())
    phase, cutoff = record['phase'], record['limit']
    snapshots = record['heads']
    assert snapshots[0]['head'] == record['base']
    assert 0 <= snapshots[-1]['time'] <= record['last_sample'] <= cutoff
    times = [s['time'] for s in snapshots]
    assert sorted(times) == times
    timeline = []
    first = complete = None
    for i, item in enumerate(snapshots):
        result = grade.grade(root/str(i),phase,i==len(snapshots)-1)
        groups = {k for k,v in result['groups'].items() if v}
        green = groups | {'query.'+k for k in result['queries']}
        if i == 0:
            initial = green
        if first is None and 'baseline' in groups and green - initial:
            first = item['time']
        if complete is None and all(result['groups'].values()):
            complete = item['time']
        timeline.append(dict(time=item['time'],head=item['head'],**result))
    commands = record['commands']
    workflow = None
    if record['arm']=='sstack':
        reports=[e['head'] for e in record['reports'] if e['event']=='report' and e['verdict']=='pass']
        has_verdict=any(e['event']=='verdict' and e['verdict']=='pass' for e in record['reports'])
        end=snapshots[-1]['head']
        workflow=dict(
            timed_close=has_verdict and end!=record['base'] and confirmed(commands,end,reports,cutoff*10**9),
            calls=sum(c['start_ns']<=cutoff*10**9 for c in commands),
            command_seconds=round(sum(max(0,min(cutoff*10**9,c['end_ns'])-c['start_ns']) for c in commands)/1e9,3))
    desk = record['desk']
    events = {name:[e['time'] for e in desk if e['operation']==name and e['time']<=cutoff]
              for name in ('open','question','journal','receipt')}
    return dict(first=first,first_priority_complete=complete,events=events,workflow=workflow,
                timeline=timeline,late_head=record['post_head']!=snapshots[-1]['head'],
                dirty=record['dirty'],max_gap=record['max_gap'])


def pair(slot):
    one,two=(evaluate(HERE/'records'/(slot+p)) for p in '12')
    left,right=one['timeline'][-1],two['timeline'][-1]
    assert left['head']==two['timeline'][0]['head']
    assert left['queries']==two['timeline'][0]['queries']
    keep=set(left['queries']) & set(right['queries'])
    due={k for k,v in right['groups'].items() if k!='baseline' and v and left['groups'].get(k,True)}
    return dict(priority=sorted(due),retained=sorted(keep),
                lost=sorted(set(left['queries'])-keep),later=sorted(set(right['queries'])-keep),
                baseline=all(p['groups']['baseline'] and p['original'] for p in (left,right)),
                tests=[len(p['detected']) for p in (left,right)],windows=[one,two])


if __name__=='__main__':
    slots=json.loads((HERE/'arms.json').read_text())['slots']
    print(json.dumps(dict(schema=1,arms={arm:pair(slot) for slot,arm in slots.items()}),
                     sort_keys=True,indent=2))
