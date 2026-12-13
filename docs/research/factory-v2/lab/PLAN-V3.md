# Factory v3 plan: verification that is enforced, plus building pstack does not do

Date 2026-12-13. Sources: [audit/FACTORY-AUDIT.md](audit/FACTORY-AUDIT.md),
[research/pstack-deep-2026-12.md](research/pstack-deep-2026-12.md), and the experiment results they cite.
Direction (NOTEBOOK 2026-12-13): restarting is acceptable; compete where pstack does not go;
use what makes pstack's verification trusted; escalate after 3 null iterations on one lever.

## Theory

pstack earns trust with four verification rules: evidence comes from running the real artifact, the
author of the code never gives the verdict, a check is trusted only after it is seen to fail, and a
verdict is bound to one exact patch. pstack states these in prose; our lab found pstack runs that
claimed features done from reading code. The factory's possible edge is the same rules enforced by
the kernel, plus what pstack does not do: a locked statement of intent, feature-map regression
checks, parallel lanes, and running feature to deployment with no human.

The audit found that no current factory step beats baseline, most of the skill text is unmeasured, and
the measured harms come from design premises. So v3 is a rebuild of the prompt layer on a trimmed
kernel, not a pruning.

## v3 shape (each part names the evidence or the test that must justify it)

| Part | Kept because | Must still prove |
|---|---|---|
| One small start skill: ask only on product calls no run can settle, in one batch; decide and list the rest | ask-first B (H37, H39); pstack ask rule (24/24 questions hit a real gap in H21) | backlog bench P1 |
| Consequence sweep before coding | H38 (R07 11/11) | backlog interaction tickets |
| Plain Claude Code building | baseline saturates small work (H19b) | none |
| Verification recipe, proved once on the untouched repo | pstack create-verification-skill; H16 | proof-once catches broken commands (H16 run) |
| Check trusted only after failing on a planted break | pstack; our revert-based check does not separate right from wrong patches (audit item 8) | new H41 |
| Fair base for the before/after verdict | 42 of 116 verdicts moved toward the oracle | fair-base experiment |
| Feature-map regression tests on every change | H20 (54/54 vs 2/54, design-inflated) | backlog regressions |
| Fresh verifier; finding counts only when a rerun reproduces it; verdict bound to patch id | pstack | backlog false-done rate |
| Honest status: no size park, no default whole-suite run | audit: measured harm | none |

Dropped until a bench shows value: plan/architecture skills, reviewer, unslop, spike, lessons,
improve, principles stop, tier park, default full suite.

## Order

1. Kernel trims and fair base on a branch (approved), with tests.
2. H41 pre-registration: planted-break check vs revert check on the 116 per-test scenarios (no model).
3. v3 start skill on a branch, under 60 lines.
4. Backlog bench B1 headroom gate (baseline only). If it passes: four arms plus v3.
5. Each lever gets at most 3 iterations without measured gain, then goes to the director.
