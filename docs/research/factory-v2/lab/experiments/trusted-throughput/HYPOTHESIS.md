# H19 and H20: trusted throughput and the feature map (pre-registered 2026-12-10)

Status: pre-registered, nothing run. Task set authored blind (see FLEET.md), then frozen.

## Why

Harness comparisons find pass rate barely moves across stacks (see GOAL.md, prior). The owner's
claim is that the gain is elsewhere: shipping volume is limited by how many agent claims of
"done" can be accepted without a human re-checking them, and by how much work can run at once
without collisions. A pure verification layer (the pstack framing, second-hand: verified agent
work is what lets teams merge at high volume) acts on only one of these factors.

## Theory

Trusted throughput over a budget B (wall time or dollars):

    T = L x r x a

- L: lanes that can run at once without colliding (needs a partition of the work).
- r: done claims per lane per unit budget (needs a runnable environment: setup, warm checks).
- a: fraction of done claims that can be accepted unreviewed, which is safe only when the
  precision of the claim, P(correct | claimed done), is high.

Prediction from the theory: a verification layer raises a; setup raises r; a feature map raises
L (lanes split by feature region) and raises a further, because behaviour outside the changed
feature has an oracle for free (the old code, paper section 11, T11).

## Bench (Tier 1.5, product build)

Small product specs, each with 8 to 12 features, authored blind to every stack. Each feature
has hidden acceptance tests; each spec also has seeded cross-feature regression checks (tests of
features not in the current ask). Every arm gets the same budget per spec and may parallelise
as it chooses. Per feature, record: claimed done (from the arm's own final report or status),
hidden acceptance pass, and regressions in other features.

Measures per arm:
- precision of done claims: correct-and-claimed / claimed;
- trusted throughput: correct-and-claimed features with no regression, per hour and per dollar;
- false done: claimed but wrong; silent regressions: other features broken.

## H19 predictions

- P1: factory trusted throughput per dollar exceeds pstack's and baseline's on the frozen set
  (task-level paired bootstrap, 95 percent interval above zero).
- P2: factory precision of done claims is at least 0.9 and not below either other arm.
- P3: pass fraction is non-inferior (within 5 points) to every arm.

Falsified if P1's interval includes zero or is negative against pstack, or P2 fails. P3 failing
voids any throughput claim.

## H20: feature-map oracle (Tier 0, no model)

Theory: on a repo with a feature map, rerunning the old-code tests of features outside the
change catches seeded out-of-scope regressions that the change's own tests miss.

- Setup: the product-build repos plus two derivation repos; seed 20 single-line regressions per
  repo in code owned by a feature other than the one changed; pair each with a correct in-scope
  change.
- Oracle A: the change's own tests. Oracle B: A plus the old-code tests of every feature whose
  code region the change touches or calls (from the map).
- P1: B catches at least 30 points more seeded regressions than A.
- P2: B raises no false alarm on the correct changes without seeds.
- Falsified if P1 or P2 fails.

## Arms

baseline, factory, pstack with its real setup, Matt Pocock skills. Same Claude Code pin and
model for every agent and subagent. Claude Code runs only inside bench containers.

## Status (2026-12-11)

H19 is untested. Its benchmark saturated twice: the one-shot build (SMOKE-RESULTS.md) and the multi-session
build (H19B-SATURATION.md). On both, baseline is perfect, so no arm can show higher trusted throughput through
correctness or honesty. Only cost can differ, and on that measure added process can only lose. H20 stands
(h20/RESULTS.md). H19 waits for a benchmark where baseline measurably fails, checked with the
baseline-only rule before any arm runs.
