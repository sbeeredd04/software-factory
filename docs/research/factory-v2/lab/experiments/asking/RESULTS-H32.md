# H32 results: a model-judged simulated user

Run 2026-12-11 against [HYPOTHESIS-H32.md](HYPOTHESIS-H32.md) (809e995). Judge: `claude -p` with
claude-haiku-5-5 inside the bench image, one call per message. Gold: H31 strict labels (both
labellers agree). Files: [h32/](h32/).

Tuning on H29 (81 messages): prompt v1 had recall 1.00, precision 0.85; most false hits were
principle-curation prompts. Prompt v2 excludes those and merely reported mismatches: recall 0.98,
precision 0.93. v2 was frozen before the held-out run.

| # | Prediction | Result | Status |
|---|---|---|---|
| 1 | Held-out (H28 + H30, 35 messages) recall >= 0.90 | 0.903 | held, at the bar |
| 2 | Held-out precision >= 0.90 | 0.778 | **falsified** |
| 3 | Recall spread across arms <= 0.10 | 0.07 (run A), 0.05 (run B) | held |
| 4 | Two runs agree, Jaccard >= 0.95 | 0.841 (93 of 116 identical) | **falsified** |
| 5 | Cost per message <= $0.01 | about $0.001 | held |

All 116 messages, run A / run B: recall 0.95 / 0.97, precision 0.87 / 0.89. Against the lenient gold
(either labeller), held-out recall is 0.79 and precision 0.82.

Compared with the keyword matcher on the same data (H31): recall 0.57 to 0.74, precision about 0.80.

## Reading

- The judge closes most of the recall gap and treats the arms evenly; the keyword matcher did not.
- It is not stable enough to use as is: one pair in six differs between identical runs, and on the
  held-out messages it over-reads asks (most false hits name a neighbouring rule, such as R07 or R10,
  near a real question). Per the pre-registration it is not wired into the bench.
- Next (H33): reduce variance by majority vote of three judge calls per message, scored the same way.
  The H29/H30 asking conclusions stay provisional until an instrument passes.
