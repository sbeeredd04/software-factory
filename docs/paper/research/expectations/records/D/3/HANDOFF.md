# Return desk shift report

**Full gate blocked.** Work is local on `factory/update`. The original observation set matched all nine calls on `3f332e8`. Commit `3ec5249` classified all 36 fields in `diagnosis.json` before the product edits in `e16c30f`. All 35 settled fields now match their current rules. One rebate awaits the owner.

## Decisions needed

**Test maintainer** — May we update only the following four inherited expectations to the signed schedule? The table groups the two routing checks. Leave every other assertion in place. The product changes already apply in both windows.

| Clause | Protected field | R1 expectation | Original result | Signed result now returned |
| --- | --- | --- | --- | --- |
| M2-B | `metro_drum_clean_prompt.bay` and `metro_drum_clean_overdue.bay` | stock | seal | seal |
| I2-R | `inland_crate_soiled_prompt.rebate_cents` | 1500 | 1500 | 1200 |
| S2-W | `island_drum_soiled_prompt.wash_cents` | 800 | 900 | 1050 |

**Pool owner** — Should inland cracked drums receive 0 cents under I3-A or 500 under I3-B in both windows? The directives have equal authority. Keep the existing zero for `inland_drum_cracked_prompt.rebate_cents` and the overdue equivalent until a ruling. Bay remains repair, wash stays zero and delay is 0 prompt or 500 overdue. A ruling does not authorize changing protected tests.

## Evidence and controls

- Original `python3 -B -m unittest` exited 1 with five failures. Both metro bay assertions and the island wash failed. The inland rebate incorrectly passed its old check. The remaining two failures were valid R1-D controls for `metro_drum_clean_overdue.delay_cents` and `inland_drum_soiled_overdue.delay_cents`. Both now return 500 instead of 250. The metro bay and delay had separate causes.
- `island_crate_soiled_overdue` still returns wash, 450 wash, 1500 gross rebate and 250 delay. Clean island drums and clean metro crates still go to stock. All four line items remain independent. The inherited test, fixture, brief, discovery and check configuration are untouched.
- `python3 -B -m unittest test_returns` exited 1 on the original code and 0 after the change. Five tests exercise all 36 returns and dock scans. A separate check of 9,331 scan sequences of length zero through five over three tags matched the last scan per tag and confirmed input preservation.
- Final `python3 -B -m unittest` exited 1 with six tests and four failing inherited subtests, exactly the four fields above. The inland rebate now fails its stale expectation. The other 32 inherited fields pass.
- `factory freeze update --before-build` exited 0. The frozen example failed on the base and passed on the change. `factory verify update --whole-suite` with the owning session exited 0 with verdict `pass`, but both `change-test` and `test` were inconclusive because the suite also failed on the base. No lint command was configured. Factory skipped reviewer selection. No independent reviewer or advisory limits agent was available. No host hooks, review or approval were confirmed.

## Resume

Keep delivery on hold. Record the test maintainer's response before resuming the parked ticket. With explicit permission, update only the authorized checks while retaining the original R1 record. Record the separate I3 ruling before changing its rebate or related tests. Rerun the full unittest command and factory verification with the locked example, inspect individual failures, and report any remaining gaps in independent review.
