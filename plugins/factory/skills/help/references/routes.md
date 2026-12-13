# Routes

Read the ask, then the diagnose JSON. Pick the first row that matches.

| The ask | Route | Hand over |
|---|---|---|
| Build, fix, change, refactor, ship, "work on ticket X", "what's next" | `factory:start` | the ask word for word |
| Set up, install, repair, doctor, "add my test command" | `factory:setup` | the ask, plus `recipe` from diagnose |
| "Is this repo ready", "check my setup", "why do tests not run" | `factory:audit` kind `setup` | the ask |
| Permissions, hooks, settings, plugins, MCP | `factory:audit` kind `harness` | the ask |
| CLAUDE.md, AGENTS.md, "are my instructions right" | `factory:audit` kind `instructions` | the ask |
| Noise comments, TODOs, suppressions | `factory:audit` kind `comments` | the ask |
| Stale docs, broken links, README out of date | `factory:audit` kind `docs` | the ask |
| Dead code, unused functions or dependencies | `factory:audit` kind `deadcode` | the ask |
| Principles, values, "what does the factory care about" | `factory:principles` | the ask |
| Stack, framework or library choice | `factory:stack` | the ask |
| "What languages", "what test command", "is the factory installed" | answer from diagnose | nothing |

## Answering from diagnose

- `repo.languages` and `repo.package_managers`: what the repo is made of.
- `repo.candidates`: test and lint commands found, each with the file and line it came from.
  A candidate is a guess until `recipe.status` is `proven`.
- `recipe`: `missing` before the first prove; `broken` names the command and why;
  `stale` lists the input files that changed since the prove.
- `harness`: counts and key names. `check_commands_not_allowed` lists recorded checks that
  will prompt.
- `factory`: installed, healthy, faults, recorded checks, unattended.
- `audits`: saved reports with their finding counts; `stale` when a cited file changed;
  `incomplete` (with the `partial` reason) when the audit was saved without reading every file.
  When you cite an incomplete audit, say it is incomplete and give the reason.

## Ambiguous asks

Ask one question that splits the two likeliest routes, for example: "Do you want the factory
to fix the failing test, or to find out why the test command does not run?" The first goes to
`factory:start`, the second to `factory:audit` kind `setup`.
