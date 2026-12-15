# Intake through BMad

## Is BMad installed?

Both must hold: a `_bmad/` folder at the project root, and `bmad-agent-po` in your skill list
or `.claude/skills/bmad-agent-po/SKILL.md` in the project. Else write the ticket yourself from
`ticket-shape.md`. Never install or set up BMad from intake.

## Run Sofia

1. Invoke `bmad-agent-po` with the ask phrased as "make a ticket" for one story, passing the
   intent entries from step 1 as sources.
2. Answer her questions from the intent record and code; one they cannot answer -> park (step 4).
3. She stops with `HALT` or her setup fails -> report her output, write the ticket yourself
   from `ticket-shape.md`, and say BMad did not run.

## Place the ticket

- **Id:** keep the slug from step 2; do not rename the run. Put the story's reference in
  `source:` with its path: `<epic id>.<story id>` (e.g. `2.3`) under an epic, or the story
  file's name without `.md` for a backlog story.
- **`ticket.md`:** Sofia's `output_folder` is `.factory/tickets/<id>/` -> her story file is the
  ticket; name it `ticket.md`. Otherwise write `.factory/tickets/<id>/ticket.md` per
  `ticket-shape.md`, `source:` = the story path, her criteria as Acceptance items with
  meaning unchanged. Her story file stays her board's source of truth.
- **Examples:** she writes criteria, not runnable cases. Write `examples/` yourself per
  `examples.md`, at least one file per criterion.
