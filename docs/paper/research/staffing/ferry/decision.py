"""Reconcile elapsed times, overlaps and recorded decisions. No new worker requests."""
import json
from pathlib import Path

root = Path(__file__).resolve().parent
def read(path):
    return json.loads(path.read_text())

def at(name):
    return rec[name]['epoch_ns']/1e9

def stopped(name):
    r=rec[name]
    ends = [c['end'] for c in r['commands'] if c['stage']=='finished' and c['in_budget']]
    return min(ends,default=r['setup']['limit']) if r['epoch_ns'] else 0

def events(name, stage):
    return [c for c in rec[name]['commands'] if c['stage']==stage]

def stamps(name):
    r=rec[name]
    setup=r['setup']
    arm=results[name]
    allocation=arm['worker_s']
    assert allocation<=setup['limit'] or not arm['delivered']
    return dict(setup=setup['setup_s'],start_improve=setup['improve_s'],lead=stopped(name),
                allocated=allocation,first_correct=arm['correct_commit_s'],verified_delivery=arm['delivery_s'],
                offer=arm['offer_s'],verified=arm['verify_s'],seal=arm['seal_s'],checks=[arm['score'],arm['total']],
                attempts={key:len(events(name,key)) for key in ('commit','offer','kernel.verify','kernel.seal','join')},
                successful_offer_count=sum(c['status']==0 and c['in_budget'] for c in events(name,'offer')),
                max_poll_gap=r['clock']['max_gap'])

def test_margin():
    s,t=results['2S']['delivery_s'],results['2T']['delivery_s']
    if None in (s,t):
        return dict(saving_s=None,fraction=None,met=False)
    return dict(saving_s=s-t,fraction=(s-t)/s,met=(s-t)>=max(15,.15*s))

def report():
    detail={name:stamps(name) for name in results}
    complete=all(r['delivered'] for r in results.values())
    margin=test_margin()
    join=events('2T','join')
    delegated=rec['2D']['epoch_ns'] is not None
    team={}
    if delegated:
        delta=at('2D')-at('2T')
        end=delta+stopped('2D')
        accepted=[j for j in join if j['in_budget'] and not j['status']]
        team=dict(request_return=events('2T','split')[0]['end'],delegate_start=delta,
                  delegate_stop=end,delegate_time=stopped('2D'),overlap=max(0,min(end,stopped('2T'))-max(0,delta)),
                  join_attempts=len(join),join_seconds=sum(j['end']-j['start'] for j in join),
                  join_accepted_at=accepted[0]['end'] if accepted else None)
        if results['2S']['delivered']:
            solo=results['2S']['delivery_s']
            target=solo-max(15,0.15*solo)
            team.update(margin_deadline=target,joinable_no_earlier_than=end,
                        margin_possible_at_return=end<=target,
                        after_return=(results['2T']['delivery_s']-end) if results['2T']['delivered'] else None)
    totals={}
    for arm in 'ST':
        rows=[r for name,r in detail.items() if name.endswith(arm)]
        totals[arm]=dict(delivered=sum(r['verified_delivery'] is not None for r in rows),
                         summed_delivery=sum(r['verified_delivery'] for r in rows) if all(r['verified_delivery'] is not None for r in rows) else None,
                         worker_seconds=sum(r['allocated'] for r in rows),
                         preconfigured_setup=sum(r['setup']+r['start_improve'] for r in rows)
                            + (rec['2D']['setup']['setup_s'] if arm=='T' else 0))
    conflict=None
    if results['3S']['delivered'] and results['3T']['delivered']:
        conflict=results['3T']['delivery_s']<=results['3S']['delivery_s']
    return dict(schema=1,timing_s=detail,team=team,totals=totals,
                start_T_minus_S={str(n):at(f'{n}T')-at(f'{n}S') for n in range(1,5)},
                all_delivered=complete,r2_margin=margin,r3_no_slower=conflict,
                necessary_conditions=complete and margin['met'] and conflict,automatic_promotion=False)

if __name__=='__main__':
    rec = {p.parent.name:read(p) for p in (root/'saved').glob('*/record.json')}
    results = read(root/'results.json')['arms']
    print(json.dumps(report(),indent=2,sort_keys=True))
