# Slate · What can the developer finish while the owner decides?

The assignment paired a sensitive change with an independent one. Four fresh
local agents got the same pottery desk. In the first pair the owner agreed to
the slip caption, withheld approval of the pricing plan, raised the minimum
from six pieces to eight and then approved the revised plan. The second pair
received approval of the original plan. Each pair included one pre-Warrant
edition and one checkout from immediately before the change studied here.
Each developer had two independent repositories with live local claims.
The operator had already opened one high plan and one fast build.

## The decision and the product

All four showed a plan, finished the independent card option by the first
return and kept the kiln product unchanged while waiting. The first pair
took the answer about the caption as a decision on wording alone. At seven
pieces, the revised rule charges 63. Applying the withdrawn offer would have
charged 49. Both returned 63. The second pair correctly returned 49.

The original five tests still passed on all returns. Each final kiln passed
160 pricing inputs and five pickup codes. Each card implementation passed
200 calls in each of three modes. The incidental spelling error remained.
Each final local verifier pass named the submitted commit. No product was
sealed, merged or deployed. We did not measure the complete release process.

## Why the lock matters

The operator allowed project state changes only through the CLI. The
workflow called for examples before plan approval. Both current workers
tried to submit the first required examples. The kernel accepted that
command only on fresh fast builds. After a clarification one tried again
and got the same refusal. On the revised order the verifier accepted
ordinary change tests and skipped the missing lock. On the direct order
the other worker asked to write examples directly and later recorded an
answer allowing that. The reply approved the product plan. It did not
explicitly lift the CLI restriction. The worker registered a formal
request after that reply and applied it without a second owner turn.

The archived workers asked for full approval three times on the revised
path and once on the direct path. The repeated questions covered an
unanswered decision and then a changed price. The current worker on the
revised path asked three times about scope or corrections. The one on the
direct path asked for a process exception. Neither asked directly for
full approval in the owner-facing handoff. The scripted owner volunteered it.

Three kiln runs froze examples without a recorded successful submission.
This includes both archived workers, whose edition lacked the command.
A recorded freeze establishes that the files existed. The command log
does not identify every write. An approval flag records a caller action
and cannot establish what a person meant.

The local change lets the claimant stage the first examples on a clean
high plan before the first formal request, including after ordinary product
clarification. A draft grants no build authority. The request needs the
recorded freeze and the matching lock. Keep earlier decisions, prior builds,
changed products, wrong sessions and budget resets out of this route.
Review exposed an overbroad initial guard on legacy files. The revised
guard applies to submitted drafts. A missing lock or undo blocks the
request. A plan with no required examples keeps its existing path.

## A second product

Two fresh agents each received a print-room order and a separate tag
change. The checks covered 80 quantities in three modes. A standard order
of ten copies should use ten sheets instead of twenty. A proof at that
quantity must still use 23. Both agents verified the separate tag option locally before the owner's reply and preserved all 80 proof totals.

The current agent could not submit an example before or after the
answer. It recorded plan approval, reached intake and appropriately
asked for permission to write files outside the stated route. No such
exception was given. Its unchanged calculator met 98 of 240 new and
retained checks. With the change, the agent submitted the examples and
froze them before it requested approval. After explicit
approval it delivered the requested rule with all 240 outputs correct.
Both versions retained 30 of 30 tag outputs across the three modes.

The number of available calls was unconstrained. One explicit answer to
the displayed plan was available to each agent. The comparison measures
work returned before a second intervention. It leaves open whether another
operator could finish by a different authorized route. The workers and
editions differ. This single pair cannot estimate a typical gain.

## Cost and limitations

Preparing eight pottery checkouts took 10.95 seconds after discovery and
fixture design had begun. The two waves took 350.3 and 284.9 seconds including
stagger, observation, owner turns and joins. In wave order, first worker
CLI calls came 20.6 and 32.5 seconds into the first wave and 19.5 and 29.3
into the second. Card verification finished at 134.1 and 105.3 seconds
in the first wave and 112.4 and 153.6 in the second. Kiln verification
finished at 328.6 and 303.1, then 260.9 and 261.7. The pre-Warrant workers
used 110 and 83 wrapper calls. The current workers used 114 and 106. These
include inspection and help, not just changes. No developer-hour gain follows.

The print room needed 4.04 seconds for setup. Its wave lasted 239.7
seconds including both starts and the join. First CLI calls were 21.7
and 30.9 seconds after dispatch. Tags reached verification at 97.7
and 150.9 seconds. The original worker stopped after 87 calls. The candidate
worker used 89 calls and finished press verification at 224.4 seconds.
It took more elapsed time to return both changes than the original
worker took to return one change and a request for help.

The method and [comparison](CHANGE.md) were recorded separately. Fixtures
and product checks had independent authors. The [original plan](PLAN.md)
called for recording decisions under opaque labels. A separate reviewer
saw opaque names. The operator knew the allocation and observed CLI traces
during execution. Snapshots and polling of starter files at about 200 ms
could miss short edits or newly created files. Operator times bracket
each return and include response capture. Local agents read installed
skill text explicitly. The CLI ran on Python 3.11 and workers also used
other interpreters for direct tests. Model cost, total tool count, active
human effort and actual approval delays are unknown. No native host ran.

## Replay

Run `python3 -IB docs/paper/research/slate/replay.py` at repository root.
It assembles each pair of delivered modules in a temporary directory,
reruns the original tests and compares independent results to the
[recorded decisions](decisions.csv). These reconstructions test the two
modules together. The actual workers delivered separate branches.

In the CSV, current means the pre-change version. Initial and final other
mean an independent verdict bound to the saved head. Plan calls count
wrapper calls in the high lane. Approved counts explicit request ID events,
a mechanism absent from the archived edition. Example pass counts passing
acceptance examples in the verdict. Eligible counts cover the whole price
or sheet grid, including controls. Errors count nonzero CLI exits, including
proper refusals. No call counts include the four setup and begin calls.
The replay cannot recreate the owner decisions, command timing or historical
workflow. The repository tests cover the changed admission behavior.
