# Can an acceptance example catch a double credit for cancelled stock?

## Prediction before the replay

A shop has five units. Reservations A and B hold two and one respectively, leaving two
free. Cancelling A must return `cancelled`, restore two free units and leave B active.
A retry of that cancellation returns the same result without releasing stock again.

Each row is a candidate implementation. Each column is an acceptance example to
freeze against the unchanged base before applying either implementation.

| Candidate | First cancellation | First cancellation and retry | Free after retry |
| --- | --- | --- | ---: |
| Credit stock only for an active hold | Pass | Pass | 4 |
| Credit stock on every cancellation | Pass | Fail | 6 |

The base leaves A active. Both examples should fail on the first cancellation
before any implementation is applied. In the candidate that credits twice, even
a repeat check of the return string would pass. The stock count distinguishes the
designs.

## What changed before implementation

Both implementations handle the same state transition. After the first
cancellation, A's record still contains its original quantity. Should the system release those units again? The stated
requirement already settles this question. The missing design decision is
which state authorizes a release.

Let $F$ denote free units and $H$ the sum held by active reservations. With
no sales or deliveries, $F + H = 5$. For an active reservation of $q$ units,
cancellation changes $(F,H)$ to $(F+q,H-q)$ and marks that reservation
cancelled. For an already cancelled reservation the pair stays unchanged.
Both transitions preserve the sum. If a second request instead adds $q$ to
$F$ when the reservation is already inactive, $H$ cannot fall by $q$ again.
The sum rises by exactly $q$. This gives a concrete failure to test before
choosing an implementation.

## Observed verification

The [driver](verify.py) creates a temporary Git project and uses the production
kernel via the [shared CLI helpers](../composition.py). Each design begins
with its own copy of the same base. The ticket wording, old tests, product
code and commands stay fixed. The retry design appends three assertions to the
first example. Each design's example is frozen once and then copied, with the
lock intact, into separate projects for each candidate. Both freezes precede
every candidate edit. The original comparison used ordinary freeze. After the
worker pilot we replayed it with `--before-build`, compared each returned SHA
and lock digest to the actual Git base and lock file, and required identical
output. The early observation checks the checkout before and after the examples
run. It cannot exclude an edit that was undone between observations. The script checks lock equality after each verification.

| Frozen example | Implementation | Existing test | Frozen example on candidate | Kernel verdict | Free + held after retry |
| --- | --- | --- | --- | --- | --- |
| Single | Credit once | Pass | Pass | Pass | 4 + 1 |
| Single | Credit twice | Pass | Pass | Pass | 6 + 1 |
| Retry | Credit once | Pass | Pass | Pass | 4 + 1 |
| Retry | Credit twice | Pass | Fail | Fail | 6 + 1 |

All four [recorded rows](verification.json) match the predictions. The sole
failing check was `.factory/tickets/cancel/examples/accept-cancel.py` with
`duplicate stock credit`. In every cell a separate observer started from fresh
stock, sent both requests and found B still active. Both calls returned
`cancelled` in all four cells. The externally visible count after the second
call exposed the extra two units.

The baseline unit test rejects an oversized hold and a duplicate reservation
identifier. It passed in all four cells. No application lint command was
configured, so the kernel reported lint as skipped. All CLI calls returned
status zero, including the one whose JSON verification verdict was `fail`.
The driver requires a failing example on the unchanged base and checks that
the first failure concerns the missing cancellation. The good candidate then
shows that the locked example can pass without any changes to the test.

For each design, the driver runs the equivalent of these commands in the
temporary project after setup. It writes the acceptance files between
`begin` and `freeze`, and applies a candidate only after cloning the frozen
tree. `verify` runs on each candidate copy.

```sh
factory begin cancel --session fixture --lane fast --ask "Cancel a reservation, restore its units once even on retries, and preserve other reservations."
factory freeze cancel
factory verify cancel --session fixture --timeout 15
```

## Scope and replay

The retry example excludes this particular double credit under sequential
execution. The design reasoning precedes the edits. The kernel rejects a
submitted candidate only after its code exists. The replay does not test
concurrent requests, storage failures, automatic discovery of the right example
by an agent, fewer revisions or developer hours saved. Both candidate changes
and the acceptance designs were supplied as fixtures.

From the repository root with Python 3.11 or later and Git, run the following
command to reproduce all four rows. No model, account, network or deployment is
required. The [tests](../../../../tests/test_design_flow_verify.py) also check
the observations independently of the verifier.

```sh
d=docs/paper/research/design_flow
python3 -B "$d/verify.py" | cmp - "$d/verification.json"
```
