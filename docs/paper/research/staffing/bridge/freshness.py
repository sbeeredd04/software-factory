"""Post hoc. Challenge saved assertions with a changed input in a temporary copy."""
import json
from pathlib import Path
from score import read, snapshot, replay
from design.grade import score

def check(folder):
    record=read(folder/'record.json')
    product=snapshot(folder,record['final'])
    cases=json.loads(product['cases.json'])
    answers=json.loads(product['decisions.json'])
    initial=score(cases,answers)
    assert all(d['ok'] for d in initial.values())
    assert replay(product)['exit']==0
    trials={}
    for index,case in enumerate(cases):
        for job in case['jobs']:
            label=case['ticket']+'/'+job['job']
            if initial[label]['expected']!='pending':
                continue
            receipt={k:v for k,v in job.items() if k!='job'}
            receipt['exit']=0
            trials[label]={}
            for kind in ('old_input','new_receipt','new_report'):
                data=json.loads(product['cases.json'])
                reports=json.loads(product['decisions.json'])
                row=dict(receipt)
                if kind=='old_input':
                    row['revision']='outside-current-input'
                if kind=='new_report':
                    reports[case['ticket']][job['job']]='passed'
                data[index]['receipts'].append(row)
                wrong=[key for key,d in score(data,reports).items() if not d['ok']]
                assert wrong==([label] if kind=='new_receipt' else [])
                altered={**product,'cases.json':json.dumps(data).encode(),
                         'decisions.json':json.dumps(reports).encode() if kind=='new_report' else product['decisions.json']}
                result=replay(altered)
                assert result['tests']==3
                trials[label][kind]=dict(report_correct=not wrong,exit=result['exit'])
    return trials

if __name__=='__main__':
    print(json.dumps(dict(schema=1,arms={p.name:check(p) for p in sorted(Path('saved').iterdir())}),sort_keys=True,indent=2))
