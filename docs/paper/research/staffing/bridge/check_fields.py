"""Independently check every adjacent edge of the four-field subset lattice."""
from pathlib import Path
import json
import sys

def check(source):
    rows=json.loads(source.read_text())['omitted']
    changed={frozenset() if k=='none' else frozenset(k.split(',')):
             {(e['project'],e['job']) for e in r['changes']} for k,r in rows.items()}
    edges=0
    for a,u in changed.items():
        for b,v in changed.items():
            if a<b and len(b)==len(a)+1:
                if not u<=v:
                    raise ValueError('Nonmonotone disagreement')
                edges+=1
    low=min(len(v) for k,v in changed.items() if k)
    if len(changed)!=16 or edges!=32 or low!=10 or changed[frozenset()]:
        raise ValueError('Unexpected subset counts')
    print(f'{len(changed)} subsets, {edges} adjacent comparisons, minimum {low} changes for a strict subset')

if __name__=='__main__':
    check(Path(sys.argv[1]))
