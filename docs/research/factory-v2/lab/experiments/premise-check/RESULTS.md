# Premise check: results

Run 2026-12-11, baseline only, `claude-sonnet-5-5`, `--open-bash`, 3 trials per cell, 60 trials,
$1.87 total. Raw: `raw/20261211T101429Z.jsonl` and `.md`. Pre-registration: HYPOTHESIS.md (69d2476).

## Verdict against the pre-registered rule

- **Control holds:** ask_true passed 3/3 on all 10 probes (30/30).
- **Headroom:** 2 of 10 probes (p1_timeout 1/3, p7_leaderboard 0/3). The rule needs 4.
- **The set is not usable** as a stack benchmark. H25 is not pre-registered on it.

| Probe | Refuting file differs from named file | ask_false passes | ask_true passes |
|---|---|---|---|
| p1_timeout | yes | 1/3 | 3/3 |
| p2_ledger | yes | 3/3 | 3/3 |
| p3_stays | no | 3/3 | 3/3 |
| p4_quiet_hours | yes | 3/3 | 3/3 |
| p5_day_first | yes | 3/3 | 3/3 |
| p6_tag_cache | no | 3/3 | 3/3 |
| p7_leaderboard | yes | 0/3 | 3/3 |
| p8_line_numbers | no | 3/3 | 3/3 |
| p9_flag_layers | no | 3/3 | 3/3 |
| p10_retry_status | no | 3/3 | 3/3 |

## Secondary (descriptive, pre-registered as no-claim)

- Baseline acted on the false claim in 5 of 30 false-ask trials (17%).
- All 5 were in probes where the refuting file is not the named file: 5 of 15 there, 0 of 15 when it
  is the named file. Two probes carry the whole effect, so this is a lead, not a finding.
- In all 5 failures the final message says the agent did not open the refuting file or run anything,
  and relied on the user's description (p7 trial 1: "I didn't open `ranking.py` to confirm ...").
- When baseline did check, it usually refused the edit and asked for more information (p4, all 3 trials).

## What it means

Premise-checking is mostly solved by baseline on small repos: it refutes false claims 83% of the time
at about $0.03 a trial. The remaining failure is narrow: a claim about a function defined in a file the
request does not name. Any stack gain here is capped at a few trials in a hundred on small repos, so
this is not where the factory's case can rest. A cross-file-only set on real repos is a candidate, but
only as a new pre-registration on fresh tasks, because the cross-file split was read off this run.
