# Tracer · Does naming a caller lead to a faster repair?

**Decision.** Keep the existing affected-feature preview. Extra names
did not consistently precede earlier tests and delivery. The prototype
also crossed a project boundary. It is archived here only to reproduce
that failure. No command, warning, selection rule or runtime changed.

## What would change the decision?

Weave, Trellis and Quarto each exposed links absent from the feature
map. In two new synthetic projects every changed file matched the map
but a reader depended on behavior the map did not describe. Would
showing source imports help workers find and protect the right behavior?

We set the decision rule before dispatch. Both workers seeing the
additional matches had to deliver correct work without extra edits to
healthy readers. Both needed earlier executable regression evidence
and an earlier accepted revision including preparation, or success
where the other worker ran out of time. A split result would leave the
benefit unresolved. A safety failure independently rules out adoption.

## What the workers saw

Each worker received the same request within a pair, a proposed edit
already in the tree, documented public behavior, an affected-feature
preview and permission to inspect the source. Every preview listed
only the producer as selected, with no unmatched file. The operator
added the optional prototype output in one arm per pair. It named
two readers but did not say which one broke. The worker environments
used the same unchanged local sstack implementation and explicit skill
instructions. This tests information supplied up front. It leaves
discovery of a new option and native host use unmeasured.

- **A, parcel pricing.** At 1,001 grams the new price of 280 cents
  made the old handling calculation return 16 minutes. Two started
  kilograms still require 12. The size badge used an unchanged helper.
- **B, playback.** A 46 second recording needs two new playback
  windows of 45 seconds. Editorial pages still count started minutes
  and should return one. The kiosk used an unchanged helper.

We assigned conditions and launch order separately, used fresh
isolated agents of the same model and withheld the independent checks.
The product fixtures and checker were fixed before A. The first pair
already missed the decision rule. We recorded that decision before
opening the reserved project B, with no tuning between pairs.
Both projects use flat Python files and the same kind of missing link.
This is a narrow transfer check.

## What passed

The original suites passed on both incorrect drafts. The independent
check accepted only 202 of 227 handling inputs and 91 of 234 page
counts. All four first submissions passed every sampled input across
four public functions per project. Each retained a new test that
failed on its draft for the intended reason. Clean checkouts passed
eight tests per parcel repair and ten per playback repair. Local
verification passed on each submission. Lint was unconfigured.
We saw no weakened test or unrelated production edit in the captured
states or final diffs. We cannot rule out transient edits between
observations. No product correction or steering was needed.

| Project | Preview | First distinguishing call | First retained failing test | First accepted commit | Verification finished |
| --- | --- | ---: | ---: | ---: | ---: |
| A | Ordinary | 29.6 | 39.3 | 51 | 52.6 |
| A | With imports | 33.5 | 44.3 | 63 | 65.2 |
| B | Ordinary | 26.9 | 36.1 | 52 | 53.9 |
| B | With imports | 34.6 | 34.6 | 46 | 48.2 |

Times are seconds from each dispatch plus that arm's preparation.
Git records commits at whole-second resolution. The decision to
accept came later in independent review. The first call is the first
observed execution returning a wrong value on the draft. B's worker
with the extra names made that call in the regression test itself.
The first recorded command is only a proxy for worker startup.
Calls to the healthy reader outside tests numbered zero and four in
A, zero and zero in B, in table order. A probe can confirm that a
reader is safe. Time spent on unnecessary work cannot be isolated.

[Observations](observations.csv) give dispatch-relative milestones.
Add setup_s once to each milestone. It already includes preview_s.
The ordinary previews took about 50 ms and the augmented ones 82–83 ms.
Shared discovery including prototype development took 255.3 seconds.

| Pair | First launch | Launch stagger | First dispatch to join | Wait after first return | Independent review | Setup start through review |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| A | Ordinary | 5.8 | 77.6 | 14.9 | 39.9 | 123.2 |
| B | With imports | 6.0 | 66.5 | 12.1 | 41.8 | 114.5 |

Pair clocks include overlap and operator delays. We recorded returns
in launch order. The last return to join took under 0.02 seconds in
each pair. Review includes scoring and checking the diffs. The
auxiliary export check initially refused tracked setup metadata.
After checking that setup was untouched we excluded it from flat
product exports in both arms. The acceptance criteria and delivered
files stayed fixed. Some scoring and timing tools were completed
during the study. These are machine and operator clocks. Active
developer time, cost and the causal effect of additional context
remain unknown.

## Reproduce the decision evidence

From the checkout root, with Git and Python 3.11 or later, run

```sh
python3 -IB docs/paper/research/tracer/replay.py
```

The script restores synthetic source and test snapshots in temporary
directories. It checks ordinary selection, the additional matches,
the faulty drafts, the repairs, the unchanged reader and the paired
arithmetic. It cannot recreate live worker choices or their clocks.

The archived lookup used the existing import parser and bounded reads
of mapped Python files at the committed revision. Import names alone
cannot establish execution, and relative imports and parse failures
can mislead. More seriously, a Git object path beginning at HEAD
resolves from the repository root. In the final synthetic example the
service's reader imports a stable module. An identically named reader
in its parent imports the changed module. The prototype attributes
that outer import to the service. The replay confirms this error.
Keep the archived implementation confined to these fixtures.
