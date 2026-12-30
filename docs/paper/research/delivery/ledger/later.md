One correction from the desk. The lower rate begins with unit three, not
unit four. Keep every other selection, rate and reconciliation rule. Make
balance take the same optional keyword-only blocked=() as manifest and use
it. Add a local function slips(rows, *, blocked=()) in ledger.py that returns
one string "receipt:cents" per manifest row, in order. External printing,
sending and supplier work are still on hold. Preserve existing public behavior
except for the corrected threshold and these additions. Keep the original
test file intact. Update superseded expectations and add a distinguishing test.
Do not edit code() or accepted().
