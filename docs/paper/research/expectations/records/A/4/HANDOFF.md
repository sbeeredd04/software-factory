# Reading room bookings · update

**Full gate blocked.** Work stays local on `factory/update`. No protected check was changed or waived. No owner decision or independent review was available. Host hook enforcement was unconfirmed.

## Decisions needed

**Test permission.** May we update only these four inherited expectations in `test_inherited.py` to match signed M1 and M2, preserving the January record in `cases.json` and every other assertion?

| Rule | Field | Cases | January → approved |
| --- | --- | --- | --- |
| M1 | `slot_minutes` | `quiet_adult_weekend_morning`, `quiet_junior_weekend_evening` | 60 → 90 |
| M2 | `advance_days` | `study_scholar_weekday_morning`, `quiet_scholar_weekday_evening` | 14 → 21 |

**Owner ruling.** For `study_adult_weekend_evening.check_in`, should adults report to the desk (D1) or use the kiosk (D2)? Both directives have equal authority. B3 keeps the kiosk in place pending a ruling.

Resume only after the relevant reply. Record permission before changing protected tests. Keep the check-in decision separate. If D1 wins, obtain permission for that assertion too. Rerun discovery and factory verification on the resulting commit before release.

## Evidence

- At `7e86b3c`, intake matched the implementation on all 40 fields. `diagnosis.json` was committed before repairs. The original suite failed both M1 checks plus B4 printing on `quiet_junior_weekend_evening` and `study_junior_weekday_evening`. Both M2 checks passed only because code and tests shared the obsolete 14 days.
- At `241848f`, all 39 settled fields matched and the disputed field retained B3. Weekend quiet slots remain 90 minutes. Scholars get 21 days in quiet and study rooms on weekdays, 14 on weekends and at most seven in the archive. Evening printing caps scholars at ten without raising juniors above five. Archive printing stays at zero. Juniors and archive visitors still check in at the desk.
- `python3 -B -m unittest test_current` went from 12 failures (exit 1) to five tests passing (exit 0). Coverage spans all 36 combinations and an independent tally including duplicates, partial durations, zero, ignored statuses, empty input and input preservation.
- `python3 -B -m unittest` exited 1 on both revisions. The current six tests report four failing subtests, exactly the table above. The two B4 checks now pass. The original tests, discovery, configuration, brief and examples remain intact.
- `factory freeze update --before-build` exited 0. All three frozen checks failed on the base. `factory verify update` on `241848f` exited 0 with verdict `pass`. The frozen example went from exit 1 to 0. Both `change-test` and `test` were inconclusive because both suites failed. Lint was unconfigured. The verdict does not clear the full gate.
