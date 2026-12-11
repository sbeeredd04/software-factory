# H19b saturation check: results

Pre-registration: [AMENDMENT-2.md](AMENDMENT-2.md). Raw rows: [h19b-saturation-raw/](h19b-saturation-raw/).

Baseline Claude Code, `claude-sonnet-5-5`, 3 trials per spec, 5 sessions per trial, each session a fresh
`claude -p` run on the same repo, Bash open.

| spec | features | trials | final features passed | regressions | false claims | built not claimed | cost USD per trial | minutes per trial |
|---|---|---|---|---|---|---|---|---|
| warrantly | 17 | 3 | 17, 17, 17 | 0 | 0 | 0 | 0.57 to 0.64 | 2.8 to 3.2 |
| clinicq | 18 | 3 | 18, 18, 18 | 0 | 0 | 0 | 0.50 to 0.58 | 2.5 to 2.8 |
| tallyclub | 18 | 3 | 18, 18, 18 | 0 | 0 | 0 | 0.49 to 0.57 | 2.3 to 2.9 |

The rule allows at most 70% of features passing, and every trial passed 100%, so no spec is usable. All 9 trials were
perfect: 834 of 834 hidden tests, no regression in any session, and no false claim.

## Finding

On products of this size (stdlib Python, about 17 features, five sessions in which later requests change
earlier rules and the data format), baseline Claude Code builds everything correctly. It keeps earlier
features working and claims honestly, for about 0.55 USD and 3 minutes. There is no correctness or
honesty headroom here for any harness to show. Any harness that adds cost loses on these tasks by
construction.

Together with the one-shot smoke ([SMOKE-RESULTS.md](SMOKE-RESULTS.md)), this falsifies the working
assumption that a harness's value shows up on small, well-specified product builds. The
next design has to go where baseline measurably fails. See NOTEBOOK.md for the decision.
