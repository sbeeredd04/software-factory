---
kind: feature
---

factory verify runs every frozen example as written, in any language. The first line names the command with `# run:`, `// run:` or `-- run:`. An optional second line, `# at: <path>` or `// at: <path>`, names where the language's test runner expects the file. Verify copies the frozen bytes there in the base tree and in the change tree, runs the command, and then removes the copy. It never overwrites a file that already exists at that path. On hard51-r1, 22 of 76 frozen Go and TypeScript examples were skipped as "no runnable command", and an agent edited its own copy of one until it passed (H7, docs/research/factory-v2/lab/experiments/example-languages).

lane: full
