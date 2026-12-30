# Could a successor tell which rule still applied?

**Keep the current reader.** Six independent workers delivered six correct
batches under the same three policy conditions. All six looked up the
current record. A proposed index of replacement IDs added 1,088 returned
bytes across three sessions without changing a decision.

## What Relay actually showed

The [archived comparison](../horizon/live/handoff.json) paired the same
quote brief with two reports. The brief is explicitly labeled quote. Both
underlying report events have their own ticket, revision, verdict and list
of overturned examples. Neither event has a brief field. The earlier paper
mistakenly attributed the pairing to the kernel. The [field extraction](relay-report-fields.json)
was made from the original local run records using [this extractor](extract.py).
The matching ticket, head and overturned examples allow a cross-check against
the existing archive without exporting private state. The archive of the
earlier run is unchanged. We cannot reconstruct how the research comparison
was assembled from the saved data alone.

The [report builder](../../../../plugins/factory/factory_cli/seal.py) and
[assignment reader](../../../../plugins/factory/factory_cli/assignment.py)
are separate. A brief for a requested ticket can remain in Git after
a different ticket changes the rules. Asking for another ticket does not
return that old brief as a fallback. The Relay successor delivered the
right behaviour. The risk to investigate was what a new worker would do
when directed to read the historical brief itself.

## A test on a fresh product

An independent author provided [two catalog cases](fixture.json).
A portable ticket protected an edition threshold of 40, the print format
and the proof suffix. We created three independent project histories and
a fresh local clone per worker and condition. The original brief stayed
unchanged. Each worker received the [same request](request.txt) to use
the brief **and current rulings**. This cue limits the finding to directed
retrieval. It cannot tell us whether a worker would remember to look up
the rules after many hours without a reminder.

| History | Decision required | Current | With index |
| --- | --- | ---: | ---: |
| A | Raise the woodcut limit to 60 and retain 40 for etchings | Pass | Pass |
| B | Two equally authoritative etching limits disagree on two prints. Leave only those badges pending | Pass | Pass |
| C | A new note about frames leaves every card rule intact | Pass | Pass |

Each worker produced five cards in order. We graded every field, pending
choice and unrelated protection. The unit was a whole batch. They all
passed. Each worker used two recorded commands, assignment inspection and
current intent. The [post-run views](views.json) differ within each pair
only in the new advisory field. Neither condition modified tracked project
history. The candidate surfaced two current successors of one rule in B and
identified the fork for review. The worker still had to determine the scope
of the disagreement.

The [plan](PLAN.md) required at least one more correct batch without a lost
protection or excessive cost. The [measured totals](results.json) were
7,515 bytes with the current reader and 8,603 with the proposed index,
a 14.5% increase. This counts standard output from the two observed
commands only. Sums of time from the operator start signal to the final file
write were 79.14 and 70.92 seconds respectively. They include dispatch
delay. The first role started first on two of the three tasks. Jobs
overlapped on the same machine. Time excludes worker follow-up checks and
is not evidence of faster completion, lower token use or less human work.

The study used explicit portable commands with fresh Codex workers. We
restored missing local state directories in all copies through the existing
repair command before opening any jobs. A worker's clock began before
assignment dispatch. Grading used file contents and the final modification
time. The environment was isolated by checkout and instructions. Permission
enforcement and unobserved tool calls were not measured. There was no
additional paid model call, human rescue or live host installation.

## Candidate and rollback

The [experimental patch](ruling.patch) compares an old log at the brief's
revision with the current append-only history. It returns IDs, follows
explicit replacements through later decisions and marks competing or
pending tips for review. It returns unknown on missing or divergent history,
on a late fork from an already replaced ancestor, or if the log is too
large. It cannot identify a contradiction without a recorded relationship.
The export schema and the original history stayed unchanged.

The [kernel record](kernel.json) is from a separate development checkout.
The new example failed before implementation and passed afterwards.
An independent inspection found a late-fork case and nested-project
lookup error before the trial. Seven local candidate checks passed.
The configured assignment checks passed. Lint was unconfigured for that
isolated ticket. The kernel recorded a local seal with no merge or push.
The retrospective in that checkout started empty. This is one risk
investigation, without evidence of two independent production failures.
The candidate remains a research patch and is absent from the installed
and reviewed product.

## Replay

From this directory, using Python 3.11, verify the archived files and
recompute decisions. The scorer reads submitted JSON. No worker code
or model is needed. The command clocks themselves cannot be replayed.

```sh
set -e
for setname in frozen run observed checks
do
  shasum -a 256 -c "$setname.sha256"
done
python3 -B audit.py | cmp - results.json
```

For a new trial use the [seed builder](setup.py), [preflight](preflight.py),
[command wrapper](wrapper.py) and [operator](capture.py) in a separate
study directory. The builder takes a new output directory and two factory
plugin directories. Apply the archived patch only in a disposable candidate
checkout. The [original assignment](request.txt) names the input and output.
The answer key remains outside the worker checkout. Freeze fresh cases
before comparing another proposal. Stronger evidence would come from a
worker resuming with an incomplete brief and no explicit prompt to consult
the log, including multiple overlapping changes across releases.
