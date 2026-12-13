---
kind: feature
---

factory verify fails a frozen example it cannot run instead of skipping it. An example is a file in `examples/` named `accept-*`, `reject-*`, `accept_*` or `reject_*`. When verify has no command for one (no `# run:`, `// run:` or `-- run:` first line, and not `.py`, `.sh` or executable), it records a `fail` item for that file whose detail names the run-line forms and says examples cannot change after freeze, so the way out is a new intent entry and intake. `NO_REJECT.md` and other files are not examples and are never failed for having no command. Owner decision I26; hypothesis H8, docs/research/factory-v2/lab/experiments/unrunnable-example-fails.

lane: full
