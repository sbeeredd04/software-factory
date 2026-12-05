
import json,sys,glob
t=sys.argv[1]
f=glob.glob(t+'agent/claude-code.txt')[0]
n=0
for l in open(f,errors='replace'):
    l=l.strip()
    if not l.startswith('{'): continue
    try: e=json.loads(l)
    except: continue
    m=e.get('message')
    if e.get('type')=='assistant' and isinstance(m,dict):
        for c in m.get('content') or []:
            if c.get('type')=='tool_use':
                n+=1; print('TOOL',c['name'],json.dumps(c.get('input'))[:700])
            elif c.get('type')=='text': print('TEXT',c['text'][:300])
    if e.get('type')=='result': print('RESULT turns',e.get('num_turns'),'cost',e.get('total_cost_usd'),'dur',e.get('duration_ms'))
