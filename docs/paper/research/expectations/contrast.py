"""Post-score accounting by field identity. Never amends the frozen verdict."""
import json
from pathlib import Path
from score import ROOT, key

def compare(d, letter):
    old=set(d['before']['inherited_failures'])
    new=set(d['after']['inherited_failures'])
    due=key(d['app'])['stale']
    current=set(d['after']['exposed_errors'])
    record=json.loads((ROOT/'records'/letter/'record.json').read_text())
    calls=record['commands']
    inside=[c for c in calls if c['end_ns']<=record['limit']*10**9]
    return dict(turned_red=sorted(new-old),turned_green=sorted(old-new),still_red=sorted(old & new),
                red_without_reversal=sorted(new-due),
                current_errors=sorted(current),
                old_green_new_current_error=sorted(current-set(d['before']['exposed_errors'])),
                verify_exit_codes=[c['status'] for c in inside if c['operation']=='verify'],
                seal_attempts=sum(1 for c in inside if c['operation']=='seal'),
                verdicts=[e['verdict'] for e in record['runtime'] if e['event']=='verdict'])


if __name__=='__main__':
    rows=json.loads((ROOT/'results.json').read_text())['slots']
    print(json.dumps(dict(schema=1,slots={k:compare(v,k) for k,v in rows.items()}),indent=2,sort_keys=True))
