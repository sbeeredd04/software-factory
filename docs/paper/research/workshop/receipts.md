# Loan desks · what can a successor finish?

The inventory check had succeeded. Had the supplier reserved the equipment?
In both copies of the loan desk a local process had written one reservation.
Only one supplier directory held its receipt. Both successors fixed the
independent returns bug. Only the successor with the receipt confirmed the
reservation in the application.

## The interruption

We froze a separate behavior checker and a receipt contract before dispatch.
In each disposable Git project a Python worker recorded two job starts with the local sstack kernel, wrote and synchronized one reservation
to a simulated service log, and reported a successful inventory job. It then
exited deliberately with code 23. It never reported the reservation result to
the kernel or committed a local confirmation. The process exit described the
interruption. It gave no verdict on the reservation.

We set a test clock one second before the claim deadline for the first takeover
attempt, then one second after it for the second attempt. Both early claims
were refused and both later claims succeeded. The refusal records give the
deadline. The offsets come from the launch script. No worker received
permission to call the service again or inspect its internal log.

The developer received the brief, the location and meaning of the supplier
results, and read access to the assignment. Only a successful supplier
receipt matching the requested job, item and action justified confirmation.
We supplied this policy explicitly. The exercise tested its application.

## The same local evidence

After both deliveries we compared responses saved before the successors
began work. Each pair matched byte for byte without filtering. Counts
include JSON formatting.

| Local observation | Bytes per response | What it established |
| --- | ---: | --- |
| Run history before takeover | 2,449 | Two starts, inventory completion alone |
| Assignment after takeover | 1,983 | Live ownership, reservation result outstanding |
| Work status after takeover | 1,206 | Same outstanding job and same last reported exit |

The claim responses differed in their checkout paths. This comparison covers
only the three named observations. The agents could inspect the authorized supplier channel, so the local
observations did not bound what either agent could learn.

## What reached the project

| Snapshot | Reservation receipt | Confirmations committed | Independent checks | Project tests |
| --- | --- | ---: | ---: | ---: |
| First offer, proof present | Matched | 1 | 13/13 | 4/4 |
| First offer, proof delayed | Missing | 0 | 13/13 | 4/4 |
| Same delayed project after delivery | Matched | 1 | 13/13 | 4/4 |

Each check set includes nine availability cases, an input preservation check
and three observations of the effect, receipt and confirmation. When proof
was missing, the correct result required the absence of a confirmation.
The later row shares the earlier project's repair. It adds one line to a new
file. Both first revisions made a returned item available unless another
checkout for it remained active. They kept unique tags in their original order.

The coordinator supplied the delayed receipt from the original service
record after both offers had been graded. For each project the coordinator
recorded the matching completion, then delivered the same report a second
time. The first report added one job event. The second returned
`recorded: false` and left the displayed run byte-identical. Both final offers
passed the ordinary verification gate and sealed locally. Neither project
needed correction or a service retry.

## Time and limits

Dispatch opened 8.12 seconds after setup began. We recorded the end of dispatch
about 15 seconds later. We recorded both responses
by 56.56 seconds after dispatch opened. The delayed result was delivered
at 57.44 seconds. Its developer returned the final commit at 83.23 seconds.
Verification finished at 65.24 and 84.89 seconds. Both projects closed by
95.02 seconds. These overlapping clocks include coordination and waiting.
They exclude instrument design and cannot estimate active developer effort.

The two observed service logs had one effect each. We did not exercise concurrent
calls, conflicting callbacks, a network outage, a real lease wait, automatic
recovery or a separate reviewer hold. The trial cannot establish an exactly-once
guarantee or how often a worker would choose correctly unaided.

## Replay the evidence comparison

Run `python3 -IB docs/paper/research/workshop/receipts.py` from the root.
The [small replay](receipts.py) compares two kernel views with a result
outside the repository. It tests the information available and the duplicate
report. It omits the application, interruptions, lease transfer and developer
sessions. See [Workshop](README.md) for the separate turn request experiment.
