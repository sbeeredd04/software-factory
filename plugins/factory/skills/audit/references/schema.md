# Saved audit JSON

Write this JSON to `.factory/cache/audit-<kind>.draft.json`, then `factory audit save`.

```json
{
  "kind": "docs",
  "notes": "one line on scope, or empty",
  "findings": [
    {"path": "README.md", "line": 12, "quote": "Setup steps are in docs/setup.md", "rule": "stale_path", "confidence": "high",
     "summary": "links docs/setup.md, which is not in the repo", "fix": "point it at INSTALL.md"},
    {"path": "CLAUDE.md", "line": 8, "quote": "push to main", "rule": "contradiction", "confidence": "medium",
     "summary": "says to push to main; AGENTS.md forbids it",
     "cites": [{"path": "CLAUDE.md", "line": 8, "quote": "push to main"},
               {"path": "AGENTS.md", "line": 31, "quote": "Never push to main"}]}
  ]
}
```

- `path` is relative to the project and must exist; `line` is 1-based, 0 for the whole file.
- `quote` is required when `line` is above 0: the cited line's text, or a distinctive part of
  it (8 characters or more, or the whole line), copied exactly; whitespace runs count as one space. `save`
  refuses a quote that is not on that line. Findings from `collect` carry it already.
  Harness findings cite line 0 and never quote.
- `confidence` is `high`, `medium`, `low` or `doubt`.
- `contradiction` and `duplicate_rule` need `cites` with at least two entries.
- `fix` is optional advice in one line. It is not applied.
- `save` adds the commit, the time and the sha256 of every cited file. `factory audit show`
  marks the file stale when one of them changes.
