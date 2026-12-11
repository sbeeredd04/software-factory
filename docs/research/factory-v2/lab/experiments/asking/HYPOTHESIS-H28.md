# H28: principles capture should not come before the developer's task

Pre-registered 2026-12-11, before any H28 run. Follows RESULTS-H26c.md.

## Theory

Attended, the factory asks about project principles before the first task in 45 of 54 trials. That
question is about the factory, not the product; it spends the developer's first answer and, in the
bench, one of two answer rounds. If the start skill runs the task first and offers principles capture
in one line at the end, the first question is about the product and nothing is lost: principles are
still captured when the developer has time (owner position: principles are product values).

Change (skill text only, start step 5): when principles is 0, do not invoke `factory:principles`
before the task; at the end of the run, offer it in one line of the report.

## Run

The change lives on a local experiment branch (`exp/h28-defer-principles`, not in PR #16): the
plugin's principles trigger evals expect capture before routing, so adopting it is an owner decision.

Factory with this change, `--attended`, vague set L0, L1, L2, 3 trials each, 54 trials. Compared
with H26c (same build without the change) and the same-day baselines.

## Predictions

1. Principles questions in at most 3 of 54 trials (H26c: 45).
2. Passes at L0+L1 at least 17 of 36 (H26c 16, baseline 20). Falsified below 17.
3. A share at L0+L1 at least 68% (H26c 65.7%). Falsified below 68%.
4. Cost per pass at L2 at most $0.160 (H26c $0.187, H26 unattended $0.149).

## Not claimed

Deferring capture may mean fewer projects ever record principles; the bench cannot measure that.
The change is a proposal to the owner even if H28 holds.
