# Which facts still hold when work resumes?

## Same name, different failure

The progress reader sees the two most recent verifier verdicts. When both
failed, compare the nonempty sets of failed check and command pairs. Missing
commands in older records have only a check name. Preserve a failure count
and the underlying evidence in the verifier. Do not print commands in the
advisory. An unchanged pair set can still hide partial progress inside one
test program.

The discovery case switched between staff and visitor fare checks for a
single feature. The earlier command now passed. The [kernel test](../../../tests/test_progress.py)
checks the effect through both progress and the assignment view.

A different parcel project used four attempts. We fixed the expected
transitions before applying the change. The verifier recorded the same
results and attempts under both observers.

| Observed failures | Earlier warning | Revised warning | Phase after verification |
| --- | --- | --- | --- |
| Units and zone | No | No | Build |
| Zone only | Yes | No | Build |
| Zone again, with a different output | Yes | Yes | Build |
| None | No | No | Integrate |

The comparison took 36 commands per arm. Summed command time was 14.058 s
and 14.525 s in a single run each. These times cannot establish a speed
difference. The observers left private command text out of the advice. We did
not test whether the revised warning changes a developer's next decision.

## Same queue, different authority

The first attempt reused a branch list for all merge waits in one selection.
After the first ancestry check we renamed the integration branch. The
candidate returned a ticket even though its explanation said to wait.
The revision rechecks the proposed winner. In the same setup, selection,
preview and the wake decision all returned no ticket when both had to wait.
With a third eligible ticket they returned that ticket. This is a check
at the point of recommendation. Branch state can change again before action.
Existing merge permission and verification checks still apply.

The prospective comparison used two discovery tickets from separate projects
and three new requests. Before fixture setup we chose a minimum 350 ms
reduction in the sum of three rounded medians and required all seven named
outcomes. Six adjacent pairs per task alternated the order. The existing
implementation ran first on the first new queue and routine pairs. The
revision ran first on the first handoff pair.

| Selection task | Earlier median | Revised median | Earlier Git calls | Revised Git calls |
| --- | ---: | ---: | ---: | ---: |
| New request beside five verified waits | 769 ms | 469 ms | 35 | 17 |
| Resume a released checkpoint beside three waits | 582 ms | 409 ms | 23 | 13 |
| Continue a single owned build | 227 ms | 210 ms | 3 | 3 |

All paired outputs matched byte for byte. The seven named outcomes held,
including the pending examples and the checkout to resume. The summed
medians fell from 1,578 to 1,088 ms. Excluding the ordinary build still
leaves a 473 ms gain. The ordinary timing difference is consistent with
noise. The read-only improvement trial returned review. It authorized no
workflow change. To withdraw this candidate, revert the branch discovery
and final selection change together. Retain the branch-change case as a
regression check.

These local times include command startup. They exclude project creation,
earlier verification, agent execution, human review and any actual release.
A sum of task medians does not estimate the time to ship a product.

### Paired elapsed milliseconds

Each line preserves the execution pairs in order. Recompute each median by
averaging the middle two sorted times and rounding to a millisecond.

```text
fresh    before 713.287 829.66 780.319 757.134 730.006 835.824
fresh    after  392.055 401.862 466.124 478.738 470.879 517.459
handoff  before 563.967 587.146 610.437 577.483 648.954 545.267
handoff  after  402.457 422.687 419.056 400.675 386.266 416.418
control  before 231.487 198.961 251.627 245.678 223.444 209.025
control  after  203.986 222.253 236.261 209.943 204.968 209.44
```
