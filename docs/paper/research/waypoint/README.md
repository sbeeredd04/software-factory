# Waypoint · where does verification time go?

An earlier [recovery experiment](../turnstile/README.md) showed why the
verifier needs to distinguish work a branch inherited from changes that
arrived later. Could that distinction be made cheaper? We left the check
intact and kept the existing Git selection. Neither proposed change met
its decision rule.

## What each delivery had to preserve

At revision `6512e693` we created eleven local Git projects with the
same 24-zone ferry service. Each zone starts at 40 plus three times its
zone number per rider. An approved ticket raises one rate by two. A
worker branched for zone 24 after four or sixteen accepted changes.
Two more changes landed before work on that branch began. The requested
edit worked, but the script also restored the old rate for zone 2.

All eleven first verifications identified zone 2 and deferred just the two
later tickets. After correcting zone 2, branch verification passed and the
local merge ran all seven or nineteen examples. An independent check covered
one to eight riders in every zone. Each broken change missed exactly eight
fares. Each repaired branch and merged checkout passed 192 of 192 against
its own schedule. A retry without a claim was refused every time and left
the result unchanged. Across the four pairs below, Git trees matched at
branch creation, after the other changes, at the defect, after repair and
at the final merge. The products use one pricing rule and one branch layout.

## Could a cheaper history query move the total?

The [first plan](PLAN.md) required at least 250 ms and 10% of delivery
in the ancestry queries inside `lanes.split_landed`. Traces time child
processes through output collection. The selector includes its Git calls.
The example columns include reruns against the previous revision where
needed. All times are seconds.

| Inherited | Delivery | Ancestry calls | Ancestry time | Whole selector | Verify examples | Merge examples |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 4 | 6.136 | 12 | 0.144 | 0.147 | 0.618 | 0.216 |
| 16 | 7.578 | 36 | 0.425 | 0.434 | 1.281 | 0.552 |

The larger trace reached 5.60%. Even removing the whole selector would
account for only 5.73% at fixed cost elsewhere. A separate run with 16
inherited tickets took 8.376 seconds without tracing. Each condition ran
once. The difference cannot establish tracing overhead.

## A separate test of the Git entry point

The larger trace spent 4.281 seconds on 358 other Git calls across
preparation, verification and integration. The smaller trace recorded
358 such calls in 4.202 seconds. Repeated arguments can have
different inputs. We retained every check and varied only how a disposable
process found Git on one Mac. Both routes reported the same Apple Git
2.54.0 build and helper path. The default resolved to the system command.
The comparison used a private link to the selected Xcode Git executable.

| Inherited | First route | Default (s) | Direct (s) | Default minus direct (s) |
| ---: | --- | ---: | ---: | ---: |
| 4 | Default | 6.111 | 9.893 | −3.782 |
| 16 | Direct | 19.332 | 12.305 | +7.027 |
| 4 | Direct | 5.949 | 3.557 | +2.392 |
| 16 | Default | 6.647 | 4.691 | +1.956 |

Median paired savings were 2.174 seconds and 32.88%. One reversal matters.
The [comparison plan](launch-plan.md) required improvement in both orders.
Before the first timed target in this comparison, the executable rule
required a positive saving in each pair, including both orders at each
size. Three of four pairs improved. The direct route took 61.89% longer in
the first pair. We retained that observation, left the rail history unused
and made no change to the default or the setup guide. The clocks do not
identify why the times varied.

## What the clocks include

The delivery clock sums branch creation, ticket intake, drafting and
freezing the example, edits and commits, failed verification, correction,
successful verification and local integration. Independent histories were
prepared in parallel with up to four processes. The branch creation step
ran during preparation. The remaining target steps ran serially. History
construction and the two unrelated landings stay outside the target clock.
Including [launch spread and joins](clocks.txt), initial history construction took 87.47
seconds and the three target processes took 23.17 seconds. The comparison
used 116.45 and 72.71 seconds respectively. Resolving and checking the
alternative executable once took 32 ms.

[Records](records.csv) preserve execution order and separate setup, prior
work, correction, independent fare checks during delivery and retry
(`review_s`), improvement lookups and refusal. Blank fields are unmeasured.
The CLI ran locally with explicit start and improve steps. Product edits
were prescribed. Human effort, agent decisions, native host behavior and
total cost per accepted change remain unknown.

## Replay from the repository root

```sh
python3 -IB docs/paper/research/waypoint/replay.py
python3 -IB docs/paper/research/waypoint/product_replay.py
```

The first command checks the historical counts and timing arithmetic.
The second reconstructs each distinct fare schedule and runs the independent
checker on the regression, repair and integration. Neither repeats the
historical Git sessions or measures the reader's environment.
