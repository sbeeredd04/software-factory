# Tandem · Two changes pass separately. Can we ship both?

Ten seats should cost at least 50. Two discount changes passed verification
on separate branches. Git merged the edits without conflict. The original
kernel reported success, but the product charged 30.

[Crossing](../crossing/README.md) tested prohibited lines introduced by a
merge. Here each new line was allowed. Only the interaction broke a rule.
The intervention was to run the command that proved the rule again on
the proposed local merge, before committing it. No prompt changed.

## Decisions and product results

| Trial | First merge | Second merge | Independent label | Repair |
| --- | --- | --- | --- | --- |
| Hall, original | 80/80 | Landed, 60/80 | — | — |
| Hall, first revision | 80/80 | Stopped, tip unchanged | 80/80 | 80/80 |
| Yard, original | 80/80 | Landed, 66/80 | — | — |
| Yard, first revision | 80/80 | Stopped, tip unchanged | 80/80 | 80/80 |

The denominators count four reports at each size from 1 to 20. They
describe two constructed products. A dash means the original trial ended
at its broken commit. A stopped proposal earns no product score.

* **Hall.** The price starts at ten per seat with discounts of one and two.
  Raise the first discount to three and the second to four. The lower
  bound of five per seat binds only when the discounts combine. A repair
  applies that bound without changing either requested discount.
* **Yard.** A train fits at most four wagons and at most 18 units of total
  length. Raise wagon length from three to four, then motor length from
  two to three. Four wagons would need 19 units. The old calculation
  still returns three trips for ten wagons. The repair computes the
  capacity first and returns four trips.

## What changed at the decision

We froze the fixtures, independent expected outputs and order before
scoring. Hall exposed the failure. We froze the first revision before
its Hall trial and used it unchanged for Yard, with the edit order
reversed. The designer knew the Yard contract. This was a transfer
check on a different calculation, with the same setup and failure class.

Each trial began with a fresh local Git repository and no remote.
The same command, `python3 -B -m unittest -q contract`, passed on the
initial product and failed on a temporary break. We restored the product.
The guard was separate from the ticket examples and ordinary suite.
Three scripted lanes changed one setting each, including an independent
label. All twelve initial verifications passed with the bound command.
We used the local CLI for setup, ticket starts, verification, landing and
the read-only improvement brief. No host agent made a product decision.

The original kernel recorded two successful landings per project without
a command result at integration. We ran the guard on fresh clones of those
commits. It passed after the first edit and failed after the second.
The first revision compared a failing proposal with the integration tip.
Both calls exited zero with `landed=false`, `phase=build`, one charged
attempt and no landed event. The rule, command and repair step appeared
in the result. The tip, index and working status remained unchanged.
Only the expected untracked ticket files were present. No merge or
landing journal remained.

Both label changes landed while the second ticket was still open.
We merged the latest tip into each rejected lane, reproduced the failure,
changed only `app.py`, verified and landed. Each history contains both
original heads and the independent label. A separate review checked the
Git parents, recorded decisions and all 800 observations from fresh clones.

## A comparison can hide a regression

A follow-up used a source file and an optional copy. One worker updated
the source. The other added a copy and a test fixture requiring it.
Together they made a stale copy. The first revision kept the new fixture
when it tested the previous product, where no copy existed. Both sides
failed, so the kernel recorded an inconclusive result and accepted the merge.

The final revision compares against the integration tip's own fixtures,
as mapped feature checks do. The [mirror test](../../../../tests/test_landing_commands.py)
then rejected the stale copy and accepted its repair. This separate test
also checks that a preceding test cannot hide the failure by rewriting a
tracked file. [Permission checks](../../../../tests/test_command_authority.py)
cover an unattended request, an external receipt and a retired rule.
The four paired runs above describe the first revision.

An unavailable command, timeout or failure on both sides remains
inconclusive. That result alone permits a merge. A command may miss
other inputs or depend on outside data. These trials cover sequential
local integration with permission. They cannot establish a remote
guarantee, a general failure rate or developer time saved.

## Cost and reproduction

| Trial | Start through proof | Three lanes through verification | First two land calls | Additional recovery | Launch to return |
| --- | ---: | ---: | ---: | ---: | ---: |
| Hall, original | 1.10 | 10.39 | 2.43 | — | 17.18 |
| Hall, first revision | 1.44 | 14.41 | 3.46 | 7.26 | 29.95 |
| Yard, original | 0.99 | 10.55 | 2.47 | — | 17.24 |
| Yard, first revision | 0.88 | 9.87 | 3.19 | 7.19 | 24.49 |

Seconds on one machine. Recovery starts after observing the refusal and
ends after observing the repaired merge. It includes the label landing
and its independent check. Totals include process startup, observations,
clones, grading and the final brief. The columns omit some of those costs.
The slower arms did additional work. One earlier setup copied read-only
permissions and failed before proof in 0.68 seconds. Fresh trials copied
the contents. Discovery, implementation and review time by people are
unknown. The timings cannot separate command cost from machine load.

```sh
python3 -IB docs/paper/research/tandem/replay.py
```

The replay recounts [saved decisions](landings.json), verifies the
fixture digests and executes the actual products on eight states per
project. Its 1,280 checks include extra reconstructed states. Expected
failures must match exactly. The replay reads the recorded Git outcomes.
To exercise the current local landing code directly, run the two linked
test files with pytest.
