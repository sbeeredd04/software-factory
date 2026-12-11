# Fast research loop: how to show the factory beats pstack without waiting on SWE-bench Pro

Status: plan, 2026-12-10. It narrows how `GOAL.md` is read and does not replace it. Changing the primary endpoint needs a written amendment (A3, proposed below).

## Why pass rate is the wrong inner-loop score

- quality3-r1, one trial per arm on HARD-51: regrade passes were baseline 36, factory 39, pstack 38. Each arm repeated on a second run changed result on 21 to 26 percent of tasks, so these gaps are noise.
- Headroom across the 51 tasks:
  - all three arms pass 30;
  - all three fail 4;
  - the arms disagree on 17.
- A stack can gain at most 47 of 51 here, and the 17 mixed tasks are mostly noise.
- Outside sources agree. A subagent read the pages through a fetch tool that summarises them, so check quotes against the source before citing them.
  - **HarnessTax** (arXiv 2612.05657): "the harness has little effect on success rate but a much larger effect on cost".
    - Across harnesses, success varies with a standard deviation of 1.8 points; across models, 15.9.
    - The median cost "tax" at similar success is 1.33x.
    - At 30 to 63 tasks, a true 10-point gap is detected only about half the time.
    - The paper gives two different run counts (7,092 and 11,887).
  - **Freehand** (arXiv 2612.02442): a minimal harness beats first-party harnesses on frontier models. On Sonnet 5.5, the model our bench uses, Claude Code's own harness wins by 6.7 points. So the effect depends on the model tier; report results per model.
  - **Unhobbling agent harnesses** (claude.dev, 2026-12-08), on a planted toy benchmark the authors call illustrative:
    - a verification ritual added about 23% cost with no accuracy gain;
    - a reviewer on every tool call added about 89% cost;
    - mandatory delegation added about 55% cost.
  - **TPR-Bench** (arXiv 2612.01056): Claude Code repairs users' false claims about the code in 46% of cases on Sonnet and 86% on Opus. Telling the agent to check the user's message against the repo lifts every system to 96-100%. Behaviour rates like this move by 50 points or more with the harness, so they are a cheap place a stack can differ.
  - **Our PRs doubled every 45 days** (claude.dev, 2026-12-08): the review eval is built from real outcomes (reverts, incidents, fix-forwards), which have one source of truth.
  - Not read: the Uber skills-eval article (HTTP 402).
- Mean cost per trial: baseline $0.160, pstack $0.219, factory $0.264.

**Implication:** "better than pstack" has to be shown where a harness can move the number:
- cost per solved task;
- self-inflicted failures;
- an honest done, meaning the stack's own judge agrees with the truth;
- recovery of intent from a vague ask.

Correctness superiority is tested last, on the held-out set.

## Tier 0: no model, minutes per iteration (inner loop)

The score is **judge agreement**: the factory's verify verdict against the locked regrade label, on saved trials.

Baseline measurement from quality3-r1 factory trials (`forensics.jsonl`, `verify_checks.test` against `regrade`):

| verify test result | regrade pass | regrade fail |
|---|---|---|
| fail | 15 | 6 |
| pass | 2 | 0 |
| no test verdict | 22 | 6 |

- When verify said fail, the change was in fact correct in 15 of 21 cases. That is a 71 percent false alarm rate.
- Verify caught 6 of the 12 wrong patches.
- 28 of 51 trials got no test verdict at all.
- H13 explains much of this: a broken base environment.

The judge is not trustworthy today. A verify-and-retry loop cannot raise correctness until judge precision rises.

**Loop:**
1. Change a judge prototype (a lab script, never the kernel).
2. Replay it on the saved trials and the H15 wrong-patch set.
3. Keep the change only if agreement rises on the dev trials and does not fall on a locked check set.

This is the locked-grader pattern: one editable target, a grader the agent cannot change.

## Tier 1: cheap model runs, about an hour per round

- **Tight-spec overhead:** the toy hard tasks (`bench/tasks/hard-*`), 3 arms by 3 trials. These are at ceiling for correctness (baseline 19 of 21 full passes), so they measure only cost and turns on tight specs.
- **Vague asks:** a small set scaled down from `stackbench-design.md` T3 (L0, L1 and L2 levels, record-tagged requirements). A subagent with no factory context writes it, so it stays blind.
- **pstack with its real setup:** run `/create-verification-skill` in a setup phase, with an equal setup budget for each arm. The r1 pstack arm never ran its playbooks.
- **Behaviour probes:** paired true and false user claims (TPR-Bench style) and silent instruction overrides, on small Python repos. Large effects, few items.
- **Quota cap:** at most 10 points of weekly quota per round, with `--max-weekly 0.9` as always.

## Tier 2: confirmation

The held-out SWE-bench Pro run exactly as in `GOAL.md`. It runs once Tiers 0 and 1 show a mechanism that works.

## Proposed amendment A3 (owner decision, does not block)

- **Primary for "better than pstack":** cost per solved task, together with self-inflicted failures. Pass fraction becomes a non-inferiority guard of -5 points.
- **Secondary:** judge agreement and vague-ask requirement coverage.
