# Finding candidate principles

A principle is a lasting rule a reviewer could cite to accept or refuse a change. Leave out
conventions a linter already enforces unless the director asks.

## Where to look

Only what exists (use Glob):

- `README.md`, `CONTRIBUTING.md`, `AGENTS.md`, `CLAUDE.md`: "we always"/"we never" lines,
  review rules.
- Decision records: `docs/adr/`, `docs/decisions/`, `ARCHITECTURE.md`.
- Lint, type, test configuration and CI workflows: what every change must pass.
- `SECURITY.md` and dependency policy files.
- The director's remarks this session; quote them.

## Offer this one first

Who decides: what may code refuse, cap or force on its own, and what is left to the user or to the
product's own agent? With no active entry that answers it, offer a candidate, worded from what the
project already does. `factory:limits` reads every change against it. On the one project measured, a
single clear ruling served that reader as well as hundreds of recorded lines.

## Writing one

- One sentence, a rule not an example, in the project's words where possible.
- Name its source: file and line, or "you said, this session".
- Five to ten at most, the ones a reviewer would cite most.

## Leave out

- What an active entry already says. If one is close, offer a rewording as a change to it.
- Restatements of a factory principle; cite it by number.
- Secrets, personal names, emails and home paths: the intent record is tracked in git.
