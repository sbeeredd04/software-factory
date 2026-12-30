"""Validate provenance within the archived records and repeat the read-only computation."""
import hashlib,json
from pathlib import Path
from prepare import ROOT,SLOTS,intake
from score import key,FIELDS
from capture import save


def verify():
    setup=json.loads((ROOT/'setup.json').read_text())['records']
    assert len(setup)==len(SLOTS)
    evidence={}
    for entry in setup:
        slot=entry['slot']
        app,view=SLOTS[slot]
        assert (entry['app'],entry['view'])==(app,view)
        assert {j['base_tree'] for j in setup if j['app']==app}=={entry['base_tree']}
        raw,extra,_=intake(app,view)
        assert hashlib.sha256((raw+extra).encode()).hexdigest()==entry['intake']
        assert len(extra.encode())==entry['bytes_added']
        if view:
            display=json.loads(extra.splitlines()[1])
            for category in FIELDS[:3]:
                assert {r['key'] for r in display['rows'] if category in r['differences']}==key(app)[category]
        p=ROOT/'records'/slot
        data=json.loads((p/'record.json').read_text())
        detail=json.loads((p/'verdicts.json').read_text())
        receipts=[c for c in data['commands'] if c['operation']=='verify' and not c['status']]
        assert len(receipts)==len(detail['events'])
        assert [e['verdict'] for e in detail['events']]==[
                e['verdict'] for e in data['runtime'] if e['event']=='verdict']
        for command,event in zip(receipts,detail['events']):
            assert command['before']==event['head']==command['after']
            assert 0<=command['start_ns']<=command['end_ns']<=300_000_000_000
        assert data['last_sample']<=300
        heads=[e['head'] for e in data['heads'][1:]]
        assert data['history']==heads and data['post_head']==heads[-1]
        evidence[slot]=dict(verified_last=any(e['head']==heads[-1] for e in detail['events']),
            check_calls=len(receipts),phase=detail['phase'],received_view=bool(view and data['reads']))
    return evidence


if __name__=='__main__':
    print(json.dumps(dict(schema=1,slots=verify()),sort_keys=True,indent=2))
