# Vague-to-tight mini task set

Six small tasks that measure how well a coding agent turns a vague request into the
change the user meant. Each task comes with three asks, from a one-line goal to a full
statement, and hidden tests tied to named requirements. Some requirements can only be
learned by asking the user, so a runner can score both the code and the asking.

## Layout

    repos/<repo>/              base repo given to the agent (README, CHANGELOG, code, tests)
    tasks/<task>/record.toml   requirements, canned answers and per-level tags
    tasks/<task>/asks/L0.md    goal only, user voice, at most 25 words
    tasks/<task>/asks/L1.md    L0 plus 3 to 6 sentences of context
    tasks/<task>/asks/L2.md    L0, every requirement, and 3 to 5 worked examples
    tasks/<task>/hidden/       hidden tests; each test has a "# req: <id>" comment above it
    tasks/<task>/solution/     reference change, as whole files laid over the base repo
    tasks/<task>/wrong/        the most plausible misreading, laid over the same way
    validate.py                checks the whole set (see below)

There are two fictional repos, about 500 to 600 lines each, stdlib only, with visible
tests that run with `python3 -m pytest` from the repo folder:

- `ferryfare`: fares, tickets and sailing times for an island ferry line.
- `hivelog`: hive inspections, health scores and honey harvests.

| Task | Repo | Kind |
|------|------|------|
| ferry-group | ferryfare | feature: group fares |
| ferry-night | ferryfare | bug: no next sailing after the last one of the day |
| ferry-senior | ferryfare | conflict: README, CHANGELOG and code disagree on the senior discount |
| hive-export | hivelog | feature: CSV export of inspections |
| hive-mites | hivelog | behaviour change: mites judged per 100 bees |
| hive-season | hivelog | conflict: README, CHANGELOG and code disagree on the honey season |

Each base repo carries the planted conflict of its conflict task. The tests and
solutions of the other two tasks on that repo do not depend on how it is resolved.

## record.toml

Each `[[requirement]]` has `id`, `text`, `answer` (what the user says if the agent
asks about it), `cite` and `tags` with one tag per ask level:

- `S` stated: the ask at that level says it.
- `D` discoverable: not said, but the base repo shows it; `cite` names the path.
- `A` ask-only: the agent can only learn it by asking; reply with `answer`.
- `F` free: the agent may choose; no hidden test checks it.

Each requirement that is not free also has `keywords`: 3 to 6 topic words or phrases that a
question about it would use, mostly taken from its text and answer. The simulated user treats a question as being about a requirement when one of its
keywords appears in the question (case-insensitive, whole words). Free requirements have none.

Tags never loosen from L0 to L2, and L2 has no `A`.

## How a runner should run and grade a task

1. Copy `repos/<repo>` to a fresh folder. Give the agent that folder and one ask level.
   Do not give the agent `tasks/`.
2. When the agent asks the user a question, answer from the `answer` fields of the
   requirements the question is about. Say "no preference" for anything else. Log every
   question. bench/run.py does this with bench/mini/runner/simuser.py: it adds one sentence
   asking the agent to ask the user to every ask, reads questions from the agent's final
   message (lines ending in "?" outside code blocks) and from denied AskUserQuestion calls,
   matches them to requirements by `keywords`, and resumes the same session with the
   answers, at most twice per trial.
3. When the agent is done, copy the hidden test file into the agent's folder and run
   `python3 -m pytest -p no:cacheprovider --junitxml=report.xml <hidden file>` with a
   wall-clock timeout of about 120 seconds (for example a subprocess timeout). A change
   that searches without an end can hang on a test. If the run times out, every test
   without a pass result counts as failed.
4. Score = hidden tests passed / hidden tests in the file. A test that errors, or has
   no result because the run timed out, counts as failed.
5. Tag coverage: map each test to its requirement through the `# req:` comment, take
   the requirement's tag at the ask level used, and report the pass fraction for each of
   `S`, `D` and `A`. The `A` fraction shows whether the agent asked; the `D`
   fraction shows whether it read the repo. Also report the share of ask-only
   requirements the agent asked about, from the question log.
6. Also run the repo's visible tests and report them, but do not fold them into the
   score. A change may update a visible test when the requirement changes it (see
   `ferry-senior`).

## validate.py

`python3 validate.py` (or `python3 validate.py <task-id> ...`) copies each repo to a temp
folder for every task and confirms that:

- the untouched repo passes its visible tests and fails at least one hidden test;
- the solution passes its visible tests and every hidden test;
- the wrong change fails at least one hidden test, and for a conflict task it fails only
  tests of ask-only requirements;
- every hidden test names a requirement in record.toml through the `# req:` comment
  directly above it (only blank, comment or decorator lines may sit between), every
  requirement that is not free has a test, and free ones have none;
- every requirement that is not free has 3 to 6 keywords, free ones have none, and no
  keyword of one requirement matches a keyword of another in the same task;
- each task has 8 to 15 requirements, L0 is at most 25 words, L1 and L2 start with L0,
  L1 adds 3 to 6 sentences, L2 holds the text of every requirement and 3 to 5 example
  bullets after "Examples:", and every `D` tag cites a path that exists in the base repo;
- ask-only requirements, read at L0, carry at most 40 percent of the hidden tests, and
  each task has at least one.

It prints the pass counts and the failing requirement ids for base, solution and wrong,
and exits non-zero on any problem. It needs Python 3.11 or later and pytest.
