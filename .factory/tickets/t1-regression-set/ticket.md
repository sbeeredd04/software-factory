---
kind: feature
---

Add the T1 project-wide regression set (D3 section 5, local mode L). A new command, factory regress, re-runs the frozen examples of every shipped ticket (run phase done) on the working tree. Tickets frozen but not done are pending and do not run. A lock mismatch on a shipped ticket is a refusal. Any failing case is a refusal that names the case. Zero cases is reported explicitly. factory verify also runs the regression set for every other shipped ticket, and a regression pass never counts as discrimination.
