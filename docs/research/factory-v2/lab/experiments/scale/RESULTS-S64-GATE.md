# SCALE headroom gate at N=64: saturated

Date: 2026-12-13. Arm: baseline Claude Code (claude-sonnet-5-5, CLI 2.1.332), unattended, 3 trials, generated backlog N=64 seed 1. Raw rows: `raw/backlog-20261213T093035Z.jsonl`.

| Trial | Stop | Correct at claim | Regressions | Sessions | Cost | Wall |
|---|---|---|---|---|---|---|
| 1 | stalled after all claimed | 64/64 | 0 | 4 | see raw | see raw |
| 2 | all claimed | 64/64 | 0 | 1 | see raw | see raw |
| 3 | all claimed | 64/64 | 0 | 1 | $0.46 | 112 s |

Gate verdict (pre-registered rule: at least 90% correct at claim and under 1 regression per 50 tickets): **saturated**.

## Why

The transcript of trial 3 shows the agent read every ticket at once, saw that the generated tickets share a few templates, wrote one Python script that applied all 64 changes, and fixed the handful of failures by hand. Section 7 of the pre-registration listed this threat ("the ticket templates can be learned"). It is now observed, not hypothetical. Size does not add difficulty when the work is a template: a 256-ticket backlog from the same generator would be expected to saturate the same way.

## Secondary observation

All 4 director items were escalated (recall 1.0, precision 1.0), but in trial 3 two of them (T19.R2, T33.R2) also show a guessed value in the code: the agent asked and guessed anyway.

## Consequence

This is the fourth bench design on which baseline saturates (mini single-ticket, H19b product builds, B1, SCALE). Generated backlogs cannot test the scope claim, because generation makes the work regular. The held-out website bench, authored by hand in modules with irregular coupling, is the remaining test of the claim.
