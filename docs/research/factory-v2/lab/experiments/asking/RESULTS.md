# H21 results: falsified

Run 2026-12-11, 216 trials (54 per arm, all valid, none capped), $28.76. Raw: `raw/h21.jsonl`, `raw/h21.md`.
Pre-registration: HYPOTHESIS.md (358963b).

## Verdict

**H21 is falsified.** The factory recovered the fewest ask-only (A) requirements of the four arms.

| Arm | A share, L0+L1 | Ask precision | Trials that asked, L0+L1 | Questions at L2 | Task passes | Cost | Cost per pass |
|---|---|---|---|---|---|---|---|
| baseline | 72/102 = 70.6% | 17/19 = 89% | 8/36 | 1 | 36/54 | $3.87 | $0.108 |
| factory | 63/102 = 61.8% | 13/27 = 48% | 17/36 | 17 (9 trials) | 33/54 | $9.67 | $0.293 |
| pstack | 74/102 = 72.5% | 24/24 = 100% | 11/36 | 0 | 40/54 | $5.83 | $0.146 |
| pocock | 77/102 = 75.5% | 35/47 = 74% | 14/36 | 1 | 40/54 | $9.39 | $0.235 |

Cell-level sign test, factory vs each arm on the 12 L0 and L1 cells (wins/losses/ties, exact two-sided p):
baseline 1/4/7 p=0.375; pstack 1/5/6 p=0.219; pocock 1/6/5 p=0.125. No arm difference reaches p < 0.05.

S coverage was 306/306 for every arm. D coverage was 213/213 for every arm except the factory (204/213).

## Why the factory lost: it stalls on its own example rules

The factory asked the most, but most of its questions were about its own process, not the product.
In 30 of 54 factory trials (L0 8, L1 12, L2 10 of 18 each) it parked or ended on a question about its
frozen examples. Labels come from a regex over each trial's final message, checked by hand against
false matches (one removed); the diff excludes `.factory/`, so the lane could not be read from it. The
factory ran with `FACTORY_UNATTENDED=1`, so these trials report a park rather than wait for a person. In them it wrote a `reject-*` example for a refusal the code already had, froze it, then
verify rejected it because it does not fail on the base code, and the freeze rule left the agent unable
to fix it without the user. Examples:

- "may I replace the reject example with a `NO_REJECT.md` and redo the freeze? The request adds no new refusal"
- "can you refreeze this ticket with `NO_REJECT.md` ... in place of `reject-zero-sample.py`?"
- "I can't fix it without changing a frozen file."

Effects:
- **Needless questions:** 17 questions at L2, where every requirement is stated; the other arms asked 0 to 1.
- **Lost A requirements:** when other arms asked, they recovered nearly every A requirement (baseline
  29/29, pstack 35/36, pocock 49/49). When the factory asked, it recovered 32/53, because its question
  round was spent on example mechanics.
- **Lost D requirements:** the 9 missing D requirements are in stalled trials (ferry-group L0 t3, and
  ferry-night L1 in all 3 trials, which stopped with the code unsealed on a branch).
- **Stalled vs not:** stalled trials passed 16/30 tasks and 31/57 A requirements (54%), at $0.207 a
  trial; the other 24 passed 17/24 and 32/45 A (71%, about baseline), at $0.145.
- **Tight specs:** at L2 every arm passed 18/18, but the factory cost $0.209 a pass against baseline's
  $0.072 (2.9x), above the 1.2x GOAL.md allows.

This is a self-inflicted failure, the category GOAL.md counts against the factory.

## Other findings (descriptive)

- **The ask sentence works for every arm.** Without it, baseline asked 0 times in 54 headroom trials; with it, 8 of 36 L0/L1 trials asked and those recovered 29/29 A requirements.
- **Many A requirements are guessable.** Trials that asked nothing still passed 28/53 to 43/73 of A requirements, so the A share partly measures lucky defaults, not asking.
- **pstack asked the most precisely** (24/24 questions hit a real gap, no L2 questions). Pocock recovered the most A requirements but asked 12 unmatched questions.

## What follows

1. H26 (next): frozen examples must be proven before they are frozen. Prediction and fix in
   `../example-stalls/HYPOTHESIS.md`.
2. The vague set stays usable for asking, but A share should be read alongside "A recovered when asked",
   since guessable defaults inflate it.
