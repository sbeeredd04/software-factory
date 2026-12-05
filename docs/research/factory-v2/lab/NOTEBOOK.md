# Factory lab notebook

Dated entries, newest last. Each names its evidence. Decisions also go to the factory intent
log (`.factory/intent/log.jsonl`).

## 2026-12-05

- Goal and endpoints written: [GOAL.md](GOAL.md). The `/goal` command is not available in
  this session, so the goal lives here and as a spec entry in the intent log.
- Held-out set frozen before any tuning: `bench/swe-pro/heldout.py`, salt
  `stackbench-heldout-v1:`, 642 V2 tasks, 51 dev, 591 ranked, first 100 held out. Repository
  mix of the 100: teleport 16, openlibrary 13, ansible 12, protonmail 11, future-architect 11,
  qutebrowser 10, flipt 10, navidrome 6, element 5, NodeBB 4, tutao 2.
- Noise floor on HARD-51: the same arm on two runs (hard51-r1, quality3-r1) disagrees on
  26 percent of tasks for baseline and 21 percent for factory, about the between-arm rate.
  Single-trial comparisons cannot separate the stacks; the held-out run uses three trials.
- The factory version under test already has a fast lane: its first call,
  `factory begin <id> --session <s> --ask ...`, returned `lane: fast`,
  `lane_reason: "a specified fix"` on a sampled HARD-51 trial. The ceremony cost must come
  from later steps; forensics will measure where.

### Forensics of quality3-r1 (dev set, one trial per arm)

Tool: `bench/swe-pro/forensics.py`; output: `bench/swe-pro/results/quality3-r1-forensics/`.
Command classes are heuristics on Bash text, checked on a sample of baseline commands.

- In-place grading is invalid for factory. The task verifier resets test files with
  `git checkout HEAD -- <path>` and then applies the gold test patch; it assumes HEAD is the
  base commit. Factory commits its work on `factory/<id>`, so HEAD moves and the patch fails to
  apply ("Failed to apply test patch") in 18 factory trials, 13 of which pass the pristine
  re-grade. That accounts for 13 of factory's 14 in-place versus re-grade disagreements. The
  re-grade stays primary; this is not a factory defect in a real repository.
- Factory's own verify gate almost never passed: of the trials whose verify evidence is
  visible, `bug-repro` failed in 24 (it demands a reproduction for feature tickets too) and the
  project test check failed in 21 and passed in 2 (it runs the whole configured suite, and
  packages that need Docker or network fail in the sandbox regardless of the change).
- 17 factory trials ended parked or reporting a park; the re-grade passed 16 of them. Five
  were escalated to tier high by diff size (over 150 lines), which parks an unattended run.
- 45 of 51 factory trials took the fast lane at `factory begin`; 6 never called the factory CLI.
- Factory did verify more: a test ran after the last edit in 34 of 51 trials, against 24 for
  baseline and 32 for pstack. Median cost per trial: baseline 0.13, factory 0.22, pstack 0.18
  USD; median turns 7, 14 and 8.
- Failure classes among re-grade failures (baseline / factory / pstack): killed 137 1/2/2,
  final edit untested 6/5/4, wrong after a test 8/4/7, parked 0/1/0.

Reading: factory's verification is the right instinct (it tests more), but its gate is
miscalibrated. It fails on conditions the change did not cause, so the agent either spends
turns arguing with it or parks working code. H2 and H3 are supported on the dev set.
