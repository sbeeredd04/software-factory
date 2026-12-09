# H9: the fast lane writes and freezes an accept example before the code

Written and committed before the change and before any run. Owner decision: intent I25 (2026-12-08). Evidence: [loss-analysis](../loss-analysis/README.md), [example-languages proposal](../../proposals/example-languages.md).

## Observation (measured)

- All 3 factory-caused wins in hard51 came from frozen spec examples. hard51 wrote examples in 37 of 47 trials. The current flow (quality3-r1, lab2-brief) wrote 0 in 61 trials, because the fast lane skips intake and the loop's fast step never mentions examples.
- **The guard blocks drafting examples once a run exists.** `protect._ticket_frozen` treats a ticket's `examples/` as frozen whenever its run is past `intake`, whether or not `examples.lock` exists. Probe on a scratch project (2026-12-09): after `factory begin --lane full` (phase `plan`) and after a fast-lane `factory begin` (phase `build`), `protect.protected_block` refuses `.factory/tickets/t/examples/accept-x.sh` with "Examples for ticket t are frozen", although nothing was frozen. So the full lane's own step "write the examples, then freeze" is refused by the hook, and a fast-lane agent cannot write an example even if told to.
- SPINE AD-7 and the guard section protect *frozen* examples: `factory freeze` writes `examples.lock`, and the guard denies changes to frozen examples. The kernel is stricter than SPINE here.

## Theory

An example frozen before the code is a spec the code cannot bend: the lock stops the agent from editing it to pass (the Dq2jKc4 failure in H7). A change test is written alongside the code and can be fitted to it. The fast lane is where tight-spec asks go, so it is where the cheapest independent check is missing.

## Change under test

1. `protect._ticket_frozen`: a ticket's examples are frozen when `examples.lock` exists, and not while its run is in `intake` (re-intake, as today). Drafts with no lock stay writable in any phase.
2. Loop skill, fast step: when the ask names behaviour, write one `accept-` example with a run line, plus a `reject-` example or `NO_REJECT.md`; run it and see it fail; `factory freeze <id>`; only then edit code. When the ask names no behaviour (rename, docs, refactor), say so and skip.

Not in this change, a separate owner item: refusing a build-phase freeze once the diff touches files outside `.factory/`, so the example is provably written before the code.

## Predictions and falsifiers

- **P1 (deterministic, kernel tests, frozen examples of this ticket).**
  - With a run in `build` (fast lane) and no lock, writing `examples/accept-x.sh` is not blocked; after `factory freeze`, it is blocked.
  - With a run in `plan` (full lane) and no lock, writing an example is not blocked.
  - A frozen ticket whose run is past intake still blocks writes and deletes of its examples and its lock.
  - *Falsified if* any of these frozen examples fails on the finished kernel.
- **P2 (container, model in the loop, 3 trials, tuning set).** In at least 2 of 3 fast-lane factory trials on a behaviour ask, `examples.lock` exists before the first edit outside `.factory/`, and verify's evidence holds an executed frozen-example item. *Falsified if* this holds in at most 1 of 3.
- **Cost, reported not hidden.** Count added tool calls and wall time against the same trials' first code edit; the owner's goal is that a tight spec wastes no time.

## Known limits

- An example written by the implementing agent shares its reading of the ask (ansible WCNarye). This change makes the check exist and fixes it in time; it does not make it independent.
- Without the ordering rule, an agent can still write code first and freeze an example fitted to it.
