# H27 (exploratory): where the factory's extra cost goes

Not pre-registered: a descriptive breakdown to choose the next cost experiment. Data: H28 factory run
(`../asking/raw/h28.jsonl`, 54 trials, `--attended`, deferred principles) and a same-day baseline run
(`../asking/raw/h27-baseline.jsonl`, 54 trials, `--attended`, $3.87). Session transcripts were read locally
and are not committed.

## Baseline this run

L0+L1: 19/36 passes, A 70/102 = 68.6%, $0.135 per pass. L2: 18/18, $0.073 per pass. Factory (H28):
17/36, 66.7%, $0.293; L2 18/18, $0.159.

## Cost by token class (mean per trial, L2)

| | Cache writes | Cache reads | Output | Cost |
|---|---|---|---|---|
| factory | 21,125 | 289,026 | 4,583 | $0.159 |
| baseline | 10,233 | 113,554 | 2,034 | $0.073 |
| extra cost share | 51% | 20% | 30% | $0.086 |

Per-token prices were fitted from all 108 trials (cost = a x cache writes + b x cache reads + c x output);
the fit is exact (largest residual under $0.0001). Output tokens summed from the transcripts (deduplicated
by message id) match the rows exactly (215,616 and 112,224).

## What fills the extra context (mean per trial, all levels)

- Skill text loaded into the conversation: about 7,500 characters (start, loop and references).
- Factory commands, input and output: begin 1,200, freeze 1,900 (example files are written in the same
  command), verify 2,900, seal 500, run 400 characters.
- More git (2,700 vs 1,200 characters) and more shell reading in place of the Read tool.
- 11.7 turns against 8.3; every extra turn re-reads the whole context.

## Reading

Half of the extra cost is writing a larger context once (skill text and factory command output); the rest
is more turns over that larger context and more output. On small tasks this is pure overhead: correctness
is equal at L2 (18/18 both). Candidate cuts, each to be tested on fresh tasks:

1. A tight-spec path that skips the example step and verify's base run when the ask states every case.
2. Shorter skill text on the fast lane (load references only when needed).
3. Terser factory command output (verify's JSON is the largest single item).
