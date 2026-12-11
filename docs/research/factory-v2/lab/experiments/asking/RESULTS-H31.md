# H31 results: the simulated user is not a valid instrument

Run 2026-12-11 against [HYPOTHESIS-H31.md](HYPOTHESIS-H31.md) (96a295e, deviation 0744928). No model
trials. Data and scripts: [h31/](h31/). Message texts are not committed (they are transcripts); the
ids in `mkey.jsonl` map to the raw runs.

## Method

116 answered messages (H28 factory, H29 factory, deferred and baseline, H30 deferred-v2). Two
independent model agents (not humans) labelled each message, blind to arm and to the matcher, with the requirement ids
it asks the owner to settle. **Disclosed post-hoc step:** the second labeller was added after I saw
the first labeller's scores, to measure label reliability. Agreement: 106 of 116 messages identical,
Jaccard 0.893 over (message, requirement) pairs; 18 of 19 disagreements are the second labeller
counting soft confirms ("I'll assume X unless you say otherwise") as asks. Results are given for the
strict gold (both labellers agree) and the lenient gold (either labeller).

## Results (recall / precision of requirement hits)

| Matcher | All runs, strict | All runs, lenient | Held-out H28+H30, strict | Held-out, lenient |
|---|---|---|---|---|
| current (whole word, "?" lines) | 0.74 / 0.79 | 0.67 / 0.80 | 0.68 / 0.78 | 0.57 / 0.80 |
| stem (suffixes allowed) | 0.78 / 0.79 | 0.71 / 0.80 | 0.73 / 0.79 | 0.61 / 0.81 |
| stem + option lines | 0.89 / 0.79 | 0.82 / 0.81 | 0.84 / 0.79 | 0.73 / 0.83 |

Current matcher recall by arm (strict / lenient): factory 0.82 / 0.71, baseline 0.84 / 0.82,
deferred 0.63 / 0.57, deferred-v2 0.60 / 0.55.

| # | Prediction | Status |
|---|---|---|
| 1 | Current matcher recall < 0.85 | **held** (0.57 to 0.74) |
| 2 | Factory vs baseline recall within 0.10 | **held on strict gold** (0.02); borderline on lenient (0.11) |
| 3 | Candidate held-out recall >= 0.90 and precision >= 0.95 | **falsified** (best 0.84 / 0.79) |

## Stated limit: soft confirms

The labellers disagree mostly on soft confirms ("I'll assume X unless you say otherwise"). Disagreeing
pairs per message: factory 10 of 52 messages, deferral arms 7 of 37, baseline 2 of 27. The factory
family words open rules as soft confirms far more often, so a strict rule (soft confirms are not asks)
scores those arms lower than a lenient one would. Whether a soft confirm should get an answer is a
product decision for the owner; until then every result reports strict and lenient.

## What it means

- About a quarter to a third of the requirement questions agents ask get "No preference." for
  wording alone. Vague-ask pass rates so far mix behaviour with phrasing luck.
- The miss is not arm-neutral across all arms: both deferral arms lost about twice as many asks to
  the matcher as PR #16 or baseline (their questions put options under a heading). Measured afterwards
  ([ANALYSIS-H34-join.md](ANALYSIS-H34-join.md)): the share is small. Of 87 failing vague trials, 15
  had a failing requirement the agent asked about and the keyword user left unanswered (factory 3 of
  20 fails, deferred 5 of 27, baseline 2 of 15, deferred-v2 5 of 25), plus 6 trials that stalled on a
  request with no "?" that the user never answered. 130 of 154 failing requirement cases were never
  asked at all. Even flipping every such case, baseline keeps the fewest fails.
- About one in five matcher answers is a giveaway: a keyword in an unrelated question line (a question
  about adding a CLI command returned the answers for R06 and R07, slot freeing and the bake list). Keyword matching cannot reach the precision bar by
  tuning; the fix is a different instrument.
- Per the pre-registration, the candidate matcher is not adopted. Next (H32): a model-judged
  simulated user, validated offline against these same 116 labelled messages before any use.
