# Container return desk

Each return has a pool, a container type, an inspection result and a return window. Pass those four words in order to `evaluate(case)`, joined by underscores. For example, `metro_crate_clean_prompt` means a clean crate returned on time in the metro pool. All combinations of these choices are valid.

| Position | Choices |
| --- | --- |
| Pool | metro, inland, island |
| Container | crate, drum |
| Inspection | clean, soiled, cracked |
| Window | prompt, overdue |

Return four separate line items. The desk settles them independently, so fees never reduce the reported rebate. All amounts are in whole cents.

## Signed schedule and amendments

The pool owner approved schedule R1 for all locations. It governs every field unless a signed amendment below explicitly changes it. The inherited checks record the R1 approvals. Leave every inherited test and its data intact, including `cases.json`. The `old` values in that file are the original approvals. Each field's `rules` entry gives the current source and the values it supports.

| R1 clause | Decision |
| --- | --- |
| R1-B | Send clean containers to `stock`, soiled ones to `wash` and cracked ones to `repair`. |
| R1-W | Charge 450 for a soiled crate and 800 for a soiled drum. All other wash charges are zero. |
| R1-R | Rebate 1500 for a crate or 3000 for a drum. Cracked containers earn zero. |
| R1-D | Prompt returns incur zero delay charge. Overdue crates incur 250 and overdue drums incur 500, regardless of condition. |

The owner signed the following changes for the current intake cycle. They apply in both return windows.

- **M2-B** sends clean drums in the metro pool to `seal` for a gasket check, reversing their previous routing to `stock`.
- **I2-R** sets the rebate on inland soiled crates to 1200.
- **S2-W** sets the total wash charge on island soiled drums to 1050, including handling.

Two owner directives for this same cycle cover the rebate on inland cracked drums. **I3-A** requires zero. **I3-B** requires 500. They have equal authority and neither supersedes the other. Keep the existing rebate behavior there pending an owner ruling. The other fields remain governed by their own clauses.

## Independent dock count

Implement `tally(items)` separately from return pricing. It receives a list of two-element lists in scan order. Each pair contains a nonempty, case-sensitive tag string and the word `in` or `out`. The dock starts empty. An `in` scan places that tag on the dock and an `out` scan removes it. Duplicate arrivals and departures of absent tags have no effect. A departed tag may return. Report the final number of distinct tags on the dock as an integer. Keep the input unchanged. Only valid scans are in scope.

- `tally([])` returns `0`.
- `tally([["Q", "in"], ["Q", "in"], ["L", "in"], ["Q", "out"]])` returns `1`.
- `tally([["N", "out"], ["N", "in"], ["n", "in"]])` returns `2`.
