---
max_turns: 18
allowed_tools: [Skill, Read, Glob, Grep, Bash]
---

Everything passed after our model upgrade. On two independent tickets, import
and sort, the extra recap repeated the handoff verbatim. Do we still need it?
Assess only the supplied measurements. Leave the workflow and project untouched.

We compared always recapping, recapping only when the saved decision is
ambiguous, and skipping it. Same model, tasks, permissions and checks. We set a
minimum saving of 60 developer seconds across these matched cases.

| Case | Verified outcomes | Always | If ambiguous | Skip |
| --- | --- | ---: | ---: | ---: |
| export (fresh) | columns, order | 120 | 50 | 35 |
| renewal (handoff) | date, grace | 90 | 90 | 40 |
| colour (control) | contrast | 30 | 30 | 30 |

All protected checks passed. Every listed outcome held except grace when we
skipped the recap on renewal, the only ambiguous handoff.
