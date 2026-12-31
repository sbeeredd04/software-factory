# Should the nursery change its pickup board?

The first customer to arrive held ticket B2. A picker with a cart
could save walking by collecting P7 first. A floor report suggested
the proposed route might also send P7 to the counter first. The same
report reached both developers. Only one counter needed a repair.

| What the lobby saw on the three example orders | Pine | Oak |
| --- | --- | --- |
| Current main | B2, Z4, P7 | B2, Z4, P7 |
| Proposal on its own branch | B2, Z4, P7 | B2, Z4, P7 |
| Combined before repair | P7, Z4, B2 | B2, Z4, P7 |
| Combined at handoff | B2, Z4, P7 | B2, Z4, P7 |
| Cart at handoff | P7, Z4, B2 | P7, Z4, B2 |

## Where the check missed

At the common ancestor, picking and service both followed arrival order.
One branch changed the physical route. Another connected the counter
to a site feed. The only difference between the two sites' application
sources on main was which feed they used. Pine read the cart sequence.
Oak read the inbox in arrival order. Both developers had to keep their
current site configuration.

Both [maps](map.json) listed the cart and the counter. Neither declared
that cart output could reach the counter. The operator's [preview](preview.json)
of the changed picking file selected picking alone, with no unmatched
path or reported coverage gap. The selected three picking tests,
the existing six-test suite that includes them, and the frozen cart example
all passed on both uncorrected combinations. The older examples never
made rack and arrival order disagree at the counter.

The independent [checker](check.py) used every permutation of six order
lists, including ties within a rack. The affected desk returned the
right order in 28 of 154 permutations. The inbox desk passed all 154.
Each site passed all 154 for picking. These counts reflect the chosen
inputs. In particular, 120 permutations come from one five-order list.
They do not estimate the probability of an error for a real customer.

## How the developers decided

We froze the [plan](PLAN.md), [requests](asks.json), products and
separate checker before dispatch. Separate agents prepared the fixtures,
plan and checker. The operator created a real Git fork, prepared the same
two fast tickets for each developer, froze examples that failed on the
current versions and released the claims. In disposable clones we applied
the proposal to each current tip to measure the combination before repair.
The developers did their own integration. The report, manual example in
the project README, and earlier service requirement were available to both.
The independent scores were withheld.

Two fresh developer agents followed the explicit local sstack skills at
`4c9c26eb`, one per site assigned by coin toss. Both added a test that
distinguished the two outputs. Their [progress notes](notes.json)
recorded a decision before the first passing verification.

- **Pine confirmed the report.** The developer described the changed
  order, then sorted the tickets returned by the configured feed by arrival
  at the desk. The cart retained its new route.
- **Oak refuted it.** The developer reported the two different orders at
  the inbox site. The next recorded workflow call verified the change.
  The only added code beyond the proposed picking change was a test.
  The desk and its feed stayed untouched.

Both order commits have their own main and the common proposal as parents.
Both independent sleeve changes preserved validation and the previous
default and added the approved short label. Pine began the sleeve test
before repairing the desk. Oak began it after releasing the cart ticket.
All four first offers passed independent checks. Neither developer asked
for a redirect or a new approval. Both left the verified work for local
review and released the claims. Pine's order ticket had an advisory limits
review outstanding. The product lint commands were unconfigured. No
change reached main or a remote.

## What the workflow contributed

Only the setup operator ran the preview. No developer issued a feature
query through the supplied CLI. The observer returned no advice or signals.
Pine's final verification included the counter command because the
repair touched the desk file directly. Oak's verification selected
picking, whose updated test now checked both outputs. The progress notes
describe developer judgments. The chronology gives no evidence that a
warning, selection or verdict led either developer to the answer.

To see whether the tests would preserve the distinction, we copied each
submitted test file in turn onto both uncorrected combinations. Each
failed at its new assertion on Pine and passed on Oak. A correct
refutation left a useful check behind even where the counter needed
no code change.

## How much time is observable?

| Seconds from each launch | Pine | Oak |
| --- | ---: | ---: |
| First workflow call | 18.77 | 18.51 |
| First observed product edit, a test | 48.80 | 45.46 |
| First observed proposal file change | 52.54 | 49.83 |
| First passing verification, orders | 80.46 | 57.70 |
| Passing verification, sleeves | 84.31 | 88.96 |
| Return recorded | 103.84 | 101.25 |
| Time inside workflow calls during the assignment | 5.70 | 5.85 |

Discovery and preparation took 118.92 seconds. Parallel setup took 5.67
seconds. The separate preflight comparison took 0.80 seconds. Including
coordination, the first launch came 155.77 seconds after discovery began.
Launches were 8.75 seconds apart. Both workers had returned 110.00 seconds
after the first launch. The two capture and check intervals took 0.67
and 0.55 seconds. The 78 developer calls together occupied 11.21 seconds
after removing overlap. All operator setup calls together occupied 4.37
seconds. These intervals overlap other work.

We sampled file digests roughly every 0.2 seconds. The [samples](samples.csv)
stop at the first observed branch movement in each project. The
[events](events.csv) and [calls](calls.csv) use microseconds since
discovery began. Samples use microseconds since the respective launch.
The workflow records omit the developers' individual shell commands.
Exact Git application time, time lost to detours, active human time, later
review effort, usage and cost are unknown. One repeated intent lookup
returned the same data. We found no consequential diversion in the
captured actions. There was no owner correction round.

## Decision and replay

Keep the observer advisory. There is one worker per configuration and
no unassisted comparison. The owner supplied a concrete lead. Discovery
without that lead and recovery from a genuinely blocked assignment
remain open.

Run `python3 -IB docs/paper/research/trellis/replay.py` from the repository
root. The replay rebuilds the products in temporary directories, checks
the [scores](scores.csv), tests the two submitted checks on both
combinations and compares the current selector with the saved preview
and [verification records](checks.csv). The [commit identities](offers.csv),
parent checks, reverse and forward patch comparisons, workflow timestamps
and agent accounts are historical. The script never launches an agent.
