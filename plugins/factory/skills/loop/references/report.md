# Report

Goal: the developer knows in under a minute what happened and what is next.

## 1. Gather the evidence

- `factory run show <id>`: phase, tier, attempts, question, and history.
- The last `verdict` event's evidence.
- The pull request url and its checks from integrate.

## 2. Write the report

Four short sections, in this order, plain words:

- **Done**: what changed, in one to three lines, with the pull request link.
- **Next**: the one thing that should happen next, and who does it (for example "review
  and merge the pull request", or "answer the question below").
- **Blocked**: what is blocked and why, or "nothing".
- **Evidence**: the verdict and the checks that ran, the tier and its reasons, attempts
  used of the budget, and the intent version the run read.

For a parked run, put the question under Blocked in the shape from `escalate.md`.
Keep it short. Do not repeat the plan.

## 3. Close the run

- Phase `report`: after writing the report,
  `factory run advance <id> done --session <session> --detail "<pr url>"`.
- Phase `done`, `closed` or `parked`: nothing to advance.
- Then `factory run release <id> --session <session>`. A `not_claimed` refusal here is
  fine; the claim is already gone.
