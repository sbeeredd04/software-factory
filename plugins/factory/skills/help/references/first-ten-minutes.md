# First ten minutes

A director who has just installed the plugin, or asks where to start. Aim: in one short
exchange they know what the repo is, whether its checks run, and the one next step.

1. **Facts first.** From `factory diagnose`, say in at most four lines:
   - languages and package managers;
   - the test and lint candidates, each with its source file and line;
   - whether the factory is installed and healthy;
   - the harness: does a deny rule or a missing allow rule block factory or a check.
2. **Ask once to prove.** "May I run <commands> on HEAD to see whether they work? Each gets
   <timeout> seconds. When your checkout is clean they run in it, and every planted break is
   restored after; otherwise they run in a scratch copy." Wait for the answer.
   Unattended: skip this step and say that the commands are unproven.
3. **Prove.** On yes, run `factory profile prove` (add `--test` or `--lint` when the director
   named other commands). Read `recipe.commands`:
   - `proven`: it ran and counted tests (or the lint ran).
   - `broken`: exit 126 or 127, zero tests, or a missing script. Say which and why.
   - a `red` base: it runs but fails on HEAD. Say so; the factory gates against that base.
4. **Next step, one line.**
   - Not installed: `factory:setup` with the proven commands.
   - Installed, a broken command: `factory:audit` kind `setup`.
   - Ready: "Tell me what to build", which goes to `factory:start`.
5. **Offer the audits** in one line, without running them: setup, harness, instructions,
   comments, docs, deadcode. Each writes a report under `.factory/audit/` that git ignores.
