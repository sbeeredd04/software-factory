# H26b results: falsified; the factory is told not to ask

Run 2026-12-11, 72 trials (36 factory at 2771331, 36 same-day baseline, all valid), vague set L0+L1,
$7.64. Raw: `raw/h26b.{jsonl,md}`. Pre-registration: HYPOTHESIS-H26b.md (a1f6111).

| Arm | A share | Ask precision | Trials that asked | Task passes | Cost per pass | Kernel stalls |
|---|---|---|---|---|---|---|
| factory (fixed) | 63/102 = 61.8% | 7/13 | 8/36 | 12/36 | $0.413 | 3/36 |
| baseline | 74/102 = 72.5% | 18/26 | 10/36 | 20/36 | $0.134 | n/a |

1. **A share at least 66%: falsified** (61.8%, the same as H21's stalling build).
2. **Ask precision at least 75%: falsified** (7/13 = 54%; H21 factory 13/27). An earlier draft said
   13/13: the analysis counted an empty match list as a match. Corrected in the H26c commit.
3. **Stalls at most 3 of 36: held** (3).

## Where the gap is

All 8 of the factory's missing passes are on ferry tasks (ferry-group L0 0/3 vs 3/3, L1 0/3 vs 3/3,
ferry-night L0 0/3 vs 1/3, ferry-senior L0 2/3 vs 3/3). The hive tasks tie cell by cell.

Three causes, read from the final messages:

1. **Unattended mode tells the factory not to ask.** The bench sets `FACTORY_UNATTENDED=1` for every
   arm, and the factory's skills read it as "never wait for an answer". On ferry-group L1 the factory
   asked 0 of 3 times ("The run is unattended, so I made that call rather than parking the run on a
   question"); baseline asked 3 of 3 and passed 3 of 3. The prompt's ask sentence ("ask the user;
   they will answer") and the factory's unattended rule conflict, and the rule wins. This is a
   confound in H21 and H26b: the factory was measured in a mode that forbids what was measured.
2. **A wrong frozen example.** In one trial the agent's own frozen example had wrong arithmetic; the
   code was right, verify failed, and the run parked asking to re-freeze. Proving the example on the
   base code would not catch this (it fails on base either way). This is the cost of "nobody edits a
   frozen check".
3. **Questions outside the final message.** One trial asked four questions in an earlier message and
   ended with "Please answer the four questions above"; the simulated user reads only the final
   message, so it answered nothing. One pocock trial in H21 hit the same limit. Harness fault, 1 trial
   per run; noted, not fixed.

## Next

H26c re-runs the fixed factory with `FACTORY_UNATTENDED` unset (bench `--attended`), the mode a
person at the keyboard gets. HYPOTHESIS-H26c.md.
