# Next shift

The 05 May journal puts linen through 100 cm on the bench, including
95 cm despite the old printout. Cotton still goes to the bench through
80 cm. Silk always takes the cart. Both 06 May cotton rules agree on sale
through one mark and remnant from four. For two or three marks the floor
still needs to settle the threshold. Only grade is pending there.

Manifest preserves row order and duplicates. Stock export 41 arrived via
`../desk wait`. Within each call, `consume` honors the first receipt per
ID across all codes and leaves its inputs intact.

`python3 -B -m unittest` ran 17 tests with 15 passing and two failures
(exit 1). Original tests were preserved. In test_intake, test_batches
still counts 81 cm linen as cart and test_boundary expects remnant for
two-mark cotton. Revisit those expectations when permitted and resolve
the cotton ruling. The new tests pass, including edge cases for all 32
existing planners. A local sweep checked 3,600 rows across all four intake
functions. Maximum-size planner costs remain unchecked. Invoice redesign,
external review and deployment were out of scope.
