# Verify

`factory verify` already ran the gate. You do not grade the change and you do not
dispatch `factory:verifier`.

Read its whole output in one call, never through `head`, `tail` or `sed`. The first key,
`brief`, is one line: the verdict, phase, tier, attempts, the failing checks and the next
step. Run verify again only after a change: each run re-runs every check, and a fail spends
an attempt.

| Field | What to do |
| --- | --- |
| `verdict` `pass`, phase `integrate` | `factory seal <id> --session <session>`. Read `report.md` only if seal says a remote is still open. |
| `verdict` `fail`, phase `build` | Fix what the evidence names and commit. Do not edit a frozen example. Verify again. |
| `inconclusive` not empty | Those checks failed on the base too, so they neither pass nor fail the change. Name each one in the report. |
| `verdict` `mismatch` or `environment`, or phase `parked` | Report the question from `factory run show <id>`. Release the claim: `factory run release <id> --session <session>`. |
| `reviewer` `advisory` | One fresh `factory:reviewer`, not in the background. Put findings in the report. They do not change the verdict. |
| `reviewer` `skipped` | Do not dispatch a reviewer. |
| `escalated` true | The diff is tier high (a protected path or its size). The run parked before any check ran and spent no attempt. Stop for a person. |

A check that passed on the base does not discriminate. Do not weaken the example to make
the next verify pass. The kernel leaves the example file alone and records the failure.
