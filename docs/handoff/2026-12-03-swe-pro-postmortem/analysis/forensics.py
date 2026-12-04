
import json,glob,os,collections,sys,re
B=sys.argv[1]
def events(f):
    out=[]
    if not os.path.exists(f): return out
    for l in open(f,errors='replace'):
        l=l.strip()
        if l.startswith('{'):
            try: out.append(json.loads(l))
            except: pass
    return out
agg={'baseline':collections.Counter(),'factory':collections.Counter()}
per=[]
for t in glob.glob(B+'/jobs/hard51-r1/*__*/*/'):
    arm=os.path.basename(os.path.dirname(t.rstrip('/'))).split('__')[0]
    task=os.path.basename(os.path.dirname(t.rstrip('/'))).split('__',1)[1][:45]
    ev=events(t+'agent/claude-code.txt')
    tools=collections.Counter(); skills=[]; fcmds=collections.Counter(); agents=[]
    for e in ev:
        m=e.get('message')
        if e.get('type')!='assistant' or not isinstance(m,dict): continue
        for c in m.get('content') or []:
            if c.get('type')!='tool_use': continue
            n=c['name']; tools[n]+=1; i=c.get('input') or {}
            if n=='Skill': skills.append(i.get('skill'))
            if n in('Agent','Task'): agents.append(i.get('subagent_type'))
            if n=='Bash':
                cmd=i.get('command','')
                mm=re.search(r'(?:^|[\s/])factory\s+(?:--project\s+\S+\s+)?([a-z-]+)',cmd)
                if mm: fcmds[mm.group(1)]+=1
    rw=t+'regrade/reward.txt'
    r=open(rw).read().strip() if os.path.exists(rw) else None
    pb=os.path.getsize(t+'agent/model.patch') if os.path.exists(t+'agent/model.patch') else None
    res=json.load(open(t+'result.json')) if os.path.exists(t+'result.json') else {}
    ex=res.get('exception_info'); ex=ex.get('exception_type') if isinstance(ex,dict) else None
    per.append(dict(arm=arm,task=task,r=r,ex=ex,patch=pb,ntools=sum(tools.values()),bash=tools['Bash'],edit=tools['Edit']+tools['Write'],read=tools['Read'],skills=skills,agents=agents,fcmds=dict(fcmds)))
    agg[arm].update(tools)
for a in agg: print(a, sum(agg[a].values()), agg[a].most_common(12))
fs=[p for p in per if p['arm']=='factory']
print('factory skill usage', collections.Counter(s for p in fs for s in p['skills']).most_common())
print('factory agents', collections.Counter(s for p in fs for s in p['agents']).most_common())
print('factory cmds', sum((collections.Counter(p['fcmds']) for p in fs),collections.Counter()).most_common())
print('baseline agents', collections.Counter(s for p in per if p['arm']=='baseline' for s in p['agents']).most_common())
import statistics
for a in('baseline','factory'):
    ps=[p for p in per if p['arm']==a and p['patch'] is not None]
    print(a,'median patch bytes',statistics.median(p['patch'] for p in ps),'median tools',statistics.median(p['ntools'] for p in ps))
json.dump(per,open(sys.argv[2],'w'),indent=1)
