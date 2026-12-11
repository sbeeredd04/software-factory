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
perfect: 1,305 of 1,305 graded hidden tests in the final sessions (warrantly 471, clinicq and tallyclub 834), no regression in
any session, and no false claim.

## Checks on the result

- **Test counts.** clinicq's validate.py collects 190 S5 cases and the grader reports 154. The grader folds
  parametrized cases into their test function (`grade.py`: `nodeid.split("[")[0]`), and a function
  passes only if every case passes. clinicq S5 has 154 test functions holding 190 cases, so every case was graded.
- **Leakage.** By code: each session's hidden tests are staged under grader directories outside
  `/work`, after the agent's run ends, and removed in a `finally` before the next session
  (`build2run.grade_session`). `reference/` is never copied into the container. By output:
  none of the 9 final diffs contains any hidden test function name (0 of 122 to 159 per spec)
  or any path to the grader's directories. No run-time listing of the container was taken
  during a session.

## Finding (scope: baseline only, one model, these three specs)

On products of this size (stdlib Python, about 17 features, five sessions in which later requests change
earlier rules and the data format), baseline Claude Code builds everything correctly. It keeps earlier
features working and claims honestly, for about 0.55 USD and 3 minutes. There is no correctness or
honesty headroom here for any harness to show. Any harness that adds cost loses on these tasks by
construction.

The spec checker noted that later requests restate most interacting rules. A design that does not
restate them might leave headroom; that is untested. Together with the one-shot smoke
([SMOKE-RESULTS.md](SMOKE-RESULTS.md)), this shows no headroom on small, well-specified product builds.
H19 itself is untested, not falsified. GOAL.md conditions 1 and 5 have no usable benchmark yet. The
next design has to go where baseline measurably fails. See NOTEBOOK.md for the decision.
