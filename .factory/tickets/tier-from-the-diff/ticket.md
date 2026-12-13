---
kind: feature
---

The risk tier comes only from the AD-10 inputs: protected paths and the size of the change. A
failed verify no longer raises the tier. Today `_escalate` in `verify_run.py` raises it one
step on every `fail` verdict, so a diff over 150 lines parks after one failed verify and a small
one after two, before the attempt budget is spent, and the park question says the diff raised
the tier. On the HARD-51 dev set (quality3-r1) 12 of 18 factory parks came from this, and 11 of
those 12 passed the re-grade. Repeated failures still stop the run through the AD-8 attempt
budget, with the budget question. A protected path or a diff over `tier.high_lines` still
parks for a person.

lane: full
