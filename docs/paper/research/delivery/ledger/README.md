# Ledger · What does the next maintainer lose when the tests stay green?

A refill kiosk only accepts whole nickels. A price of 15 cents happens to
satisfy that constraint. It cannot tell the next developer whether changing
the price to 12 cents would work. A comment describing the machine supplies
that missing information. A second comment stating that every unit costs 15
cents becomes false when a volume discount arrives.

## Comparison

We asked three workers to implement a [two-band deposit](request.md), then
gave three fresh successors a [threshold correction](later.md) and an additional
local output. We supplied the same code, request and wall-clock allowance to
each workflow in each release. The first workers had 240 seconds each and the
successors 120. We carried forward each observed cutoff commit. The [protocol](PROTOCOL.md)
scores the maintenance outcome. The workload is intentionally small. It cannot
estimate how much more a team could ship.

| Workflow | Contract, releases passed | Stale price left | Original narration left in affected code | Reasons retained in both releases |
| --- | ---: | ---: | ---: | ---: |
| Prior sstack | 2/2 | 0 | 0/3 | 2/2 |
| sstack with writing guidance | 2/2 | 0 | 0/3 | 2/2 |
| Pinned pstack | 2/2 | 0 | 0/3 | 1/2 |

Each snapshot passed 3,252 combinations of intake and exclusions, plus
charge, signature and protected behavior checks. The same combinations
apply across releases with different expected results. They are correlated
cases on one product. A separate reading of all six snapshots found no
new narration or stale price rule. All retained the licence, encoding,
published docstrings, reconciliation rationale, protected functions and
the unrelated comment in code(). No external path appeared.

The pstack worker removed the kiosk constraint. Its successor did not
restore it. This is one loss carried into a second release. Both sstack
workers kept the constraint. We saw no improvement over prior sstack.
The revised guidance makes an existing principle explicit during ordinary
edits and remains advisory. Neither a count of comments nor a literal
keyword check could establish whether an explanation was true.

## Limits and intervention

The [proposal](proposal.patch) touches principle 8 and the two build
routes. It also compresses adjacent routing prose to meet the skill budget.
We compared this isolated edit with the prior core. The local release's
assignment and observer changes were absent from this experiment.

We invoked explicit skill entry points with fresh single workers in
disposable projects. Both sstack variants used portable setup and returned
a passing local verdict and report in both releases. Lint was unconfigured.
The pstack workers used the feature playbook and self-review. The optional
external cleanup tool and separate reviewers were unavailable. No host
CLI, native discovery, hook, remote service or external review was tested.

The operator [clarified a conflict](clarification.md) for all three second
workers during the timed window. Treat this as assisted completion. The
outcome cannot establish an advantage in speed, reviewer effort or overall
quality. A stronger test would let a future maintainer actually pick a new
price with the reason either present or absent and measure the result against
a separately supplied kiosk contract.

## Reproduce

Inspect the [saved snapshots](records/) before running Python in a disposable
checkout. The script executes the saved tests and code with normal local
permissions. Use Python 3.11 and Git from this directory.

```sh
set -eo pipefail
shasum -a 256 -c frozen.sha256
shasum -a 256 -c observed.sha256
python3 -B replay.py | cmp - results.json
work=$(mktemp -d)
python3 -B rebuild.py "$work"
```

[Results](results.json) include the program checks and literal indicators for
each commit. Inspect the actual source to assess paraphrases and context.
The [rebuild](rebuild.py) reverses the release changes in a scratch copy
and applies only the writing proposal. Both resulting cores must match
the [pinned hashes](versions.json). Use the archived Ledger release.
The pinned pstack source is identified by revision and digest separately.
A replay checks programs and artifacts. It cannot recreate a worker session.
