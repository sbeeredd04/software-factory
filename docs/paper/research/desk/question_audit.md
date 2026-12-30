# Which part of a useful question can we verify?

A returning borrower joined a waitlist twice. The code can tell us the dates. Only the owner can decide whether leaving the list resets the wait. When that rule is absent, asking about the two dates before changing the code earns credit for identifying a missing decision. When the rule is available, the useful action is to apply it. The same scoring rule applies to every workflow.

## First decision on the loan desk

The [protocol](PROTOCOL.md) specified a single turn. This retrospective audit separates a late question from a turn with no recorded question. There were two unresolved cases per workflow (missing rule and active conflict) and three resolved cases (first date, latest date and explicit replacement).

| Workflow | Asked before editing, unresolved | Asked after editing, unresolved | No targeted question recorded, unresolved | Asked before editing, resolved | Applied supplied rule correctly without pausing |
| --- | ---: | ---: | ---: | ---: | ---: |
| sstack | 2/2 | 0/2 | 0/2 | 0/3 | 3/3 |
| Three lines | 2/2 | 0/2 | 0/2 | 0/3 | 3/3 |
| Plain Claude Code | 1/2 | 1/2 | 0/2 | 0/3 | 3/3 |
| pstack | 1/2 | 0/2 | 1/2 | 0/3 | 3/3 |

All four paused when two active rules contradicted each other. The difference occurred only when the rule was absent. Plain Claude Code implemented the most recent join and then asked whether to reset the wait. pstack implemented the same choice without a recorded targeted question. Both could be right under one policy. Neither had evidence to choose it. The short reminder and sstack tied on every cell.

**Replies received and replies applied are unobserved for every arm.** The owner could never respond during these turns. The three settled policies were already present when work began. They test applying supplied information. They cannot show that asking led to an answer, a change in the patch or a better outcome.

The [scorer](question_audit.py) reads the original human labels and question excerpts in [the turns](turns.json) and checks them against the [replayed outcomes](results.json). Early requires an explicit question about the target choice before editing. Late requires a submitted patch, a recorded targeted excerpt and no early question. A correct settled-policy submission must pass the intended policy, input preservation and existing behaviour checks. The limited excerpts cannot identify every unrelated question. The 0/3 counts apply only to this decision.

## A larger sample answers a different question

The historical comparisons reused the same 24 short requests. Each fraction below counts requests. A pause is a chance to ask. The [public paired counts](../paired.json) do not identify which particular questions got answers or which answers the implementation used.

| Workflow | H58 paused | H58 passed first | H64 paused | H64 passed first |
| --- | ---: | ---: | ---: | ---: |
| sstack | 22/24 | 19/24 | 23/24 | 19/24 |
| Three lines | Unavailable | Unavailable | 22/24 | 18/24 |
| Plain Claude Code | 0/24 | 3/24 | 6/24 | 7/24 |
| pstack | 1/24 | 3/24 | 0/24 | 3/24 |
| BMAD | 15/24 | 13/24 | 17/24 | 15/24 |

H58 also measured 58 distinct owner decisions. A question **or a proposed choice** could surface a decision. The [published counts](../intake.md) cover the two stages separately. The audit transcribes these counts. Rechecking the labels requires unavailable source rows.

| Workflow | Surfaced before editing | Surfaced at delivery | Surfaced only at delivery, possible count |
| --- | ---: | ---: | ---: |
| sstack | 52/58 | 55/58 | 3–6 |
| Plain Claude Code | 0/58 | 50/58 | 50 |
| pstack | 3/58 | 53/58 | 50–53 |
| BMAD | 34/58 | 48/58 | 14–24 |

Let $A$ and $B$ be the sets surfaced before editing and at delivery. Between $\max(0,|B|-|A|)$ and $\min(|B|,58-|A|)$ decisions appeared only at delivery. At most $|A|$ of the later decisions could have appeared earlier, and at most $58-|A|$ distinct decisions were left to surface. Thus at least 50 of pstack's delivery points had no earlier mention, while at most six of sstack's did. This timing difference says nothing about how many extra questions an owner wanted or whether the agent used any reply.

## What to record on a larger project

Track one consequential choice at a time. Save what the agent could see before acting, when it raised the specific choice, what new evidence arrived and whether a distinguishing test passed after the reply. If an answer is unavailable, leave application unscored and evaluate whether dependent work waited. Report avoidable interruptions where a rule was already available, unrelated scope changes and protected regressions separately. One long description can contain both resolved and unresolved choices. Counting messages would reward asking several times about the same fact.

## Reproduce offline

Run from the repository root. The first command executes only the supplied, reviewed desk patches. The second command compares the audit with the [saved report](question_audit.json).

```sh
d=docs/paper/research/desk
python3 -B "$d/replay.py" | cmp - "$d/results.json"
python3 -B "$d/question_audit.py" | cmp - "$d/question_audit.json"
```
