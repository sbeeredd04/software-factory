"""Aggregate trajectories, keeping hints and committed actions apart."""
import json
from replay import load,ROOT

def counts():
    result=load(ROOT/'result.json')
    report={'schema':1}
    for policy in ('ticket','linked'):
        section=report[policy]=dict(hints={},workers={},overrides=0,corrected=0,changed_correct=0)
        for name,proj in result['projects'].items():
            data=proj[policy]
            for level in ('hints','workers'):
                for window in ('overall','prior'):
                    totals=section[level].setdefault(window,{})
                    for key,value in data[level][window].items():
                        totals[key]=totals.get(key,0)+value
            pairs=list(zip(data['hints']['trace'],data['workers']['trace'],strict=True))
            section['overrides']+=len(data['overrides'])
            section['corrected']+=sum(not h['correct'] and w['correct'] for h,w in pairs)
            section['changed_correct']+=sum(h['correct'] and not w['correct'] for h,w in pairs)
            r=load(ROOT/'saved'/(name+policy)/'record.json')
            assert r['clock']['ended']=='finished' and r['setup']['limit']==300
            assert r['clock']['limit']==300 and not any(not c['in_budget'] for c in r['commands'])
            t=data['timing']
            assert t['returned']<=300
            section[name]=dict(first=t['batches'][0],last=t['batches'][-1],first_fix=t['first_correct'],
                seal=t['seal'],offer=t['offer'],worker=t['returned'],setup=r['setup']['setup_s'],
                feed=r['setup']['feed_s'],opening_review=r['setup']['opening_review_s'],
                closing_review=load(ROOT/'saved'/(name+policy)/'followup.json')['elapsed_s'],
                independent_checks=sum(data['product'][r['final']].values()))
    report['windows'] = {}
    for name in result['projects']:
        times = {}
        for policy in ('ticket', 'linked'):
            record = load(ROOT/'saved'/(name+policy)/'record.json')
            start = record['dispatch']['ns']
            offset = (record['epoch_ns'] - start) / 1e9
            assert offset >= 0
            t = result['projects'][name][policy]['timing']
            elapsed = {k:v + offset for k, v in t.items() if k != 'batches'}
            assert elapsed['returned'] <= record['setup']['limit']
            times[policy] = dict(start=start, epoch_delay=offset, seconds=elapsed)
        first, last = sorted(times, key=lambda arm: times[arm]['start'])
        gap = (times[last]['start'] - times[first]['start']) / 1e9
        join = max((v['start'] - times[first]['start']) / 1e9 + v['seconds']['returned']
                   for v in times.values())
        report['windows'][name] = dict(first=first, gap=gap, to_both_finished=join, arms=times)
    return report

if __name__=='__main__':
    print(json.dumps(counts(),sort_keys=True,indent=2))
