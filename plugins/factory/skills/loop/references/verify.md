# Verify

`factory verify` already ran the gate. You do not grade the change and you do not
dispatch `factory:verifier`.

Read the JSON it returned.

| Field | What to do |
| --- | --- |
| `verdict` `pass`, phase `integrate` | `factory seal`. Read `report.md` only if seal says a remote is still open. |
| `verdict` `fail`, phase `build` | Fix the evidence. Do not edit a frozen example. Verify again. |
| `inconclusive` not empty | Those checks failed on the base too, so they neither pass nor fail the change. Name each one in the report. |
| `verdict` `mismatch` or `environment`, or phase `parked` | Report the question from `factory run show`. Release the claim. |
| `reviewer` `advisory` | One fresh `factory:reviewer`, not in the background. Put findings in the report. They do not change the verdict. |
| `reviewer` `skipped` | Do not dispatch a reviewer. |
| `escalated` true | The diff raised the tier to high (a protected path or its size) and the run parked. Stop for a person. |

A check that passed on the base does not discriminate. Do not weaken the example to make
the next verify pass. The kernel leaves the example file alone and records the failure.
