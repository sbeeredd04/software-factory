# H31: is the simulated user a valid instrument?

Pre-registered 2026-12-11, before any labelling or matcher change.

## Why

Every asking experiment (H21, H28, H29, H30) scores questions with `bench/mini/runner/simuser.py`.
[ANALYSIS-H31-prep.md](ANALYSIS-H31-prep.md) found that it answers only lines containing "?" and
matches keywords as whole words. Six real factory questions about the refund rule or deposit rate got
"No preference." for wording alone. If the instrument misses real gaps, pass rates on vague asks
measure phrasing luck, and the asking conclusions so far are weaker than written.

## Theory

A question that names a hidden requirement's subject, in any wording or as a numbered option under a
question line, should get that requirement's answer. Whole-word keyword search on "?" lines alone
misses a large share of those.

## Experiment (no model trials)

1. Collect every question block (a "?" line plus the option lines directly under it) from the final
   messages of H28, H29 and H30, all arms, L0 and L1.
2. An independent agent, blind to the matcher's output and to which arm wrote each block, labels
   each block with the hidden requirement ids it asks about (or none), from the task's `record.toml`.
3. Score the current matcher against those labels: recall and precision per requirement hit.
4. Write a candidate matcher (word stems, option lines under a question count), tuned on H29 only.
   Score it on H28 and H30 as the held-out half.

## Predictions

| # | Prediction | Falsified if |
|---|---|---|
| 1 | The current matcher misses real gaps | recall >= 0.85 on all labelled blocks |
| 2 | The miss is arm-neutral | factory and baseline recall differ by more than 0.10 |
| 3 | A candidate matcher fixes it without guessing | held-out recall < 0.90 or precision < 0.95 |

## What follows

- 1 holds and 3 holds: adopt the candidate matcher as a bench change, then re-run vague asks on a
  fresh set (vague3) before any further asking claim.
- 1 falsified: the instrument is fine; the factory's vague-ask gap is behaviour, and H32 targets
  round-1 principle curation and build defaults (lend-holds).
- 2 falsified: past arm comparisons on vague asks are biased and must be re-scored or re-run.

## Deviation, recorded before labelling (2026-12-11)

The unit of labelling changes from question blocks to whole answered messages (116 messages: H28
factory, H29 all three arms, H30). The extraction showed that block boundaries cut options off from
their question (8 blocks split by a blank line, 80 option lines with their own "?"), so block labels
would score the splitter, not the matcher. Per message: gold = the requirement ids the message asks
the user to decide; recall = gold ids the matcher answered / gold ids; precision = matcher ids in
gold / matcher ids. H28 has no baseline arm, so prediction 2 rests on H29 only. The labeller sees
each task's `record.toml`, which also lists the matcher's keywords; it is told to judge by meaning.
