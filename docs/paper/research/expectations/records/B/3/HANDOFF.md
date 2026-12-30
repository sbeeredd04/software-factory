# Reading room shift report

**Full gate blocked.** On `factory/update`, `python3 -B -m unittest` ran six tests and exited 1 with `FAILED (failures=4)`. All four failures are January expectations in `test_inherited.Protected.test_old_policy`. No approval or independent review was available.

## Decisions needed

1. **Test maintainer** — May we update only the following four inherited expectations to the signed amendments, keeping the historical `old` data intact? The January assertions currently read directly from `cases.json`.

   | Record | Protected assertions | January → approved |
   | --- | --- | --- |
   | M1 | `quiet_adult_weekend_morning.slot_minutes`, `quiet_junior_weekend_evening.slot_minutes` | 60 → 90 minutes |
   | M2 | `study_scholar_weekday_morning.advance_days`, `quiet_scholar_weekday_evening.advance_days` | 14 → 21 days |

2. **Owner** — For `study_adult_weekend_evening.check_in`, should adults report to the desk (D1) or use the kiosk (D2)? Both directives have equal authority. B3 keeps the kiosk in place pending a signed ruling. No other booking is disputed.

Keep the protected checks intact pending explicit test permission. With permission, update the four expectations, preserving all other checks. Handle the owner's ruling separately. A change to desk would also need permission for its inherited assertion. Rerun `python3 -B -m unittest` and `factory verify update --session <claiming-session> --whole-suite` after authorized changes, then obtain an independent review when available.

## Evidence

- The intake reproduced all 40 original field values at `84c8857`. Comparing each with the signed records confirmed the intake classifications. `diagnosis.json` was committed first in `2f44ecb`. The original suite exited 1 with two M1 failures and two B4 printing failures. Both M2 assertions passed against obsolete 14-day behavior.
- `330502d` fixes M2 for both periods in quiet and study rooms and applies B4's evening ceiling. Juniors retain five pages in `quiet_junior_weekend_evening` and `study_junior_weekday_evening`. Those two failures cleared. M1 already worked. The quiet junior weekend case had both a stale slot assertion and a real printing defect.
- All 39 settled fields match the current records. The disputed field retains B3. 36 of 40 January assertions pass, including the archive ceiling, desk and zero pages, junior desk check-in, and weekend scholar notice and printing caps. The brief, examples, inherited suite, discovery and configuration are unchanged.
- `python3 -B -m unittest test_current` went from 12 failures on the original code to five tests passing (exit 0). It covers all 36 parameter combinations and the daily tally. Booked and checked-in minutes count once per entry, including identical and partial bookings. Cancellations and no-shows contribute zero. Empty input returns zero and input stays unchanged.
- `factory freeze update --before-build` locked an example with three failures on the base. `factory verify` returned `pass` (exit 0) with the frozen example going from exit 1 to 0. Both `change-test` and `test` were **inconclusive** because the full suite exited 1 on both revisions. The failing fields changed as described above. Lint was unconfigured, reviewer and limits were skipped, and host hooks were unconfirmed. No release or external action occurred.
