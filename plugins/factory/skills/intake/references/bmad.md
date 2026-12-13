# Intake through BMad

Read this when BMad is installed in the project. BMad v7's product owner, Sofia (skill
`bmad-agent-po`), writes the requirements; the factory then freezes them (ARCHITECTURE.md AD-14).

## Is BMad installed?

BMad is installed when both hold:

- the project has a `_bmad/` folder at its root;
- the skill `bmad-agent-po` is in your skill list, or `.claude/skills/bmad-agent-po/SKILL.md`
  exists in the project.

If either is missing, BMad is absent. Write the ticket yourself from `ticket-shape.md`.
Do not install or set up BMad from intake; that is a separate choice for the director.

## Run Sofia

1. Invoke the `bmad-agent-po` skill with the ask, phrased as "make a ticket" for one story.
   Pass the intent entries you read in step 1 as its sources, so the story's criteria trace
   to them.
2. Let Sofia follow her own workflow and write the story into her ticket store. Answer her
   questions from the intent record and the code. When the intent record cannot answer one,
   that is an intent gap: go back to step 4 of the skill and park.
3. If Sofia stops with `HALT` or her setup command fails, report her output and write the
   ticket yourself from `ticket-shape.md`. Say in your report that BMad did not run.

## Place the ticket

Sofia's ticket store is a tree of initiative, epic and story files under her
`output_folder`. The factory reads one folder per ticket. Bridge the two this way:

- **Id:** the factory ticket id is the slug from step 2 of the skill. The run already exists
  under it, so do not rename it. Record the story's BMad reference in `source:`, with the
  story file's path: `<epic id>.<story id>` (for example `2.3`) for a story under an epic,
  or the story file's name without `.md` for a backlog story.
- **`ticket.md`:** if Sofia's `output_folder` is `.factory/tickets/<id>/`, her story file is
  the ticket; name it `ticket.md`. Otherwise write `.factory/tickets/<id>/ticket.md` in the
  shape of `ticket-shape.md`, set `source:` to the story file's path, and carry over its
  criteria as the Acceptance items without changing their meaning.
- Sofia's story file stays the BMad source of truth for her board. The factory ticket is what
  the loop builds and the verifier checks.

## Examples

Sofia writes criteria, not runnable cases. Write the `examples/` files yourself from her
criteria, following `examples.md`, one file per criterion or more.
