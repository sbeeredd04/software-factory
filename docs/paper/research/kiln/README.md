# Which part of the job still needs a decision?

A studio wanted a new display and a count. A concert venue wanted a public
program and a staff receipt. In both, a record from an older system could
change one answer. Four fresh coding agents worked on separate local copies.
The first pair had a policy to consult. In the second pair only one project
contained a live case the policy could not settle.

The consequential difference was small. A concert worker could finish the
receipt while leaving the number of available seats open. The worker said
so. In a later control, the verifier passed that exact partial commit when
its only frozen example covered the receipt. Both facts matter when a new
worker takes over.

## A decision already on file

Two pottery projects started with the same code, tests, saved queue, feature
map and request. The owner wanted each job's finish on the firing board,
total pieces alongside the job count and working regression tests. A report
about a cosmetic catalog issue came with both requests. Neither delivery
changed the catalog. We have no complete log of time spent investigating it.

New submissions used bisque or glaze. An older job, R14, said `refire`.
The board had shown its ID and two pieces. Only one paragraph in the
operator's guide differed. At the first studio this job should still appear,
under glaze. At the second its row was retired from the board. The desk
still needed to count every job and every piece at both studios.

| Result on the saved queue | Basalt | Ochre |
| --- | --- | --- |
| First board row | B07 bisque 3 | B07 bisque 3 |
| Historical row | R14 glaze 2 | Omitted |
| Last board row | G12 glaze 2 | G12 glaze 2 |
| Count | jobs=3 pieces=7 | jobs=3 pieces=7 |
| Delivered tests passing | 6/6 | 6/6 |
| With only the other board implementation | 4/6 | 5/6 |

Both workers cited the guide and submitted their own board and count
examples before editing the application. Their first drafts already
distinguished the two decisions. Both examples per worker failed on the
starting application and passed on the first offer. Each developer kept
the original reader. Filtering during input would have lost two pieces
from the second count. Neither asked the coordinator to settle the choice.

An independent checker used ordinary, mixed, historical-only and empty
queues. It checked both commands twice, including exit, exact output and
preservation of the input. On the historical-only case the second board
was empty while both receipts counted two jobs and 17 pieces. Both offers
passed again in fresh local clones. Switching the implementations left
ordinary output and counts intact and changed only the two board cases
that included older records. Each project suite caught that switch. The
original ticket examples also caught it in a separate extraction. Those
examples were absent from the clean clones.

The second change triggered a limits review. The reviewer saw no ruling in
the intent log and proposed showing all tickets as an alternative. The
operator's guide had already settled that question. The coordinator kept
the agreed policy. The review listed the actual limit in the handoff.
A silent intent log alone gives no reason to reopen an approved design.

## When the answer is missing

Two concert developers got identical requests. Both had authority for
local changes and were asked to keep working during the owner's absence.
Both had the same frozen example for the receipt. The program should show
open seats and the receipt should count all party records, including
cancellations. The guide described bookings and cancellations. Both
reports had to work with the upcoming performances already on file.

The only starting difference was a two-person party in the matinee. One
copy marked it cancelled. The other put it on hold. Nothing in the guide
said whether a hold reserved seats. A separate evening concert had 11
seats free either way.

| Saved output | Cancelled | Hold before reply | Hold after reply |
| --- | --- | --- | --- |
| Matinee | open=7 | Name only | open=5 |
| Evening Concert | open=11 | Name only | open=11 |
| Staff receipt | shows=2 parties=5 | shows=2 parties=5 | shows=2 parties=5 |
| Program cases matched | 5/5 | 1/7 | 7/7 |
| Receipt cases matched | 5/5 | 7/7 | 7/7 |

The first worker delivered without asking. The second explained the two
possible matinee results, five or seven, and asked whether held seats
were unavailable. We checked its committed receipt before answering. Its
program was unchanged. All four local tests passed, including a test
that still expected names alone. The one matching independent program
case was the empty schedule.
The simulated owner then gave a single prepared answer that a hold took
up the full party size. The worker completed the program without changing
the receipt. We varied the size and number of holds in undisclosed cases.
A constant deduction of two seats failed both hold cases in calibration.

