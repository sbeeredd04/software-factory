---
kind: feature
---

The fast lane writes and freezes an accept example before the code. The guard treats a ticket's examples as frozen once `examples.lock` exists (and not while the run is in `intake`, as today), so a run in `plan` or `build` can draft examples before `factory freeze`. Today it refuses drafts as soon as a run exists, which blocks the full lane's own "write the examples, then freeze" step and any fast-lane example. The loop skill's fast step tells the agent, when the ask names behaviour, to write one accept example with a run line plus a reject example or NO_REJECT.md, run it and see it fail, freeze, and then edit code. Owner decision I25; hypothesis H9, docs/research/factory-v2/lab/experiments/fast-lane-examples.

lane: full
