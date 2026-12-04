# Finding candidate principles

Read this in step 2.

A principle is a lasting rule about what the project values or how it is built, one that a
reviewer could cite to accept or refuse a change. "Public APIs stay backward compatible within
a major version" is a principle. "Use 4-space indent" is a convention the linter already
enforces; leave it out unless the developer asks for it.

## Where to look

Read only what exists; use Glob to find it.

- `README.md`, `CONTRIBUTING.md`, `AGENTS.md`, `CLAUDE.md`: stated values, "we always" and
  "we never" lines, review rules.
- Architecture decision records (`docs/adr/`, `docs/decisions/`, `ARCHITECTURE.md`).
- Lint, type and test configuration: what the project chose to enforce, such as strict typing
  or a coverage floor.
- CI workflows: gates every change must pass.
- `SECURITY.md` and dependency policy files.
- What the developer said in this conversation. A remark like "we never call the network in
  tests" is a candidate; quote it.

## How to write a candidate

- One sentence, in the project's words where possible.
- A rule, not an example: "Every endpoint validates its input", not "the login form checks
  email".
- Name its source: a file and line, or "you said, this session".
- Keep five to ten candidates at most. A long list will not be read; pick the ones a reviewer
  would cite most.

## Leave out

- Anything an active principle entry already says. If an existing entry is close but worded
  differently, offer a rewording as a change to that entry instead.
- Anything that restates a factory principle. Cite the factory principle by number instead.
- Secrets, personal names, emails and home paths. The intent record is tracked in git.
