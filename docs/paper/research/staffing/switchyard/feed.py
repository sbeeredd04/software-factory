"""Record a worker's responses in order. Only future batches stay hidden."""
from pathlib import Path
import json
import os
import sys
import time

job=Path(__file__).resolve().parent
data=json.loads((job/'packet.json').read_bytes())
cards=data['cards']
size=4
def show(offset):
    if offset==len(cards):
        print('End of feed')
        return
    if offset==0:
        print('Initial state',json.dumps(data['initial'],sort_keys=True))
    print('Next updates')
    for row in cards[offset:offset+size]:
        print(json.dumps(row,sort_keys=True))

def run():
    root=job/'batches'
    receipts=[json.loads(f.read_text()) for f in sorted(root.glob('*.json'))]
    seq=len(receipts)*size
    if sys.argv[1]=='receive':
        (job/'opened').touch(exist_ok=True)
        show(seq)
        return
    choices=sys.argv[2:]
    if (not (job/'opened').exists() or seq>=len(cards) or len(choices)!=size
            or not set(choices)<={'check','keep','hold'}):
        raise SystemExit('Read the first batch and send four choices per batch.')
    cache=receipts[-1]['display'][-1] if receipts else 'pending'
    display=[]
    for i,choice in enumerate(choices,seq):
        if choice=='check':
            cache=data['status'][i]
        elif choice=='hold':
            cache='unknown'
        display.append(cache)
    record=dict(schema=1,first_step=seq+1,choices=choices,display=display,
                elapsed=(time.monotonic_ns()-int((job/'epoch').read_text().split()[0]))/1e9)
    with (root/f'{seq:03}.json').open('x') as file:
        file.write(json.dumps(record,sort_keys=True)+'\n')
    if seq+size==len(cards):
        (job/'complete').touch()
    show(seq+size)

if __name__=='__main__':
    run()