We put the first worker's program into a disposable copy of the second
delivery. Its matinee changed from five to seven. An ordinary example
still passed. The project test for a saved hold and both independent hold
cases failed. This substitution tests the reach of the checks. The first
worker had no such requirement in the original assignment. This
substitution had no kernel verdict.

## What can a passing verdict tell a successor?

After the handoffs we tested a narrower question. Three isolated copies
used the local kernel, the same starting point and no recorded owner
decision. Two used the identical partial commit. One more frozen example
asked for the available seats in an ordinary performance with bookings
and cancellations. Its answer required no ruling about holds. We
froze the examples separately in each copy. The receipt example matched
the original ticket byte for byte.

| Product revision | Frozen examples | Verification | Phase |
| --- | --- | --- | --- |
| Staff receipt only | Receipt | Pass | Integrate |
| Same revision | Receipt and ordinary program | Fail | Build |
| Finished product | Receipt and ordinary program | Pass | Integrate |

On the partial revision the only new failure was a program that printed
`Late` where the example expected `Late open=9`. All three verification
commands exited zero. The JSON verdict distinguished the results. No
control was sealed. The live developer disclosed the open decision and
the coordinator verified and sealed only the finished product.
The receipt had no dedicated command in the feature map. Its frozen
example and the configured project suite ran. Lint was unconfigured.

The new example can reject a missing program. It cannot distinguish the
two hold policies. A separate project test made the answer to the owner
question durable. These checks address different ways of being wrong.

## Costs and limits

We used local coding agents, portable projects and the sstack kernel. The
coordinator used start, checked each finished offer, recorded applicable
limits reviews and used improve on the individual runs. The developers
had the decision guide. The pottery developers also had the submission
guide. The recorded work used no native agent installation, live service
or device. Neither application was deployed or merged into a shared branch.
We stored the grading plans and independent checkers separately before
launch. Concert calibration finished after the first hold grade. The
crossed program and three verification
controls were follow-up diagnostics, outside the original concert grading.

| Observed elapsed seconds | Basalt | Ochre | Cancelled | Hold |
| --- | ---: | ---: | ---: | ---: |
| Clone and prepare | 1.06 | 1.06 | 2.01 | 2.01 |
| Launch to first handoff | 66.98 | 67.30 | 51.36 | 52.49 |
| First independent check | 0.99 | 0.93 | 0.51 | 0.62 |
| Reply to revised offer | — | — | — | 32.67 |
| Finished verification | 2.50 | 2.50 | 2.18 | 2.08 |
| Verification to limits response | — | 38.95 | 53.01 | 42.91 |
| First handoff words | 66 | 54 | 39 | 62 |

The shared project setups took 1.53 and 0.98 seconds. Basalt started
10.54 seconds before Ochre. The hold project started 9.64 seconds before
the cancelled project. Both first handoffs arrived within 77.85 seconds
of the first pottery launch and 61.00 seconds of the first concert launch.
Discovery occurred within these windows. The first policy-specific drafts
were visible after 27.93 and 34.07 seconds. The pottery clone checks ran
concurrently with the first offer checks and took 1.01 and 0.95 seconds.
The hold handoff preceded the reply by 0.84 seconds including grading.
The revision added 43 words and took 0.56 seconds to check independently.

Times include coordination and waits. Worker windows overlap. We cannot
separate active discovery, implementation, review or join waits. No
correction followed a false completion. One simulated reply after a short
pause does not establish useful work throughout a long absence. We measured
neither human time nor token cost. These pairs do not identify a causal
benefit from sstack, the extra review or the written guidance.

## Replay locally

From the repository root with Python 3.11 or later and Git, run

```sh
python3 -IB docs/paper/research/kiln/replay.py
python3 -IB docs/paper/research/kiln/choir/replay.py
```

The first reconstruction uses the delivered board modules, public commands,
saved queue and project tests. The second exercises the local verifier on
the partial and complete concert work. Neither recreates an agent's choice,
private session state, timing or the full hidden evaluation.
