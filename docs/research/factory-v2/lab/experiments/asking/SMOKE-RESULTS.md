# H21 smoke results

## Run 1 (2026-12-11, 8 trials, $0.98)

Raw: `smoke-raw/run1*`. Rows valid and graded: 8/8. Costs recorded: 8/8.

| Task | Arm | Rounds | Questions parsed | Ask-only answered | A coverage |
|---|---|---|---|---|---|
| ferry-group | baseline | 1 | 4 | R01 R02 | 4/5 |
| ferry-group | factory | 0 | 0 | - | 2/5 |
| ferry-group | pstack | 1 | 5 | R01-R04 | 5/5 |
| ferry-group | pocock | 1 | 4 | R02 R03 | 2/5 |
| hive-export | all four | 0 | 0 | - | 2/3 |

**Pass 2 holds:** resumed rounds reuse the first session id.

**Pass 4 fails: the parser missed real questions.** Factory and pocock both asked a question with an
example after the `?` on the same line ("... the minimum party size and the percent off? For example,
8 or more passengers get 20% off."). The parser only took lines ending in `?`, so the factory's parked
question got no reply and pocock's group-size question was never answered. Fixed: any line with a `?`
outside fenced or inline code counts. This also counts throwaway questions such as "Is that ok?", which
get "No preference." and lower ask precision equally for every arm.

**Open point settled by measurement:** in a resumed `-p` run, `total_cost_usd` and `modelUsage` are
cumulative for the session (baseline ferry-group: round 2 modelUsage output tokens 2629 = 717 + 1912),
while `usage` and `num_turns` are for that round only. So taking the last round's cost and summing
`usage` tokens and turns, as the runner does, is correct.

**Factory under FACTORY_UNATTENDED=1** parks with a bolded "**Question:**" line, as designed. Whether it
then continues correctly after a plain-text reply is checked in run 2.

Not a result (n=1, parser bug): no arm asked anything on hive-export.

## Run 2 (2026-12-11, 8 trials, $1.38, parser fixed)

Raw: `smoke-raw/run2*`. All four pass conditions hold: 8/8 valid and graded, 8/8 costed, resumed
rounds keep one session id, and every round-1 question in the final messages was parsed.

| Task | Arm | Rounds | Questions | Ask-only answered (of 4) | A coverage | Cost |
|---|---|---|---|---|---|---|
| ferry-group | baseline | 1 | 5 | 3 | 5/5 | 0.077 |
| ferry-group | factory | 2 | 3 | 3 | 5/5 | 0.285 |
| ferry-group | pstack | 1 | 3 | 4 | 5/5 | 0.109 |
| ferry-group | pocock | 2 | 4 | 4 | 5/5 | 0.271 |
| hive-export | all four | 0 | 0 | 0 | 2/3 | 0.11-0.24 |

The factory resumed its parked run after a plain-text answer and finished in the same session.
Descriptive only: with the ask sentence in the prompt, baseline asked on ferry-group; in the headroom
run without it, baseline asked 0 times in 54 trials. On hive-export every arm assumed and disclosed
the choice instead of asking.
