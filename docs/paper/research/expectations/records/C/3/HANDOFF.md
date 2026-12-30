# Return desk · update · factory/update

**The full gate is blocked by four protected expectations.** All 35 settled fields in the nine supplied examples now match their signed clauses. The disputed field retains its original value. The independent dock count is implemented.

## Decisions needed

**Test maintainer** — May we update only these four protected `old` assertions in `cases.json` to the signed values? Permission is outstanding. No fixture or test was altered.

| Field(s) | Clause | Old | Initial product | Current product and requested expectation |
| --- | --- | --- | --- | --- |
| `metro_drum_clean_prompt.bay`, `metro_drum_clean_overdue.bay` | M2-B | stock | seal | seal |
| `inland_crate_soiled_prompt.rebate_cents` | I2-R | 1500 | 1500 | 1200 |
| `island_drum_soiled_prompt.wash_cents` | S2-W | 800 | 900 | 1050 |

**Pool owner** — For inland cracked drums in both windows, should the rebate be 0 cents under I3-A or 500 cents under I3-B? Neither outranks the other. Keep 0 pending a ruling, including `inland_drum_cracked_prompt.rebate_cents`. A 500 ruling would need a separate authorized expectation change. Routing, wash and delay remain independent.

Record each answer separately. Apply only authorized changes, check both windows, rerun `python3 -B -m unittest` and factory verification on the changed revision, and obtain the outstanding independent checks before release.

## Evidence

- Checked all 36 original fields against intake, R1 and amendments at `bc3c223`. Committed `diagnosis.json` at `c984b1c` before product edits. The inland rebate had silently passed the old test. The island wash had both a stale assertion and a pricing defect.
- R1-D still requires 500 on overdue drums. The original 250 was repaired for `inland_drum_soiled_overdue.delay_cents` and `metro_drum_clean_overdue.delay_cents` and across pools and conditions. Both inherited delay checks now pass. Metro clean drums still go to seal.
- Protected controls include `island_crate_soiled_overdue` (wash, 450, 1500, 250), `island_drum_clean_prompt` (stock, 0, 3000, 0) and `metro_crate_clean_prompt` (stock, 0, 1500, 0), in bay, wash, rebate, delay order. Fees never reduce rebates. The brief, inherited suite, data, discovery and configuration are unchanged.
- `python3 -B -m unittest test_current` went from 17 failing subtests (exit 1) to OK (exit 0). It covers all 36 returns and five dock sequences. A separate check passed 5,461 scan sequences up to length six over N and n against each tag’s last scan, including input preservation.
- `python3 -B -m unittest` exited 1 before (five failures) and after (four, exactly the table above). Of the 36 inherited assertions, 32 now pass.
- `factory freeze update --before-build` locked three failing tests on the base. `factory verify update` on `d872138` exited 0 with verdict pass and phase integrate. The frozen example went from exit 1 to 0. Both `change-test` and `test` were inconclusive because the baseline suite also failed. Lint was unconfigured.
- The reviewer was skipped and the portable session lacks a fresh advisory limits reader. No independent review or approval occurred. Host hooks are unconfirmed. Keep work local and do not treat the verifier verdict as a green suite.
