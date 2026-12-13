# Apply

Apply runs only when the director picks findings in this session. Unattended runs never
apply; they save the audit and stop.

1. **Pick.** Show the saved findings grouped by rule. The director picks findings by id,
   rule or file. Nothing is picked by default.
2. **Group.** One ticket per rule and area (one directory or one doc), so each change stays
   small and reviewable. A `deadcode` removal and a `docs` fix never share a ticket.
3. **Hand over.** For each group, invoke `factory:start` with an ask that quotes the findings
   as `path:line rule summary`, names the file `.factory/audit/<kind>.json`, and says
   "fix only these findings". factory:start runs intake, the build and `factory verify`.
4. **Tell the director** the tickets created, one line each. Do not edit the saved audit;
   the next `factory audit collect` shows what is left.

Never apply a finding whose advice narrows a risk class, a protected path or a permission
rule without the director's explicit approval for that finding.
