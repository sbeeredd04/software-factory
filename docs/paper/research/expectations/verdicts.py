"""Project a few public fields from synthetic run events, without local paths."""
from pathlib import Path
import json,sys
from capture import save
from prepare import ROOT

for slot in sys.argv[1:]:
    run=json.loads((ROOT.parent/'jobs'/slot/'repo/.factory/runs/update.json').read_text())
    events=[]
    for event in run['history']:
        if event['event']!='verdict':
            continue
        d=event['detail']
        items=[]
        for e in d['evidence']:
            entry=dict(check=e['check'],result=e['result'])
            if e['result']=='inconclusive':
                entry['base_and_change_red']='base exit 1, change exit 1' in e['detail']
            items.append(entry)
        events.append(dict(head=d.get('binding',{}).get('head'),verdict=d['verdict'],items=items))
    save(ROOT/'records'/slot/'verdicts.json',dict(schema=1,phase=run['phase'],events=events))
    print(slot,run['phase'],[(e['verdict'],[i['result'] for i in e['items']]) for e in events])
