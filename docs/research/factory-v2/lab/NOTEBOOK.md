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
