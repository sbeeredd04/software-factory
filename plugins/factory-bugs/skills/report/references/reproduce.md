# Reproduce

Goal: the smallest input and the shortest path that show the bug on the current code.

## Pin down the claim

Write three lines for yourself before you touch code:

- **Steps:** what was done, in order.
- **Expected:** what should have happened, and why you think so (docs, a test, the intent
  record from `factory intent show`, or the developer's words).
- **Actual:** what happened instead: the error, the wrong value, the missing output.

If the expected behaviour is not stated anywhere and you cannot infer it from code, docs
or intent, that is the focused question for the issue. Do not guess it.

## Find the code path

1. Search for the error text, function names or route names from the report with Grep.
2. Read the code on that path. Note the version you are on with `git rev-parse HEAD`.
3. Read the existing tests near that code. Copy their style, fixtures and imports.

## Shrink

- Start from the reported steps. Remove one step or one input at a time and keep the
  removal if the bug still shows.
- Prefer calling the function directly over going through a server, a UI or the network.
- Replace external services with the project's existing fakes or fixtures. Never call a
  real external service from the check.
- Stop when every remaining step is needed.

## How many attempts

Try at most three distinct hypotheses about where the bug lives. For each one, note what
you tried and what you saw. If none shows the bug, stop and go to the "Cannot reproduce"
part of `issue.md`. Common reasons are a different version, configuration or platform;
list which of these you could and could not match.

## Next

Go to `failing-check.md` with the minimal steps.
