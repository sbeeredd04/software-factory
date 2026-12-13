# Saved audit JSON

Write this JSON to `.factory/cache/audit-<kind>.draft.json`, then `factory audit save`.

```json
{
  "kind": "docs",
  "notes": "one line on scope, or empty",
  "findings": [
    {"path": "README.md", "line": 12, "rule": "stale_path", "confidence": "high",
     "summary": "links docs/setup.md, which is not in the repo", "fix": "point it at INSTALL.md"},
    {"path": "CLAUDE.md", "line": 8, "rule": "contradiction", "confidence": "medium",
     "summary": "says to push to main; AGENTS.md forbids it",
     "cites": [{"path": "CLAUDE.md", "line": 8}, {"path": "AGENTS.md", "line": 31}]}
  ]
}
```

- `path` is relative to the project; `line` is 1-based, 0 for the whole file.
- `confidence` is `high`, `medium`, `low` or `doubt`.
- `contradiction` and `duplicate_rule` need `cites` with at least two entries.
- `fix` is optional advice in one line. It is not applied.
- `save` adds the commit, the time and the sha256 of every cited file. `factory audit show`
  marks the file stale when one of them changes.
