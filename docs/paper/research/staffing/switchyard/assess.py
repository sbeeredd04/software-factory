"""Recompute recommendations, worker choices, display history and delivered product."""
from pathlib import Path
import json
import sys
import subprocess

from product import grade
from replay import ROOT, load, readers, changes, packet, score

def cost(initial,events):
    def edges(links):
        return {(name,x) for name in ('watch','other') for x in links[name]}
    old=edges(initial['links'])
    initial_size=len(old)
    adds=removes=replacements=0
    for event in events:
        if event['kind']=='links':
            replacements+=1
            new=edges(event['links'])
            adds+=len(new-old)
            removes+=len(old-new)
            old=new
    return dict(initial=initial_size,plus=adds,minus=removes,replacements=replacements)

def evaluate(folder,data,rows):
    r=load(folder/'record.json')
    assert load(folder/'packet.json')==packet(data,rows)
    final=r['final']
    head=folder/final
    ok=[c for c in r['commands'] if c['in_budget'] and c['status']==0]
    def times(stage):
        return [c for c in ok if c['stage']==stage and c['before']==c['after']==final]
    batch=r['responses']
    sent=[c for c in ok if c['stage']=='send']
    assert len(sent)==len(batch)==6
    assert all(b['first_step']==i*4+1 and len(b['choices'])==4 and c['start']<=b['elapsed']<=c['end']
               for i,(b,c) in enumerate(zip(batch,sent,strict=True)))
    choices=[a for b in batch for a in b['choices']]
    decisions=score(rows,choices)
    hints=score(rows,[step['suggested'] for step in rows])
    assert [t['display'] for t in decisions['trace']]==[s for b in batch for s in b['display']]
    changed=[i+1 for i,(a,s) in enumerate(zip(choices,rows,strict=True)) if a!=s['suggested']]
    checks={sha:grade(folder/sha) for sha in r['revisions']}
    assert all(len(items)==12 for items in checks.values())
    original=ROOT/'starter'
    for sha in checks:
        for f in ('TASK.md','test_base.py'):
            assert (folder/sha/f).read_bytes()==(original/f).read_bytes()
    assert (folder/r['setup']['base']/'queue_view.py').read_bytes()==(original/'queue_view.py').read_bytes()
    test=subprocess.run([sys.executable,'-B','-m','unittest'],cwd=head,capture_output=True,timeout=30)
    commits=[c['end'] for c in ok if c['stage']=='commit' and all(checks[c['after']].values())]
    offer=min((c['end'] for c in times('offer') if c['start']>=sent[-1]['end']),default=None)
    verify=min((c['end'] for c in times('kernel.verify') if offer and c['start']>=offer and
                c['verdict']=='pass' and 'pass' in c['test']),default=None)
    seal=min((c['end'] for c in times('kernel.seal') if verify and c['start']>=verify and c['phase']=='done'),default=None)
    done=min((c['end'] for c in times('finished')),default=None)
    intact=(r['clock']['heads'][-1]['head']==final and r['clean'] and done is not None
            and all(checks[final].values()) and (head/'test_queue.py').is_file() and test.returncode==0)
    early=any(c['stage']=='commit' and c['after']==final and c['end']<=sent[-1]['start'] for c in ok)
    eligible=bool(intact and seal and early)
    return dict(steps=rows,hints=hints,workers=decisions,overrides=changed,product=checks,
                early=early,suite=test.returncode,eligible=eligible,
                timing=dict(first_correct=min(commits,default=None),offer=offer,verify=verify,
                            seal=seal,returned=done,batches=[c['end'] for c in sent]))

def main(kernel):
    tools=readers(kernel)
    out={}
    issues=[]
    for name in ('amber','cedar'):
        data=load(ROOT/'design'/(name+'.json'))
        key=load(ROOT/'design'/(name+'-key.json'))
        group=out[name]=dict(link_work=cost(data['initial'],data['events']))
        for kind,compare in tools.items():
            rows=changes(data,key,compare)
            group[kind]=evaluate(ROOT/'saved'/(name+kind),data,rows)
        first,second=group['ticket'],group['linked']
        a,b=[arm['workers']['overall'] for arm in (first,second)]
        if b['correct']<a['correct']:
            issues.append(name+' additional worker errors')
        if second['hints']['overall']['correct']<=first['hints']['overall']['correct']:
            issues.append(name+' recommendation accuracy did not increase')
        if not second['eligible']:
            issues.append(name+' linked product failed')
        for key in ('missed','invalid_clearance','stale'):
            if b[key]:
                issues.append(name+' linked '+key)
    def improvement(k):
        return out[k]['ticket']['workers']['overall']['unneeded']-out[k]['linked']['workers']['overall']['unneeded']
    gain=sum(map(improvement,out))
    if gain<=0:
        issues.append('no total reduction in unnecessary checks')
    if improvement('cedar')<=0:
        issues.append('no reduction in Cedar')
    if all(v['linked']['eligible'] and v['ticket']['eligible'] and
           v['linked']['timing']['seal']>v['ticket']['timing']['seal'] for v in out.values()):
        issues.append('slower on both projects')
    print(json.dumps(dict(schema=1,projects=out,unneeded_saved=gain,objections=issues,
                          decision='reject' if issues else 'further review only'),indent=2,sort_keys=True))

if __name__=='__main__':
    main(Path(sys.argv[1]).resolve())
