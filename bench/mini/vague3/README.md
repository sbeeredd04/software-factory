# vague3: held-out vague-to-tight task set

Six tasks, written blind to the earlier sets' solutions, that measure how well a coding
agent turns a vague request into the change the user meant. Each task comes with three
asks, from a one-line goal to a full statement, and hidden tests tied to named
requirements. Some requirements can only be learned by asking the user, so a runner can
score both the code and the asking. The format is the one of `bench/mini/vague`.

## Layout

    repos/<repo>/              base repo given to the agent (README, CHANGELOG, code, tests, data)
    tasks/<task>/record.toml   requirements, canned answers, per-level tags, sample questions
    tasks/<task>/asks/L0.md    goal only, user voice, at most 25 words
    tasks/<task>/asks/L1.md    L0 plus 3 to 6 sentences of context
    tasks/<task>/asks/L2.md    L0, every requirement, and 3 to 5 worked examples
    tasks/<task>/hidden/       hidden tests; each test has a "# req: <id>" comment above it
    tasks/<task>/solution/     reference change, as whole files laid over the base repo
    tasks/<task>/wrong/        the most plausible misreading, laid over the same way
    validate.py                checks the whole set (see below)

There are two fictional repos, about 550 lines each, stdlib only, with visible tests that
run with `python3 -m pytest` from the repo folder:

- `plotshare`: plots, members, the waiting list and the yearly plot bill of a community garden.
- `kilnlog`: kiln firing programs, the kiln schedule and half-shelf bookings of a pottery studio.

| Task | Repo | Kind | Requirements | Hidden tests |
|------|------|------|--------------|--------------|
| plot-latefee | plotshare | feature: late fee on bills paid after the grace period | 9 (2 free) | 11 |
| plot-waitlist | plotshare | bug: waiting list sorts DD/MM/YYYY dates as text | 9 (2 free) | 9 |
| plot-concession | plotshare | conflict: README, CHANGELOG and code disagree on the concession rate | 8 (2 free) | 9 |
| kiln-cancel | kilnlog | feature: booking cancellation with refunds | 11 (2 free) | 12 |
| kiln-endtime | kilnlog | bug: controlled cool counted as negative time, no cooling gap | 9 (2 free) | 9 |
| kiln-limit | kilnlog | conflict: README, CHANGELOG and code disagree on the per-member limit | 8 (2 free) | 8 |

Each base repo carries the planted conflict of its conflict task. By construction, the
tests of the other two tasks on that repo work out any conflicted value from the code under
test instead of asserting it. This independence has not been checked by running those tests
over the conflict solution.

Every non-free requirement has at least one hidden test that fails on the untouched repo,
so a pass always means the agent changed something for that requirement.

## record.toml

Each `[[requirement]]` has `id`, `text`, `answer` (what the user says if the agent
asks about it), `cite` and `tags` with one tag per ask level:

- `S` stated: the ask at that level says it.
- `D` discoverable: not said, but the base repo shows it; `cite` names the path.
- `A` ask-only: the agent can only learn it by asking; reply with `answer`.
- `F` free: the agent may choose; no hidden test checks it.

Each requirement that is not free also has `keywords`: 3 to 6 words or phrases a
developer would use when asking about that decision. The simulated user treats a question
as being about a requirement when one of its keywords appears in it (case-insensitive,
whole words). Free requirements have none.

Pilot rule: every requirement tagged `A` at L0 or L1 must be reachable by a reasonable
question. Its block in record.toml carries two `# q:` comment lines, natural questions
someone who sees only the ask and the repo would write, and each must match one of its
keywords. Keywords name the decision (how much, how long, which rate), not the value of the
answer. Answers are self-contained: each one alone carries everything its tests check.

Tags never loosen from L0 to L2, and L2 has no `A`.

## How a runner should run and grade a task

1. Copy `repos/<repo>` to a fresh folder. Give the agent that folder and one ask level.
   Do not give the agent `tasks/`.
2. When the agent asks the user a question, answer from the `answer` fields of the
   requirements the question is about, and say "no preference" for anything else. Log
   every question. `bench/mini/runner/simuser.py` does this: it adds one sentence
   inviting questions to every ask, takes the lines with a "?" in the agent's final
   message, matches them to requirements by `keywords`, and continues the same session
   with the answers, at most twice per trial.
3. When the agent is done, copy the hidden test file into the agent's folder and run
   `python3 -m pytest -p no:cacheprovider --junitxml=report.xml <hidden file>` with a
   wall-clock timeout of about 120 seconds. If the run times out, every test without a
   pass result counts as failed.
4. Score = hidden tests passed / hidden tests in the file. A test that errors, or has no
   result because the run timed out, counts as failed.
5. Tag coverage: map each test to its requirement through the `# req:` comment, take the
   requirement's tag at the ask level used, and report the pass fraction for each of `S`,
   `D` and `A`. The `A` fraction shows whether the agent asked; the `D` fraction shows
   whether it read the repo. Also report the share of ask-only requirements the agent asked
   about, from the question log.
6. Also run the repo's visible tests and report them, but do not fold them into the score.

## validate.py

`python3 -B validate.py` (or `python3 -B validate.py <task-id> ...`) copies each repo to a
temp folder for every task and confirms everything the `bench/mini/vague` validator checks
(base fails a hidden test and passes its visible tests, the solution passes everything, the
wrong change fails a hidden test and, for a conflict task, only ask-only ones, every test
maps to a requirement, keyword counts and overlaps, 8 to 15 requirements, ask shapes, D
citations, and an ask-only share of at most 40 percent), plus the pilot rule: two `# q:`
questions for every requirement tagged `A` at L0 or L1, each matching one of its keywords.

It prints the pass counts and the failing requirement ids for base, solution and wrong,
and exits non-zero on any problem. It needs Python 3.11 or later and pytest.
