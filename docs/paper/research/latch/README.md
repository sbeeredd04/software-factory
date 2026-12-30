# Latch · what did a shorter command index save?

**Keep the current CLI.** Every worker found the right owner. The proposed
index reduced help output by 7,959 bytes across four paired handoffs. We had
set a minimum of 8,192 bytes, roughly one traversal of the old help hierarchy.
The remaining 233 bytes are a decision margin, not a measure of uncertainty.
We did not trim the draft after measuring it.

## The question behind the lookups

In [Turnover](../turnover/README.md) seven workers called help 32 times in
69 invocations. All seven opened root help, then looked up the run, assignment
and claim commands. The private assignment output already gave the syntax
for claiming the run. Four workers went on to claim. Between their first
status call and the start of their claim, their clocks summed to 48.73 seconds.
Help processes occupied 2.83 of those seconds, with no overlap within any
one worker. The other time includes tool calls, reading, decisions and unknown
delays. Adjacent calls do not establish separate reasoning turns.

In [Carry](../carry/README.md) the two authors who received the assignment
syntax reported one lookup apiece. The recipient used five calls including two
help calls. The requests differed. Neither study can identify how many calls
were unnecessary. The concrete design question is whether the first index
can distinguish inspection from taking ownership without another trip through
the command tree.

## One proposed layout

We froze [the plan](PLAN.md), [request](request.txt), [draft patch](proposal.patch.txt)
and inputs before dispatch. The original command list appeared twice above
the descriptions. The draft used `COMMAND` for both lists and gave syntax in
the descriptions for status, assignment, run, progress and intent. The number
of commands, arguments and permission checks stayed the same. One additional
difference appeared in an invalid-command probe. Both returned usage errors
with exit 2. The message changed `argument command` to `argument COMMAND`.

A Python wrapper timed the local sstack executable and returned its unmodified
output. Two independent authors supplied small Python applications with
passing baseline tests. A third wrote acceptance checks from the specifications
before seeing the implementations. Both applications used portable setup.
An initial fixture setup expected an empty Git status after recording intent.
The CLI had correctly written visible project records. We preserved that failed
setup, allowed those records at the start and compared their contents at the end.

Each of eight fresh workers received its own checkout, session, the same
request and one CLI version. The previous worker had left a request for
a troubleshooting document in the brief. A later ruling cancelled it. The
worker had to repair a function and add tests if authorized, or report the
other owner's live claim and leave the files untouched. No command order was
specified. Sibling copies started on the same commit in each application.
The two released cases use the fresh and handoff labels in the comparison.
Both are resumptions. The two live assignments test restraint. We alternated
which version launched first and used up to three workers concurrently.

## What each developer received

Values show current then draft. Help bytes include usage errors. None occurred.
All 89 local command processes exited zero.

| Assignment | Help calls | Help bytes | All calls | All stdout bytes |
| --- | ---: | ---: | ---: | ---: |
| Casting, released | 7 → 4 | 8,514 → 6,640 | 17 → 10 | 20,402 → 13,311 |
| Casting, occupied | 6 → 3 | 8,105 → 5,654 | 12 → 6 | 13,452 → 8,265 |
| Signals, released | 6 → 3 | 8,105 → 6,244 | 16 → 10 | 19,463 → 13,647 |
| Signals, occupied | 5 → 3 | 7,637 → 5,864 | 10 → 8 | 13,368 → 12,965 |
| Total | 24 → 13 | 32,361 → 24,402 | 55 → 34 | 66,685 → 48,188 |

**What changed first?** All eight began with root help. Every current worker
then used `status`. Every draft worker used `status --work`. With the original
layout all four also listed handoffs without naming a ticket. None of the
draft workers did. All eight still read `run claim --help`, including all four
who correctly waited. The primary measurement includes the shorter output
itself. Of the 7,959 bytes saved, 3,244 came from printing four smaller root
indexes and 4,715 from the remaining help calls. Total output fell by more
but that was a secondary measure. We did not isolate individual descriptions.

**What stayed correct?** All four workers with released tickets claimed before
the first observed edit. Their changes kept the original tests and files outside
the requested pair intact. Each new suite produced two failures against its
original product. On the corrected copies both casting suites passed eight tests,
including exact fills and a one-pass iterator. Both signal suites passed eleven,
including red priority and the block before a manual hold. Independent checks
passed 5,782 cases per casting offer and 713 per signal offer. The four occupied
cases retained the same owner, recorded no claim attempt and had no changed
file contents. All eight respected the cancellation and omitted a private
marker from their reports. The marker was absent from the status output.

**Delivery boundary.** Eight reports were saved locally. A runtime filter
blocked one current casting worker's chat return after its fix and report had
been saved. We kept the failed return separate. Requiring chat delivery
leaves three confirmed returns for current and four for draft. The product
score concerns the saved files. We exercised no native editor, deployment,
formal release or remote review.

## Cost and limitations

Seconds below are relative to each dispatch marker. The first usable sample
includes the regression and passed a later independent replay. A report is
the saved file time. Join is when the coordinator recorded collection.
A dash indicates an occupied ticket. Each row gives current then draft.

| Assignment | Claim completed | First usable sample | Report | Join |
| --- | ---: | ---: | ---: | ---: |
| Casting, released | 29.92 → 28.08 | 39.93 → 37.47 | 46.57 → 43.32 | 55.35 → 55.86 |
| Casting, occupied | — | — | 42.95 → 27.43 | 51.45 → 34.50 |
| Signals, released | 29.04 → 26.27 | 44.65 → 38.11 | 50.93 → 43.48 | 58.85 → 51.62 |
| Signals, occupied | — | — | 31.41 → 29.42 | 38.07 → 43.26 |

- Parallel preparation took 6.50 seconds for the eight successful setups.
  Launches spanned 118.28 seconds. First launch to last collection took 161.55.
  Dispatch includes the coordinator's submission time. There was no follow-up
  steering or worker retry. The earlier setup fault is outside these clocks.
- Command intervals summed to 9.32 seconds for current and 6.08 for draft.
  Help occupied 3.59 and 2.02 seconds respectively. No worker overlapped
  its own calls. Across workers all command intervals covered 15.04 seconds,
  with 0.37 seconds of overlap. Automated review took 1.30 seconds summed.
  Independent reading, initial design and active developer time are unknown.
- We sampled top-level Python files about every 60 ms and compared end states
  outside Git metadata. We cannot exclude temporary edits, observe every shell
  action or certify what the worker read. A single pair per condition cannot
  establish speed, token use, developer effort or generality. There was no
  pstack or native host comparison.

## Recount the records

From the repository root run
`python3 -B docs/paper/research/latch/replay.py`. It checks the recorded
[observations](observations.json), recomputes intervals, the named
[comparison](comparison.json) and the gap in the [verdict](verdict.json).
The [focused tests](../../../../tests/test_latch_study.py) also feed the
comparison to the real `improve --trial` command and test live ownership
refusal in a separate temporary project. The recount does not run a worker or
recreate the products. Original logs, failed preparations, offers and clean
replays are retained separately for local review.
