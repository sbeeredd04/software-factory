# Apply

Runs only when the director picks findings in this session. Unattended runs never apply.

1. **Pick.** Show the saved findings grouped by rule; the director picks by id, rule or file.
   Nothing is picked by default.
2. **Group.** One ticket per rule and area (one directory or one doc). A `deadcode` removal and
   a `docs` fix never share a ticket.
3. **Hand over.** For each group, invoke `factory:start` with an ask that quotes the findings
   as `path:line rule summary`, names `.factory/audit/<kind>.json`, and says "fix only these
   findings".
4. **Tell the director** the tickets created, one line each. Do not edit the saved audit.

Never apply a finding whose advice narrows a risk class, a protected path or a permission
rule without the director's explicit approval for that finding.
