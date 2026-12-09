# Proposal: the fast lane freezes an example before the code (H9), and unrunnable examples fail (H8)

Status: both implemented on feat/factory-lab-losses and committed. `factory verify` parked each run at tier high (untracked local setup files and diff size), so both wait for the owner. Neither park was self-approved.

## H8: unrunnable-example-fails (I26)

- A file named `accept-*`, `reject-*`, `accept_*` or `reject_*` that verify cannot run is a `fail` naming the file. Before, it was `skipped`, or, when no example could run, absent from the evidence.
- P1: 3 frozen examples, 2 failed before and all pass after. P2: 0 of 54 frozen files in this repository flagged. Results: [results.json](../experiments/unrunnable-example-fails/results.json).

## H9: fast-lane-examples (I25)

- **Found:** the guard refused example drafts once a run existed, whether or not `examples.lock` existed. After `factory begin`, neither the full lane (phase `plan`) nor the fast lane (phase `build`) could write an example. Frozen now means the lock exists, as SPINE AD-7 says; intake keeps its re-draft rule.
- **Loop skill:** the fast step writes one accept example with a run line, runs it, sees it fail and freezes it, when the ask names behaviour. Ceremony becomes 4 calls with an example.
- P1: 3 frozen examples, 2 failed before and all pass after. P2 (container, model in the loop) is not run yet.

## Owner decisions

1. Approve the two parked runs, or tell me to rescope them.
2. **Ordering rule (new gate change, not built):** refuse a build-phase `factory freeze` once the diff touches a file outside `.factory/`. Without it, an agent can write code first and freeze an example fitted to it.
3. **Freeze-time check (new gate change, not built):** refuse `factory freeze` when an `accept-` or `reject-` file has no runnable command, so the H8 fail is caught where it can still be fixed.
