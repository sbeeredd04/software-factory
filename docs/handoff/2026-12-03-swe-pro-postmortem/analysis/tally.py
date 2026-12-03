
import json,glob,os,collections,sys
B=sys.argv[1]
ids=[l.strip() for l in open(B+'/results/hard51/ids.txt') if l.strip()]
rows=collections.defaultdict(dict)
for job in glob.glob(B+'/jobs/hard51-r1/*__*'):
    name=os.path.basename(job); arm,task=name.split('__',1)
    for t in glob.glob(job+'/*/'):
        rw=t+'regrade/reward.txt'
        rew=float(open(rw).read().strip()) if os.path.exists(rw) else None
        res=json.load(open(t+'result.json')) if os.path.exists(t+'result.json') else {}
        exc=(res.get('exception_info') or {}).get('exception_type') if isinstance(res.get('exception_info'),dict) else res.get('exception_info')
        cost=None; turns=0
        f=t+'agent/claude-code.txt'
        if os.path.exists(f):
            for line in open(f,errors='replace'):
                line=line.strip()
                if line.startswith('{'):
                    try: e=json.loads(line)
                    except: continue
                    if e.get('type')=='result':
                        cost=max(cost or 0,e.get('total_cost_usd') or 0); turns+=e.get('num_turns') or 0
        rows[task][arm]=dict(r=rew,cost=cost,turns=turns,exc=exc)
out={'ids':len(ids)}
for arm in ('baseline','factory'):
    vals=[rows[t][arm] for t in rows if arm in rows[t]]
    graded=[v for v in vals if v['r'] is not None]
    out[arm]=dict(jobs=len(vals),graded=len(graded),resolved=sum(v['r']==1 for v in graded),cost=round(sum(v['cost'] or 0 for v in graded),2),mean_turns=round(sum(v['turns'] for v in graded)/max(1,len(graded)),1),exc=collections.Counter(str(v['exc']) for v in vals if v['exc']))
both=[t for t in rows if all(a in rows[t] and rows[t][a]['r'] is not None for a in ('baseline','factory'))]
out['paired']=len(both)
out['b_only']=[t[:60] for t in both if rows[t]['baseline']['r']==1 and rows[t]['factory']['r']!=1]
out['f_only']=[t[:60] for t in both if rows[t]['factory']['r']==1 and rows[t]['baseline']['r']!=1]
out['both_fail']=sum(1 for t in both if rows[t]['factory']['r']!=1 and rows[t]['baseline']['r']!=1)
out['missing']=[i[:50] for i in ids if i not in rows]
print(json.dumps(out,indent=1,default=str))
