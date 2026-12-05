
import json,glob,sys
for pat in sys.argv[2:]:
    t=glob.glob(sys.argv[1]+'/jobs/hard51-r1/factory__'+pat+'*/*/')[0]
    pend={}
    print('=====',pat)
    for l in open(t+'agent/claude-code.txt',errors='replace'):
        l=l.strip()
        if not l.startswith('{'): continue
        try:e=json.loads(l)
        except: continue
        m=e.get('message')
        if not isinstance(m,dict): continue
        for c in m.get('content') or []:
            if c.get('type')=='tool_use' and c['name'] in('Agent','Task'): pend[c['id']]=c['input'].get('subagent_type')
            if c.get('type')=='tool_result' and c.get('tool_use_id') in pend:
                cc=c.get('content'); txt=cc if isinstance(cc,str) else ' '.join(x.get('text','') for x in cc if isinstance(x,dict))
                print('--',pend[c['tool_use_id']],':',txt[:900].replace('\n',' | '))
