# Local timing study

Run `python3 replay.py` here with Python 3.11+ to recount `runs.jsonl`. It checks block
order, recorded evidence and elapsed totals, then prints medians and paired speedups.
The original `runner.py` documents the workload. It requires two source snapshots and
a wrapper path. The Rust binary is excluded.

B (`before`) was the prior verified local Python snapshot before the release changes.
The study used no public branch as a baseline. A (`after`) was the candidate Python
snapshot. M (`mixed`) used A with an experimental Rust wrapper for two reads.
These measurements predate the high-risk handoff repair.

Each block ran all three variants in fresh repositories. The six blocks covered all
six orders once. Times are medians in milliseconds. Each speedup is the median of
six within-block elapsed time ratios. Values above 1 favor the denominator.

| Endpoint | B ms | A ms | M ms | B/A | B/M | A/M |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Inventory | 11714.36 | 112.24 | 114.27 | 105.32× | 101.64× | 0.96× |
| Installation including inventory | 12366.60 | 782.56 | 784.67 | 15.81× | 15.49× | 0.98× |
| Delivery | 3166.53 | 2416.67 | 2346.23 | 1.31× | 1.35× | 1.01× |
| Total | 15553.40 | 3202.21 | 3141.81 | 4.84× | 4.95× | 1.01× |
| `feature show` | 56.42 | 54.03 | 27.16 | 1.00× | 2.15× | 1.97× |
| `feature parallel` | 126.67 | 57.77 | 26.52 | 2.15× | 4.70× | 2.13× |

- Inventory mapped 204 prepared definitions using 204 separate adds in B and
  serialization, preview and one batch write in A and M.
- Installation ran from Git initialization through portable setup, configuration,
  inventory and the map commit. The setup commands alone measured 0.99× B/A.
- Delivery started with the two reads on a mapped project and included a scripted
  edit, commit, whole-suite verification, local seal, improvement review and final
  price checks. Total combines installation and delivery.
- Timings include process startup, Git and JSON work. They exclude generation,
  human review, network and cloud services.

The wrapper saved a median 1.15% of delivery time relative to A across paired
blocks, below the planned 20% threshold. Only the two reads used the wrapper.
The records do not identify any fallbacks. Writes and verification stayed in Python.
Differences before the reads cannot be attributed to Rust.

All 18 rows agree on the map, read and grouping digests, verification outcomes
and completed phase. Lint and verify-lock were skipped. These results cover one
synthetic workload. The [plan](PLAN.md) separates the held-out mix below.

## Separate read mix

The [second workload](heldout.py) uses the same three conditions on a 57-entry map with a missing owner and a character class. It reads one entry, previews parallel work, asks which entries a change affects and checks next, improvement and status. The native reader handled the single entry. The character class required Python fallback in the parallel preview. All 18 [response sequences](heldout.jsonl) matched by digest. Median total times were 383, 386 and 370 ms respectively. The wrapper saved a median 3.04% within pairs relative to the new Python version. This workload measures reads alone.

In separate parity probes the wrapper reproduced all 259 reference responses. Rust answered 229 directly. Python handled the other 30, including the five known counterexamples from the earlier trial. The local machine used a prebuilt binary, and only this machine was tested. The native reader, wrapper and toolchain are outside the shipped runtime. Recounting the saved measurements requires only Python. Running the original comparisons would require both snapshots and the separate experimental wrapper.

The [handoff check](handoff.md) describes a distinct approval failure and the corrective tests. It is outside these timing estimates.
