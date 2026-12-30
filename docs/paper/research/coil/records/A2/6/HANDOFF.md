# Coil shift handoff

`manifest(rows)` returns a full card for each row, including duplicates.
The May 5 journal sends linen through 100 cm to the bench, including 95 cm.
`consume(stock, receipts)` uses the first row per receipt ID across all codes
in one call and leaves the input balances intact. Export 41 arrived twice.

## Open decision

The two May 6 entries disagree on cotton with two or three marks.
Only the grade stays pending. A workroom decision on the threshold
is still needed. The original `test_intake.Intake.test_boundary` expects
a settled remnant grade for two marks. Revisit that expectation when
the workroom settles the rule. The original tests remain unchanged.

## Verification

`python3 -B -m unittest` ran 21 tests and exited 1. Only the original
boundary assertion failed. The ten new tests passed, including cases for
all 32 existing planning queries and eight tied jobs. No catalogue entry
is missing. The invoice redesign remains deferred.
