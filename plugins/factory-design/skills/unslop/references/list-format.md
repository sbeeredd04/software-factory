# Findings list format

Write the list before the first edit. One line per finding:

```
<file>:<line>  <kind>  <safe|behaviour>  <fix>
```

- `kind` is one of the headings in `slop-kinds.md`.
- `fix` names the change in a few words: "delete", "call money.format_cents", "inline
  NoDiscount into total", "narrow to ValueError and let callers handle it".

Example:

```
pricing.py:3   dead-code          safe       delete unused import os
pricing.py:20  duplicate-helper   safe       call money.format_cents, delete format_money
pricing.py:41  error-hiding-try   behaviour  parse_price returns 0 on bad input; narrow to ValueError and raise
```

## Safe or behaviour

Mark a finding `safe` only when all of these hold:

1. The repo search shows every caller, and none is outside the scope you can edit.
2. No return value, raised error, output or public name changes for any input a caller
   can pass.
3. An existing test runs through the code, or the change is a pure deletion of code no
   caller reaches.

Otherwise mark it `behaviour`. When unsure, mark it `behaviour`; the developer decides.

## Final list

After the edits, repeat the list with a status per line: `applied`, `reported` or
`skipped (reason)`. Then:

- the test command and its result before and after;
- each routed smell, with the skill it goes to.
