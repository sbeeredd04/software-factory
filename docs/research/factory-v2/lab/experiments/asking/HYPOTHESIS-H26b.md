# H26b: does the fixed factory ask as well as the other arms?

Pre-registered 2026-12-11, before any H26b run. Follows H21 (falsified, RESULTS.md) and H26
(`../example-stalls/RESULTS.md`): the fixed build (2771331) no longer stalls on its examples.

## Theory

In H21 the factory's question round went to example mechanics, so it recovered 32 of 53 ask-only (A)
requirements when it asked, against 29/29 to 49/49 for the other arms. With the stalls gone, its
questions should be about the product, and its A share should rise to the other arms' level.

## Run

Vague set, levels L0 and L1, 6 tasks x 2 levels x 3 trials, factory at 2771331 and a same-day baseline
(72 trials). Same harness, model, budget and simulated user as H21.

## Predictions

1. FIX recovers at least 66% of A requirements at L0+L1 (H21 factory 61.8%, baseline 70.6%).
   Falsified below 66%.
2. FIX ask precision is at least 75% (H21 factory 48%). Falsified below 75%.
3. FIX kernel stalls at most 3 of 36.
4. Reported, not predicted: FIX vs same-day baseline on A share, passes and cost per pass. H21's
   pstack and pocock numbers are a different day and are compared descriptively only.

## Not claimed

Even if all three hold, this shows the factory stopped hurting itself on vague asks. It does not show
it beats any arm; H21 found no arm difference with p < 0.05 at this size.
