# Why there is no reject example

This ticket only withholds blame. Every case it must still reject (a test the base run records
as passed, then the change breaks) already fails verify on 83a6e18, so a reject example would pass
on the base and could not discriminate. Those guards are unit tests in
`tests/test_failing_units.py` and `tests/test_verify_units.py` (pytest and Go, with the base
environment applied), and the reject examples of the per-test-whole-base ticket, which are re-run
against this change as acceptance.
