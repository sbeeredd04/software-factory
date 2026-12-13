# CLAUDE.md

Pointer file: the single source of contributor guidance is [AGENTS.md](AGENTS.md). Read it
first.

- [AGENTS.md](AGENTS.md): what this repository is and how to work in it
- [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md): the binding architecture contract
- [CONTRIBUTING.md](CONTRIBUTING.md): maintaining skills and the kernel
- [INSTALL.md](INSTALL.md): installing the plugins into a project

Reminders that are easy to get wrong:

- Never run the `claude`, `codex` or `cursor-agent` CLIs here, not even `--version`.
- Run `bash scripts/check.sh` before handing off any change, and report its real results.
- Change project state only through the `factory` CLI (`plugins/factory/bin/factory`).
- Never push directly to `main` and never force-push. Pull requests target `dev`.

Keep this file a pointer. When guidance changes, update [AGENTS.md](AGENTS.md) instead.
