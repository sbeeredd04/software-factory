# CLAUDE.md

Pointer file: the single source of contributor guidance is [AGENTS.md](AGENTS.md). Read it
first. It covers the repository map, the commands, the hard boundaries and the writing style.

- [AGENTS.md](AGENTS.md): what this repository is and how to work in it
- [docs/factory-v2/SPINE.md](docs/factory-v2/SPINE.md): the binding architecture contract
- [INSTALL.md](INSTALL.md): installing the plugin into a project
- [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md), [SECURITY.md](SECURITY.md), [NOTICE.md](NOTICE.md):
  conduct, security reporting, attribution

Reminders that are easy to get wrong:

- Never run the `claude`, `codex` or `cursor-agent` CLIs here, not even `--version`. Plugin
  evals, `claude plugin validate` and benchmarks run only in the isolated runner.
- Run `bash scripts/check.sh` before handing off any change, and report its real results.
- Change project state only through the `factory` CLI (`plugins/factory/bin/factory`).
- Never push directly to `main` and never force-push. Pull requests target `dev`.

Keep this file a pointer. When guidance changes, update [AGENTS.md](AGENTS.md) instead of
adding content here.
