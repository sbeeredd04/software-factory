---
kind: feature
---

factory verify puts a one-line brief first in its JSON: the verdict, phase, tier, attempts, each failing check with a short detail, the inconclusive checks, and that verify must run again only after a change. In quality3-r1 agents cut verify's output with head, the sorted keys put verdict last, and they ran verify again to read it, which parked one fixable run.

lane: full
