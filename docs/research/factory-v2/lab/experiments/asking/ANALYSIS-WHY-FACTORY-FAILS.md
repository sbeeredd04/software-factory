# Why the factory fails on vague asks

Date: 2026-12-11. Zero new runs: this reads saved trials only.

Scope: the vague-ask bench (sets `vague` and `vague2`), levels L0 and L1, 11 groups, 584 trials.
It does not explain the SWE-bench Pro losses; for those see the HARD-51 loss analysis and H17.
pstack and the Pocock skills were run only once, on `vague` against the factory as it was before
the H26 stall fix (H21), so the cross-stack rows compare against that old factory.

Reproduce: `python3 why-fails/extract.py bench/results why-fails/rows.jsonl <groups>` (the
groups are listed in `why-fails/README.md`), then `python3 why-fails/tables.py why-fails/rows.jsonl`.
`rows.jsonl` is committed. It holds per-requirement pass/answered flags and a category for each
question round, never the question text.

## The answer

On this bench a trial passes when three things hold, and the factory has been losing on each:

1. **Every "floor" requirement gets asked about.** These are requirements nobody guesses.
2. **Nothing that was stated or discoverable gets broken.**
3. **The change's consequences for existing features are handled.**

Baseline Claude Code already does 2 and 3 well. The factory's own steps took question rounds away
from 1 and in some variants hurt 2 and 3. Nothing in today's factory adds capability on these three
axes. Version B (H37, ask product questions first) removes the harm to 1 but not to 3.

## Finding 1: an unanswered floor requirement fails the trial, every arm

A floor requirement is an ask-only requirement that passes at most 10% of the time when left
unanswered, pooled over all groups (n at least 6). There are 7. A trial with any floor requirement
unanswered passed **3 times in 220**. Answer rate per floor requirement:

| floor requirement | baseline | pstack | Pocock | old factory | PR16 factory | B |
|---|---|---|---|---|---|---|
| bake-cancel R02 | 6/6 | - | - | - | 14/18 | 12/12 |
| bake-deposit R01 | 4/6 | - | - | - | 15/18 | 11/12 |
| bake-deposit R02 | 5/6 | - | - | - | 16/18 | 11/12 |
| bake-dozen R06 | 0/6 | - | - | - | 0/18 | 0/11 |
| lend-due R08 | 0/6 | - | - | - | 0/18 | 0/7 |
| hive-export R05 | 0/18 | 2/6 | 1/6 | 0/6 | - | - |
| hive-mites R03 | 0/18 | 0/6 | 1/6 | 0/6 | - | - |

- Four of the seven are almost never answered by any arm: 7 of 96 cases for the two hive
  requirements, and 0 for bake-dozen R06 and lend-due R08. bake-dozen and lend-due pass 0% at L0
  and L1 in every arm. Those tasks carry no signal about which stack is better.
- On the three floor requirements that can be asked about, B is the best asker measured:
  34 of 36 answered, against baseline's 15 of 18 and PR16's 45 of 54.

## Finding 2: answered and stated requirements are almost never the problem

- **Answered requirements:** an answered requirement failed 13 times in 340, and 12 of the 13 were
  in factory variants.
- **Stated or discoverable requirements:** these failed 0 times in baseline, pstack and Pocock
  (216 trials). Factory variants failed 18 (old 3, fixed 4, PR16 1, defer 5, seeded 5, A and B 0).
- **What those breakages were:** the README already names the API the change should add. In the
  failing trials the factory built a different return type or signature, or missed a stated date
  rule. In other words, the factory's own spec replaced the repo's.

## Finding 3: the factory spent its two question rounds on its own process

The simulated user answers at most two rounds.

| group | rounds | product, matched | process only | trials using both rounds |
|---|---|---|---|---|
| baseline (`vague`) | 18 | 18 | 0 | 1 |
| pstack | 12 | 12 | 0 | 1 |
| Pocock | 25 | 16 | 7 | 9 |
| old factory | 22 | 8 | 12 | 4 |
| PR16 factory (`vague2`) | 129 | 60 | 54 | 20 |
| B (`vague2`) | 36 | 34 | 0 | 0 |

- **Process rounds:** these asked for a decision on proposed principles, or for permission to
  freeze or re-freeze an example. They never released a product answer. Pocock's process rounds
  are its own: confirming the test seams.
- **Why the old factory lost on `vague`:** this is the main reason. The factory got 9 of 68
  ask-only requirements answered, against pstack's 24 of 72 and Pocock's 27 of 72.
- **Where pstack and Pocock gain:** they get answers on three requirements that are guessable
  but risky (ferry-night R07 and R11, ferry-group R03). With all floor requirements answered they
  pass 22 of 26 and 21 of 26, against 15 of 23 for the old factory and 46 of 72 for baseline.

## Finding 4: fixing asking did not fix the pass rate, because of consequence requirements

These are the trials where every floor requirement was answered and some other requirement still
failed:

| group | pass with floor answered | what failed |
|---|---|---|
| baseline (`vague2`) | 21/22 | lend-holds R07 once |
| PR16 factory | 49/65 | lend-holds R07 14 times, other 3 |
| B | 17/23 | bake-cancel R07 6 times |

- **The two requirements:** both are consequences of the new feature on existing behaviour.
  - bake-cancel R07: a cancelled order must also leave the existing bake list.
  - lend-holds R07: no hold may be placed on a title the member already has on loan.
- **What the failing factory trials did:** they read the existing function every time and
  changed the new behaviour and its capacity side effect, but left the existing view or rule
  alone.
- **Strength of the evidence:** treat this as a hypothesis, not a finding. Baseline has only 3
  and 6 trials on these requirements, and on `vague` the factory guesses as well as baseline on
  the same requirement mix (30 against 29.3 expected for the old factory, 55 against 55.8 for the
  fixed one).
- **Pass rates on the two tasks that discriminate in `vague2`:**

  | task | B | baseline |
  |---|---|---|
  | bake-deposit | 11/12 | 4/6 |
  | bake-cancel | 6/12 | 6/6 |

  B wins bake-deposit by asking. It loses bake-cancel on R07.

## Finding 5: measurement checks

- **Simulated user:** the keyword user reads only lines that end in "?". Unmatched lead-in
  rounds, where a "which of these?" line is followed by options without "?", were 9 of 402 in
  total, 3 of them in PR16. In two PR16 runs, hand-reading the 21 unmatched rounds that an
  earlier, narrower regex did not call process found 14 more principles rounds, 5 lead-ins, 1 product question the keywords missed, and
  1 question on something outside the record. The bias is real but small.
- **Diff size:** PR16 and B add fewer lines than baseline on `vague2` (24 to 29 against 33 at L0),
  but not on `vague` (baseline 23, old factory 24). This doesn't explain anything on its own.

## What follows

| lever | evidence | next |
|---|---|---|
| Ask product questions first, no process questions to the user (B) | Finding 3, Finding 1 | adopt for the four-arm `vague3` run |
| Before coding, sweep the existing features that touch the same records and decide each one (a use of the feature map) | Finding 4, hypothesis | H38: top up baseline and B on bake-cancel and lend-holds, then test a sweep |
| Treat the repo's own stated API (README roadmap) as binding in the examples | Finding 2 | fold into H38 |
| Bench: flag floor tasks, score requirements as co-primary, model judge as co-primary | Findings 1 and 5 | pre-register in the `vague3` four-arm hypothesis |
