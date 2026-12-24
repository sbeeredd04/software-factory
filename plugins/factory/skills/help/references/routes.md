# Routes

Pick the first row that matches. Hand over the ask word for word; `factory:setup` also gets `recipe` from diagnose.

| The ask | Route |
|---|---|
| Build, fix, change, refactor, ship, "work on ticket X", "what's next" | `factory:start` |
| Set up, install, repair, doctor, "add my test command" | `factory:setup` |
| "Is this repo ready", "check my setup", "why do tests not run" | `factory:audit` kind `setup` |
| Permissions, hooks, settings, plugins, MCP | `factory:audit` kind `harness` |
| CLAUDE.md, AGENTS.md, "are my instructions right" | `factory:audit` kind `instructions` |
| Noise comments, TODOs, suppressions | `factory:audit` kind `comments` |
| Stale docs, broken links, README out of date | `factory:audit` kind `docs` |
| Dead code, unused functions or dependencies | `factory:audit` kind `deadcode` |
| Principles, values, "what does the factory care about" | `factory:principles` |
| Split work into stacked pull requests, restack, merge order | `factory:stack` |
| Framework or library choice | `factory:start` |
| "What languages", "what test command", "is the factory installed" | answer from diagnose |

## Answering from diagnose

- `repo.candidates` carry source file and line; each is a guess until `recipe.status` is `proven`.
- `harness.check_commands_not_allowed`: recorded checks that will prompt.
- An `audits` entry `incomplete` (with the `partial` reason): when citing it, say it is incomplete and why.
