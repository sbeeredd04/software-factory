# What if work stops between checkpoints?

The [protocol](PROTOCOL.md) gave each worker four minutes. We asked a second question
**after seeing the results**. If work had stopped at an unannounced time, how many
capabilities would have worked on the last observed commit? We replayed all 37 recorded
revisions. No worker reran the tasks or planned for a shorter deadline.

On dispatch and kiosk, the smaller-commit instruction scored **30** and
original sstack scored **31** across the checkpoints at 60, 120 and 180 seconds. Giving every
instant from 0 to 240 seconds equal weight reverses their order. The variant averaged
**10.89** working capabilities, pstack **10.67** and original sstack **9.94**, out
of 19. The choice of deadlines matters. The original decision to leave the change
out of the default stands.

## Average number ready at a uniform deadline

Draw one elapsed time D uniformly from the full four minutes. Evaluate every arm
at that same time. For separately timed products, add the scores at D on their
own clocks. Each requested capability counts once within its product. The rental
pilot informed the smaller-commit proposal, so dispatch and kiosk form the matched
comparison for that proposal. The all-products row includes the pilot for context.
The single-checkout follow-up reused the requests under one shared budget.

| Workload | Available | Original sstack | pstack | Smaller commits | Module grouping |
| --- | ---: | ---: | ---: | ---: | ---: |
| Rental pilot | 7 | 3.678 | 4.365 | — | — |
| Dispatch | 7 | 3.213 | 4.300 | 4.339 | — |
| Kiosk | 12 | 6.727 | 6.366 | 6.547 | — |
| Dispatch and kiosk, separate clocks | 19 | 9.941 | 10.666 | 10.886 | — |
| All three, separate clocks | 26 | 13.618 | 15.031 | — | — |
| All three, one checkout | 26 | 12.425 | 14.592 | — | 13.932 |

A dash means the variant lacked runs for that comparison. The sums reuse the rows
above them. Each score is the last observed credit, including zero before the first
commit. A later failure would remove credit. All runs reached full credit by 240 s.

## Which deadlines favour original sstack over pstack?

The first three numeric columns partition 240 seconds. The last column measures how much
of that same time could change category under the polling model below. Durations
in seconds are rounded independently.

| Workload | Ahead | Tied | Behind | Ambiguous under a one-gap shift |
| --- | ---: | ---: | ---: | ---: |
| Rental pilot | 16.822 | 171.969 | 51.210 | 55.973 |
| Dispatch | 19.440 | 151.844 | 68.716 | 0.808 |
| Kiosk | 49.613 | 143.544 | 46.842 | 0.758 |
| Dispatch and kiosk, separate clocks | 25.233 | 143.544 | 71.223 | 0.790 |
| All three, separate clocks | 25.233 | 159.465 | 55.302 | 44.753 |
| All three, one checkout | 0.000 | 173.055 | 66.945 | 1.533 |

On dispatch and kiosk together, pstack first led at 58.608 s. Original sstack took
the lead at 129.830 s and both had all 19 at 155.063 s. In the single checkout,
pstack led over `[51.831, 76.089)`, `[91.097, 123.500)` and `[144.790, 155.073)`
seconds. The two tied elsewhere. The [complete interval list](deadlines.json)
gives exact endpoints in nanoseconds for each comparison.

## Why the calculation is exact

Let T equal 240,000,000,000 ns. For one run let tᵢ be the time the recorder first
saw revision i and cᵢ its score, starting with c₀ = 0. At deadline D, take the
last revision with tᵢ ≤ D, breaking equal timestamps in recording order. Call the
result C(D). The signed changes telescope to that score.

```text
C(D) = Σᵢ (cᵢ − cᵢ₋₁) 1{tᵢ ≤ D}
E[C(D)] = Σᵢ (cᵢ − cᵢ₋₁) (T − tᵢ) / T
```

Each indicator is one for a length T − tᵢ of the uniform interval. Linearity gives
the second equality, even if a later score falls. A commit first seen at T counts
at the fixed deadline and contributes zero duration to this average.

The [script](deadlines.py) also evaluates the integral directly. It merges all
event times with 0 and T. On each interval `[a, b)` the scores and their ordering
are constant. Add (b − a) times each arm's score at a to its area, and b − a to
the duration of the observed ordering. Divide the resulting integer areas in
capability-nanoseconds by T only at the end. A shared D matters for the ordering.
Adding independent product averages alone cannot recover the duration of a lead.

## How much can polling change?

The [recorder](capture.py) timestamps a successful observation. As a sensitivity
check, allow each recorded event at t to move anywhere in `[max(0, t − g), t]`,
preserving order. Here g is that run's largest recorded gap between polls, including
startup. This assumes we saw every relevant revision and that any delay fits
within g. It cannot recover unseen commits, correct a clock offset or bound
scheduling delays inside a poll.

At D, all events recorded through D must count in the history. Later events whose
windows reach D can also count, in order. Every prefix of those events is possible
by moving that prefix to D and leaving the rest unchanged. Taking the smallest
and largest attainable last scores and adding across runs gives each arm's range.
If the lowest sstack score against the highest pstack score and the reverse
extremes give different orderings, the deadline is ambiguous. The script splits
intervals at window starts as well as event times. This tests each deadline
separately. The ambiguous duration measures exposure to a change in ordering,
without assigning probabilities to delays.

All recorded scores were nondecreasing. Moving every event to its earliest
allowed time therefore maximizes the mean. For dispatch and kiosk the ranges are
9.941–9.960 for original sstack, 10.666–10.687 for pstack and 10.886–10.907
for smaller commits. The smaller-commit dispatch run reached seven at 120.284 s.
Even moving it back by its maximum gap of 0.268 s leaves it about 15 ms past
the two-minute checkpoint. In the single checkout the ranges are 12.425–12.452,
14.592–14.620 and 13.932–13.960 for original sstack, pstack and module grouping.
The rental [clock restart](README.md#timing-and-workflow-deviations) produced
initial gaps of 15.2 and 24.0 seconds. Applying those gaps to every later revision
makes that pilot especially uncertain.

A uniform deadline is a hypothetical preference. Real interruptions may cluster
near milestones. The same worker might choose different commits given another
budget. One run per condition gives no estimate of run-to-run variation. These
ranges describe a timing assumption on the saved traces. They provide no
confidence level or evidence of deployment.

## Reproduce the calculation

The [score replay](README.md#replay-the-scores) checks the saved inputs. To check
the analysis alone, run this from the study directory with Python 3.11 or later.

```sh
set -eo pipefail
python3 -B deadlines.py | cmp - deadlines.json
```

The script reads [separate-product scores](results.json) and [single-checkout scores](overload.json),
checks the four recorded checkpoints and compares the
integral with the signed-change formula. The [tests](../../../../tests/test_delivery_deadlines.py)
also sum the time each score level was available on the recorded traces and
enumerate every ordered timestamp shift on an eight-nanosecond example with
score drops and simultaneous events.
