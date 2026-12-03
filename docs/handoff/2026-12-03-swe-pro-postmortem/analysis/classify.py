
import json,glob,os,re,sys,collections
B=sys.argv[1]
def load(t):
    ev=[]
    f=t+'agent/claude-code.txt'
    if os.path.exists(f):
        for l in open(f,errors='replace'):
            l=l.strip()
            if l.startswith('{'):
                try: ev.append(json.loads(l))
                except: pass
    return ev
EDIT=re.compile(r"open\([^)]*,\s*['\"]w|cat\s*>|sed -i|tee |>\s*[\w/.]+\.(go|py|ts|tsx|js)")
rows=[]
for t in glob.glob(B+'/jobs/hard51-r1/*__*/*/'):
    job=os.path.basename(os.path.dirname(t.rstrip('/'))); arm,task=job.split('__',1)
    ev=load(t)
    rw=t+'regrade/reward.txt'; r=open(rw).read().strip() if os.path.exists(rw) else None
    res=json.load(open(t+'result.json')) if os.path.exists(t+'result.json') else {}
    ex=res.get('exception_info'); ex=ex.get('exception_type') if isinstance(ex,dict) else None
    calls=0; cer=0; first_edit=None; phases=[]; verdicts=[]; bg_open=0; nres=0; pending={}
    for e in ev:
        if e.get('type')=='result': nres+=1
        m=e.get('message')
        if not isinstance(m,dict): continue
        for c in m.get('content') or []:
            if c.get('type')=='tool_use':
                calls+=1; n=c['name']; i=c.get('input') or {}
                cmd=i.get('command','') if n.lower()=='bash' else ''
                fp=i.get('file_path','')
                is_cer = (n=='Skill') or bool(re.match(r'\s*factory\b',cmd)) or '/opt/factory-src' in fp or '/.factory/' in fp
                if is_cer: cer+=1
                mm=re.search(r'factory run advance \S+ (\w+)',cmd)
                if mm: phases.append(mm.group(1))
                if first_edit is None and not is_cer and ((n in('Edit','Write') and '/.factory/' not in fp) or (cmd and EDIT.search(cmd) and 'factory' not in cmd[:20])): first_edit=calls
                if n in('Agent','Task'): pending[c['id']]=i.get('subagent_type')
                if i.get('run_in_background'): bg_open+=1
            if c.get('type')=='tool_result' and c.get('tool_use_id') in pending:
                txt=json.dumps(c.get('content'))[:4000]
                v=re.findall(r'\b(PASS|FAIL|pass|fail|verified|not verified|approve|request changes|blocking)\w*',txt)
                verdicts.append((pending[c['tool_use_id']], (collections.Counter(x.lower() for x in v).most_common(3))))
    rows.append(dict(arm=arm,task=task[:48],r=r,ex=ex,calls=calls,cer=cer,first_edit=first_edit,phases=phases[-1] if phases else None,allph=phases,verdicts=verdicts,bg=bg_open,nres=nres))
json.dump(rows,open(sys.argv[2],'w'),indent=1)
fac={x['task']:x for x in rows if x['arm']=='factory'}; bas={x['task']:x for x in rows if x['arm']=='baseline'}
print('== factory unresolved (r!=1)')
for k,x in sorted(fac.items()):
    if x['r']!='1':
        b=bas.get(k,{}).get('r')
        print(f"{k[:40]:40} base={b} ex={x['ex']} calls={x['calls']} cer={x['cer']} firstEdit={x['first_edit']} lastPhase={x['phases']} bg={x['bg']} results={x['nres']} verif={[v[0].split(':')[-1]+str(v[1]) for v in x['verdicts']]}")
print('== factory-only wins')
for k,x in sorted(fac.items()):
    if x['r']=='1' and bas.get(k,{}).get('r') not in ('1',None):
        print(f"{k[:40]:40} calls={x['calls']} cer={x['cer']} lastPhase={x['phases']} verif={[v[0].split(':')[-1]+str(v[1]) for v in x['verdicts']]}")
import statistics as st
for a,d in (('baseline',bas),('factory',fac)):
    xs=list(d.values())
    print(a,'calls med',st.median(x['calls'] for x in xs),'ceremony share',round(sum(x['cer'] for x in xs)/max(1,sum(x['calls'] for x in xs)),2),'first_edit med',st.median([x['first_edit'] for x in xs if x['first_edit']] or [0]),'multi-result',sum(x['nres']>1 for x in xs))
ver=[x for x in fac.values() if any('verifier' in (v[0] or '') for v in x['verdicts'])]
nov=[x for x in fac.values() if x not in ver]
print('verifier ran', len(ver), 'resolved', sum(x['r']=='1' for x in ver), '| no verifier', len(nov), 'resolved', sum(x['r']=='1' for x in nov))
print('last phase dist', collections.Counter(x['phases'] for x in fac.values()))
print('resolve by multi-result factory', collections.Counter((x['nres']>1, x['r']) for x in fac.values()))
print('resolve by multi-result baseline', collections.Counter((x['nres']>1, x['r']) for x in bas.values()))
