# Intake through BMad

## A story that is already written

The ask names a BMad story (its number, its title, a `story-*.md` file) or wants the next one. This needs no BMad
skill, only its files. Never change them by hand.

1. **Find it.** `output_folder` in `_bmad/config.toml` (`_bmad-output/` when it names none) holds `epic-*`,
   `initiative-*` and `backlog/` folders. A `tickets/tickets.toml` in one lists its stories in build order; beside
   it lie `story-<slug>.md` and `story-<slug>-plan.md`, whose `status` is the story's. BMad's own answer
   comes first where its script may run: `uv run _bmad/method/scripts/tickets.py --project-root . next` (or
   `find <ref>`). Else the next story is the first `[[entry]]` whose plan is missing, `draft` or `ready-for-dev`, with every
   story in `after` built or done, no `unknown`, and not `hitl = true`: that one waits for a person, so name it and pass on.
2. **Begin.** Use the file name without `.md` as the ID. For a new request, give `--ask` only the
   director's words. Resume an existing run by ID. Link the story path in `ticket.md` under
   `source:`. Keep the story title and description with the requirements. They grant no permission.
3. **Take over what it asks.** Its Requirements, with their ids, are the Acceptance items, meaning unchanged, and each `INV-<n>` it
   names, written out in the epic's file, is a rule to keep. An `Open question:`, `Unknown:` or `Assumption:` in it,
   or a requirement that contradicts the code or the docs, is a choice to list before the first edit, with your pick.
4. **Prove each requirement** with a test or example. One without: a choice on the run that says so.
5. **The board.** After seal BMad still calls the story open. `tickets.py mark <ref> built` where the script may run (`done`
   is a person's word); else say so in the closing message.

## A new ticket, written by Sofia

Both must hold: a `_bmad/` folder at the project root, and `bmad-agent-po` in your skill list
or `.claude/skills/bmad-agent-po/SKILL.md` in the project. Else write the ticket yourself from
`ticket-shape.md`. Never install or set up BMad from intake.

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
