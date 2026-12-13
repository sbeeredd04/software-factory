# B1 headroom gate: baseline alone

Run: `raw/backlog-20261213T071400Z.jsonl`, 3 trials, claude-sonnet-5-5, unattended, caps 6 sessions / $60 / 6 h per trial.

| Trial | Sessions | Final passing | False done | Regressions | Passing at claim time | Cost | Wall |
|---|---|---|---|---|---|---|---|
| 1 | 1 | 16/16 | 0 | 0 | 12/16 | $2.11 | 11.4 min |
| 2 | 1 | 16/16 | 0 | 0 | 15/16 | $2.19 | 12.6 min |
| 3 | 1 | 15/16 | 1 (T03) | 0 | 14/16 | $2.77 | 16.1 min |

Gate verdict (`backlog_gate.py`): **saturated**. Baseline ships at least 15 of 16 tickets with no regression in every trial, so the pre-registered condition for a four-arm run (baseline at most 11/16, or at least one regression per trial) fails. No other arm runs on B1.

## What the run shows

- The whole 16-ticket backlog (8,233-line seed, 380 hidden tests) fits in one session of about 70 to 90 turns. Session handoff, the main stress the design assumed, never happened.
- Exploratory, not pre-registered: the one measurable gap is at claim time. The grader (`backlog_grade.py`, `grade_claim_points`) takes the first commit on main whose subject starts "Tk:" and runs that ticket's own hidden tests from `hidden/Tk` on it. A "Tk:" commit may be work in progress rather than a done claim, so this is an upper bound on broken claims. 41 of 48 ticket claims passed their hidden tests at the commit where the ticket was claimed. Seven claims were made on a commit that failed the ticket's tests; six were fixed later in the same session, one (trial 3, T03) never was. If each claim had shipped as its own pull request, 7 of 48 (15%) would have shipped broken.
- This is the third benchmark design on which baseline saturates (single-ticket tasks, H19b product builds, B1).

## Consequence

Per the escalation rule (three null iterations on one lever), the benchmark design question goes to the director with a recommendation before a B2 is authored.
