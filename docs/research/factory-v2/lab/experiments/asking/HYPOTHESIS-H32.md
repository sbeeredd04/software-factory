# H32: a model-judged simulated user

Pre-registered 2026-12-11, before any judge call. Follows [RESULTS-H31.md](RESULTS-H31.md).

## Theory

Deciding which requirement a question asks about needs meaning, not keywords: H31 showed keyword
matching tops out near 0.84 recall and 0.79 precision. A small model given each requirement's
`text` (never its answer or keywords) and the agent's message should map asks to requirements about
as well as two independent labellers agree with each other (Jaccard 0.89).

## Experiment (offline; no agent trials)

- Judge: `claude -p` with `claude-haiku-5-5`, run inside the bench container (never on the host),
  one call per message, fixed prompt, JSON output `{"asked": [ids]}`. It counts a requirement when
  the message asks the owner to settle it, as a question or as options to choose from; a rule the
  agent states it will follow, without asking, does not count.
- Data: the 116 labelled messages from H31. Gold: the strict labels (both labellers agree).
- Tuning: at most two prompt revisions, scored on H29 messages only. Then one frozen run on the
  held-out H28 + H30 messages, and a second identical run of all 116 for stability.

## Predictions

| # | Prediction | Falsified if |
|---|---|---|
| 1 | Held-out recall >= 0.90 | below 0.90 |
| 2 | Held-out precision >= 0.90 | below 0.90 |
| 3 | Arm-neutral: recall spread across the four arms <= 0.10 (all 116) | spread > 0.10 |
| 4 | Stable: two runs agree, Jaccard >= 0.95 over (message, requirement) pairs | below 0.95 |
| 5 | Cheap: judge cost per message <= $0.01 | above |

## What follows

All hold: wire the judge into `simuser.py` behind a flag (keyword matcher kept as the default until
an owner decision), then re-run vague asks on a fresh set (vague3). Any fails: report it, and use
the strict labelled messages to re-score H29/H30 offline instead of claiming those results.
