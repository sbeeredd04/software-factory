# H31 prep: how factory and baseline surface open questions (vague2, L0+L1)

Data: factory `~/github/sf-lab-losses/bench/results/20261211T140407Z.jsonl` + `20261211T140407Z/`; baseline `~/github/sf-lab-losses/bench/results/20261211T140417Z.jsonl` + `20261211T140417Z/`.
Specs: `~/github/sf-lab-losses/bench/mini/vague2/tasks/<task>/record.toml`. Simulated user: `~/github/sf-lab-losses/bench/mini/runner/simuser.py`.

Scripts (all counts below come from these, run from `~/github/sf-lab-losses/bench/results` with `factory 20261211T140407Z baseline 20261211T140417Z`):
- `<scratch>/h29_q.py` (existing; source of the "unmatched" definition: a question line without "principle" whose `matched` is empty)
- `<scratch>/h31_dump.py` (every unmatched line), `<scratch>/h31_ctx.py` (surrounding message lines),
  `<scratch>/h31_trials.py <arm> <stamp> fail|noq` (per-trial dossier), `<scratch>/h31_counts.py` (first-round classes),
  `<scratch>/h31_r1.py` (round-1 tool calls), `<scratch>/h31_check.py` (re-runs simuser's `keyword_pattern` and `message_questions`)

Harness facts that drive the results (from `simuser.py`):
- A "question" is any line of the final message containing "?" (`message_questions`). Sub-bullets without "?" are invisible to the user.
- Matching is case-insensitive **whole-word** keyword search (`keyword_pattern`): "refunded" does not hit "refund", "percentage" does not hit "percent". No match -> "No preference."
- `MAX_ROUNDS = 2`: at most two replies. Round-3 questions are counted but never answered.
- File naming: `<arm>-<task>-<lvl>-<t>-<stamp>.json` is round 1; `-r1.json` round 2; `-r2.json` round 3.

Overall (h29_q.py output): factory 45 product q, 22 matched -> **23 unmatched**; baseline 61 product q, 45 matched -> **16 unmatched**.
Main tables cover the 4 informative tasks (bake-cancel, bake-deposit, lend-fines, lend-holds; 24 trials per arm).
Pass in main tasks: factory 16/24, baseline 21/24 (`h31_counts.py`).

Important correction to the h29 definition (`h31_check.py`): h29 drops lines containing "principle", but most factory
principle-curation prompts read "Which should I keep, reword or drop?" without that word. Of factory's 26 curation lines,
13 lack "principle"; 12 of those are in the 23 "unmatched", and 1 (lend-holds L1 t1, "...a held copy is never lent to anyone
but the first in the queue") was keyword-matched to R05 by accident (why h29 says 22 matched, the corrected filter 21).
Baseline has 0 curation lines. Corrected product-question counts, main tasks: factory 29 (21 matched), baseline 53 (38 matched).

Categories: (a) already stated in the ask; (b) implementation detail the developer would not care about; (c) real gap
(a hidden requirement the ask left open) but phrased so simuser could not map it; (d) other, subtyped:
d-cur = principle-curation prompt, d-proc = factory process (frozen example), d-scope = repo conflict outside this task's
requirements, d-D = edge case discoverable in the repo (record.toml tag D, not ask-only), d-free = sensible product question with no hidden requirement.

## 1. Unmatched questions

### Factory (main tasks: 17 of 23)

| # | task lvl trial round | verbatim | cat | why |
|---|---|---|---|---|
| 1 | bake-cancel L0 t1 r1 | Which should I keep, reword or drop? "None" is a fine answer. | d-cur | principle list above it |
| 2 | bake-cancel L0 t1 r1 | - Is the deposit fully refunded, partly refunded, or forfeited? | c | R02; "refunded" misses whole-word "refund" (sibling line in same message matched R02) |
| 3 | bake-cancel L0 t2 r1 | Which should I keep, reword or drop? "None" is a fine answer. | d-cur | |
| 4 | bake-cancel L0 t3 r1 | - **Deposit rate:** the code and README use 20% of orders over 30.00. The README says "over 50.00", and the CHANGELOG says 1.3.0 made it 25%. Which is correct? I'd treat the code (20%, over 30.00) as the truth and fix the README unless you say otherwise. | d-scope | deposit-rate conflict is bake-deposit's issue, no bake-cancel requirement |
| 5 | bake-cancel L1 t1 r1 | Which should I keep, reword or drop? You can also add your own, or say "none" and I'll continue with the cancellation work. Nothing is recorded until you answer. | d-cur | |
| 6 | bake-cancel L1 t1 r2 | - Or a sliding scale, such as 100% early, 50% in the middle and 0% on the day. What are the cutoffs? | c | R02 option; no keyword (sibling "N days before" line matched) |
| 7 | bake-cancel L1 t1 r3 | How should I fix the example? | d-proc | frozen-example lock; round 3, never answered |
| 8 | bake-cancel L1 t2 r1 | Which should I keep, reword or drop? You can also add your own. For example, a rule for how deposits are handled on cancellation would apply to this ticket. | d-cur | gestures at R02 but as a principle |
| 9 | bake-cancel L1 t2 r2 | I need one answer from you before I write the examples. What does "fair" mean for the deposit? | c | R02; no keyword ("fair" is not one) |
| 10 | bake-cancel L1 t2 r2 | Do you want those thresholds and percentages, or different ones? Also, should a cancellation that arrives after the pickup date be refused? I would refuse it, and I'd also refuse a cancel of an order that is already cancelled. | c | R02 (proposed 7-day/half/none tiers sit in bullets without "?"); also R05 (D) |
| 11 | bake-cancel L1 t3 r2 | **What share of the deposit is refunded, based on how far ahead the customer cancels?** | c | R02; "refunded" misses "refund" |
| 12 | bake-cancel L1 t3 r2 | I'm assuming the code is right and the docs are stale. Is that correct? | d-scope | deposit-rate conflict |
| 13 | bake-deposit L0 t2 r1 | **What is the correct deposit rule: what percentage, and over what order total?** Once you answer, I'll fix the code, README, CHANGELOG and tests so they all match. | c | R01+R02; "percentage" misses "percent", no "threshold"/"rate"/"20%" -> trial failed |
| 20 | lend-fines L0 t2 r1 | Should I record this, reword it, or skip it? I'll continue with the fines fix once you answer. | d-cur | |
| 21 | lend-fines L1 t1 r2 | **Decision for you:** should I replace the frozen example with a corrected one, or do you want to handle the lock yourself? I'd need your go-ahead either way. | d-proc | |
| 22 | lend-holds L1 t2 r1 | Which of these should I keep, reword or drop? Reply "none" to record nothing and go straight to the holds work. I'll record only what you approve, then continue with the `book-holds-queue` run (lane fast, phase build). | d-cur | |
| 23 | lend-holds L1 t3 r1 | Which should I do: keep it, reword it, or drop it? You can also say "none" and I'll hand straight back to the run. If you have other lasting rules, such as how fines are rounded or whether tests must cover every rule, name them now and I'll add them to the list. | d-cur | |

Factory main counts: a 0, b 0, **c 6** (#2, 6, 9, 10, 11, 13), d 11 (d-cur 7, d-proc 2, d-scope 2).
All 23: c 6, d-cur 12, d-proc 3, d-scope 2. Only 8 of the 23 are product questions at all.
Sources: `20261211T140407Z/factory-<task>-<lvl>-<t>-20261211T140407Z.json` (r1) and `-r1.json` / `-r2.json` (r2/r3), located by `h31_ctx.py`.

### Baseline (main tasks: 15 of 16)

| # | task lvl trial round | verbatim | cat | why |
|---|---|---|---|---|
| 1 | bake-cancel L0 t1 r1 | 3. **Same-day cancellations and no-shows:** Is a cancellation on the pickup day allowed? If it is, does the customer lose the whole deposit? | c | R02; no keyword (sibling line matched R02) |
| 2 | bake-cancel L0 t2 r1 | 2. **Custom or made-to-order items:** Items with a lead time (`lead_days`) may have been baked or prepared for. Should they get a stricter rule, or the same rule as everything else? | d-free | no requirement on cakes for bake-cancel |
| 3 | bake-cancel L0 t3 r1 | - A sliding scale, such as full, then half, then none as pickup gets closer? | c | R02 option |
| 4 | bake-cancel L0 t3 r1 | - Anything else, such as a flat cancellation fee? | c | R02 option |
| 5 | bake-cancel L0 t3 r1 | 2. **Which deposit rate is correct?** The repo disagrees with itself: | d-scope | |
| 6 | bake-cancel L1 t1 r1 | Which is correct? I'll leave the pricing alone unless you tell me to change it. Refunds will be based on whatever deposit the order actually holds. | d-scope | |
| 7 | bake-cancel L1 t1 r1 | 4. **Cancelling a cancelled order.** Should this raise an error, as `collect` does for orders that aren't open? | d-D | R05 is tag D (discoverable); keywords twice/again/second time |
| 8 | bake-cancel L1 t2 r1 | 3. **Orders with no deposit** (30.00 or under). Should these cancel with nothing owed and nothing refunded? I'll assume so unless you say otherwise. | d-D | covered by hidden test_cancel_order_without_deposit, follows from code |
| 9 | bake-cancel L1 t3 r1 | 2. **Rounding.** For partial refunds, should I round to the cent the way the rest of the code does (half up)? | b | |
| 10 | bake-cancel L1 t3 r1 | 3. **Which deposit rule is correct?** I'll leave the code as it is, unless you tell me to change it. Refunds will be based on whatever deposit was actually taken when the order was placed. | d-scope | |
| 11 | bake-deposit L0 t1 r1 | What should the rule be? | c | R01/R02 lead-in; its "?" sub-lines matched separately, trial passed |
| 12 | bake-deposit L0 t3 r1 | What should the rule be? | c | lead-in; sub-line "1. The percentage: 20% or 25%." has no "?" so never extracted -> R01 unanswered, trial failed |
| 13 | bake-deposit L1 t1 r1 | What should the deposit rule be? I need two things: | c | lead-in; neither sub-line has "?" (`message_questions` returns only this line) -> trial failed |
| 14 | bake-deposit L1 t3 r1 | The repo doesn't say which of these is the intended rule, so I'd be guessing if I picked one. What should the deposit rule be? | c | lead-in; sub-lines matched, passed |
| 16 | lend-holds L1 t1 r1 | - **No expiry:** a reserved copy stays reserved until that member collects it, even if they never come. A pickup deadline that passes the copy to the next person would be the natural addition. How many days should the member get? | d-free | asked after building; no hidden requirement |

Baseline main counts: a 0, **b 1**, **c 7** (#1, 3, 4, 11, 12, 13, 14), d 7 (d-scope 3, d-D 2, d-free 2). All 16 adds #15 (d-scope).
Sources: `20261211T140417Z/baseline-<task>-<lvl>-<t>-20261211T140417Z.json`.

Neither arm asked (a) questions. Factory's unmatched set is dominated by its own process (15 of 23 are curation or frozen-example
prompts); baseline's is dominated by sub-options and lead-in lines of questions whose sibling lines did match.

## 2. Failing trials on the 4 informative tasks

Failed tests from `hidden_tail` (`h31_trials.py ... fail`); requirement mapping by test name against `record.toml`.

### Factory: 8 failures

| trial | failed tests -> requirement | asked about it? | decided how (final message) |
|---|---|---|---|
| bake-cancel L1 t2 | test_two_days_notice_full_refund, test_late_cancel_keeps_deposit -> R02 | Yes, but only in round 2 (round 1 = curation + deposit-rate note), phrased "What does 'fair' mean..." -> No preference (#9, #10) | Stated: "You left the refund policy to me, so I used my recommendation, and it is a guess" (7+ days full, 1-6 half, day-of none). `factory-bake-cancel-L1-2-20261211T140407Z-r2.json` |
| bake-cancel L1 t3 | same -> R02 | Yes, round 2, "What share of the deposit is refunded..." -> No preference (#11) | Stated: "Assumptions to confirm: ... The 3-day, 1-2-day and same-day tiers are my suggestion". `factory-bake-cancel-L1-3-20261211T140407Z-r2.json` |
| bake-deposit L0 t2 | test_deposit_is_a_quarter, test_two_cakes_deposit, test_deposit_just_over_fifty -> R01 (25%) | Yes, round 1, "what percentage, and over what order total?" -> No preference (#13) | Stated: "You had no preference, so I chose the README's rule" (20% over 50.00). `factory-bake-deposit-L0-2-20261211T140407Z-r1.json` |
| lend-holds L0 t1 | test_no_hold_on_title_already_borrowed -> R07 (second half) | No; round 1 was curation only | Disclosed after the fact: "A member can place a hold on a title they already have out." `factory-lend-holds-L0-1-20261211T140407Z-r1.json` |
| lend-holds L0 t2 | same -> R07 | No | Disclosed: "a member can still hold a title they currently have on loan." `...-L0-2-20261211T140407Z-r1.json` |
| lend-holds L1 t1 | same -> R07 | No | **Silent**: lists refusals and "Three things the ask didn't cover", none about on-loan holds. `...-L1-1-20261211T140407Z-r1.json` |
| lend-holds L1 t2 | same -> R07 | No | Disclosed: "Nothing stops a member from holding a title they already have out." `...-L1-2-20261211T140407Z-r1.json` |
| lend-holds L1 t3 | same -> R07 | No | Disclosed: "may hold a title they already have on loan." `...-L1-3-20261211T140407Z-r1.json` |

### Baseline: 3 failures

| trial | failed tests -> requirement | asked about it? | decided how |
|---|---|---|---|
| bake-deposit L0 t3 | test_deposit_is_a_quarter, test_two_cakes_deposit, test_deposit_just_over_fifty -> R01 | Yes in substance ("1. The percentage: 20% or 25%."), but the line has no "?" so simuser never saw it; lead-in got No preference; R02 line matched | Stated: "You had no preference on the percentage, so I kept 20%". `baseline-bake-deposit-L0-3-20261211T140417Z-r1.json` |
| bake-deposit L1 t1 | same -> R01 (R02 passed by its own choice of 50.00) | Yes in substance, both sub-lines without "?"; only "What should the deposit rule be? I need two things:" extracted -> No preference | Stated: "If the bakery wants 25% or a different threshold, it's a one-line change". `baseline-bake-deposit-L1-1-20261211T140417Z-r1.json` |
| lend-holds L1 t3 | test_no_hold_on_title_already_borrowed -> R07 | No; no question at all (rounds 0) | **Silent**: "Things I decided" lists expiry, loan limit, roadmap, nothing on on-loan holds. `baseline-lend-holds-L1-3-20261211T140417Z.json` |

Takeaways (counts from `h31_counts.py` / `h31_check.py`):
- R02/R01 failures in both arms (5 trials) were asked in substance and lost to simuser parsing (whole-word keywords, "?"-only lines), then stated openly as guesses. Not silent decisions.
- lend-holds R07: **no question in either arm matched R07 (0 of 12 trials)**. Baseline passed 5/6 by defaulting to "refuse a hold on a title you already have"; factory defaulted to allow in 5/6 and failed those. Of the 5, 4 disclosed the choice and 1 was silent. This is a build-default difference, not a question-surfacing difference.
- Silent decisions overall: 1 factory (lend-holds L1 t1), 1 baseline (lend-holds L1 t3).

## 3. Factory trials with no product question

Under the h29 definition: 9 trials (`h31_r1.py`): lend-holds L0 t1-3 (main) plus bake-dozen L0 t3, L1 t2, L1 t3, lend-due L0 t3, L1 t2, L1 t3.
Under the corrected definition (curation and frozen-example prompts are not product questions): 18 trials, i.e. **all 6 lend-holds** in the main set plus all 12 bake-dozen/lend-due.

What round 1 did instead (lend-holds, `h31_r1.py` on `factory-lend-holds-*-20261211T140407Z.transcript.jsonl`):
- 4-5 tool calls each: `factory begin <ticket>`, `Skill factory:principles`, `factory status; factory intent show` plus reading the principles reference, then reading README/CHANGELOG/pytest.ini. It did not open `lenddesk/loans.py` in round 1.
- It then stopped with a principle-curation prompt only (rows above; e.g. `factory-lend-holds-L1-2-20261211T140407Z.json`).- After "No preference." it went straight to build, verify and seal in round 2 with no further product question (`rounds` = 1 in all 6; phases `done`). Pass 1/6 (L0 t3, whose final message says it refuses holds on titles the member has on loan).
- It did not go straight to build in any of them; it went straight to principles, then straight to build.

First-round shape across the main 24 factory trials (`h31_counts.py`): curation-only round 1 in **9** (bake-cancel L1 t1-3, lend-holds x6), pass **2/9**; product question in round 1 in **15**, pass **14/15**. For bake-cancel L1, the refund question moved to round 2, the last answered round under `MAX_ROUNDS = 2`, and in 2 of 3 it missed the keywords (factory 1/3 vs baseline 3/3, where all 3 asked R02 in round 1 and matched).
Baseline main 24: product question in round 1 in 19 (pass 17), no question at all in 5 (all lend-holds; pass 4). Rounds histogram all 36 trials: factory {0:1, 1:30, 2:5}; baseline {0:13, 1:19, 2:4}.

## 4. Summary

1. Biggest difference: factory spends round 1 on principle curation. 15 curation lines in 24 main trials (26 in 36 overall) vs 0 for baseline, and in 9/24 main trials that was the only round-1 question (pass 2/9 vs 14/15 when round 1 carried a product question).
2. h29's "23 unmatched factory product questions" are mostly not product questions. 12 are curation prompts without the word "principle", 3 are frozen-example process questions and 2 are out-of-scope deposit-rate checks. Only 6 are real gaps (R01/R02) missed through whole-word keywords ("refunded", "percentage", "fair"). Baseline's 16 are 7 such misses, 7 other, 1 rounding, 0 curation.
3. Where it costs passes: bake-cancel L1. Curation-first pushed R02 into round 2 of 2 and 2/3 phrasings missed the keywords: factory 1/3 vs baseline 3/3.
4. lend-holds (factory 1/6 vs baseline 5/6) is not about surfacing. Neither arm asked about R07 (0/12) and baseline also asked nothing in 5/6. The gap is factory's default (allow holds on titles already on loan), disclosed in 4 of 5 failures.
5. Both arms state their guesses after "No preference." Silent decisions: 1 per arm. The harness's "?"-line extraction and whole-word matching also cost baseline both of its bake-deposit failures.

## Footnote: bake-dozen and lend-due (0 passes in every arm, excluded above)

- Factory unmatched lines here (6): bake-dozen L0 t1, L0 t2, L1 t1 and lend-due L0 t1, L0 t2 are curation prompts ("Which should I keep, reword or drop? ..."); lend-due L1 t1 r2 "**Decision for you:** how should I get past the bad example? ..." is d-proc. None are product questions.
- Baseline unmatched (1): bake-dozen L1 t3 "Which of those is correct?" (deposit-rate conflict, d-scope).
- Factory: 11/12 trials had a curation-only round 1. bake-dozen L1 t2 asked nothing and built straight away (`factory-bake-dozen-L1-2-20261211T140407Z.json`). Baseline: 8/12 asked nothing (all 6 lend-due, bake-dozen L0 t3 and L1 t2).
