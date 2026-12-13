# why-fails data

`rows.jsonl`: one row per valid trial, from `extract.py`. Fields: group, stamp, arm, task, level,
trial, task_pass, requirements (rid, tag, ok, answered), rounds (round, kind, questions, matched ids),
diff_added. No question or reply text.

Groups used (NAME:STAMPS:ARM):

```
baseline-v1:20261211T103817Z,20261211T121009Z,20261211T095313Z:baseline
pstack-v1:20261211T103817Z:pstack
pocock-v1:20261211T103817Z:pocock
factory-old-v1:20261211T103817Z:factory
factory-fixed-v1:20261211T114923Z,20261211T120040Z:factory
baseline-v2:20261211T140417Z:baseline
factory-pr16-v2:20261211T140407Z,20261211T152712Z,20261211T154409Z:factory
factory-h37a-v2:20261211T154418Z:factory
factory-h37b-v2:20261211T154427Z:factory
factory-defer-v2:20261211T152721Z:factory
factory-seeded-v2:20261211T152730Z:factory
```

Round kinds (`round_kind`): product_matched (a question matched a requirement's keywords),
process (every question names factory or workflow process), leadin_unmatched, other_unmatched.
The process regex misses some principles rounds; see the analysis, Finding 5.
