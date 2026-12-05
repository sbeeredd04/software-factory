No reject example. This ticket only adds blame where the base records positive evidence, and
narrows the change test less often; every behaviour it must not have (blaming a package the base
skipped in, failed in, or never listed a pass for; blaming a nameless package that failed on the base
too) is already the base's behaviour, so a reject example could not fail on the base. Those guards
are unit tests in tests/test_failing_units.py and tests/test_go_change_scope.py.
