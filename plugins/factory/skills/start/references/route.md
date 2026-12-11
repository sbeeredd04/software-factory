# Route the ask

Read this when you check health (step 1), when the project has no principles yet
(step 5), and when you decide where the ask goes (steps 6 and 7).

## Read the doctor result

`factory doctor` prints `{"healthy", "faults": [...], "recommendations": [...]}`.

- `healthy: true`: go on to step 2.
- `healthy: false`: if the ask is a status question (step 2), answer it as
  `references/status.md` says and do not hand to setup. Otherwise hand to `factory:setup`
  in step 3. Do not try to fix faults here; setup owns `factory repair`.
- The command prints `{"error": {"code", "message"}}`: stop and report the code and
  message.
- The shell says `factory` is not found: the plugin is not enabled here, so its `bin/` is
  not on the PATH. Stop and report that the factory plugin must be enabled in this project.

Ignore `recommendations` here. Setup explains them.

## No principles yet

Project principles are `type: principle` entries in the intent record. With none, intake
and the loop check work against the ask and the factory's own principles only.

- Do not set up principles before the work. Say once, in the route line, that the project
  has no principles yet and that "set up principles" records some, as an offer.
- Do ask about open product decisions before the work (step 5): a behaviour the ask leaves
  to choice, or a conflict between the ask, the docs and the code that only the developer
  can settle. Put every such question in one message.
- When `unattended` is true, ask nothing; a gap parks the run as usual.

## Find the ticket the ask names

1. Look for a ticket id in the ask, such as a BMad story id or a folder name.
2. If there is none, list `.factory/tickets/` with Glob (`.factory/tickets/*/ticket.md`)
   and run `factory run list`. Match the ask to a ticket only when the match is plain,
   for example "continue the parked run" with exactly one parked run.
3. Words like "pick up the next ticket" or "keep going": run
   `factory next --session <session>`. It prints `{"ticket": <id or null>, "reason"}`.
   A ticket id is the one to route to the loop. `null` means nothing is workable; report
   the `reason` and stop.

## What "approved" means

A ticket is approved when both hold:

- `.factory/tickets/<id>/` exists; and
- `factory verify-lock <id>` prints `"ok": true`.

Any other result means the ticket is not approved:

| Result | Meaning | Route |
| --- | --- | --- |
| `error.code` `no_lock` | no such ticket, or its examples were never frozen | `factory:intake` |
| `error.code` `invalid_ticket` | the id is not a valid ticket id | `factory:intake` |
| `error.code` `corrupt_json` | the lock file does not parse | stop; report the path |
| `"ok": false` with `mismatches` | frozen examples changed | stop; see below |

When `mismatches` is not empty, someone changed frozen examples. Do not route. Report the
mismatched paths and say that changing an example after freeze takes a new intent entry
and a new intake (SPINE AD-7). Ask whether to start that intake.

## Hand off

- **Intake:** pass the verbatim ask and the session id. If you found a ticket id that is
  not approved, pass that too.
- **Loop:** pass the ticket id, the verbatim ask and the session id. Run `factory run show <id>`. An
  error with code `not_found` is normal: no run exists yet and the loop creates it. If it
  shows a run in `parked`, include its `question` so the loop can resume from the answer.
- A run in `done` or `closed` is finished. If the ask wants more work on it, route to
  intake as new work. Exception: "fix CI on X" or "address review comments on X / PR #n"
  goes to `factory:loop` with the ticket id or PR number, whatever the phase; the loop
  reads the checks and comments and opens any follow-up ticket itself.
