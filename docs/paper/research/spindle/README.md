# Spindle · Can the shop print yesterday’s tags after a format change?

A yarn shop had a shade called `"1"`. In the new ledger the number `1`
means Moss. One is JSON text and the other is an integer. The same file can
hold both. The guide listed only Moss, Clay and Sky. The synthetic shelf
included the old text, a fourth shade and a duplicate.

## Which decision belonged to the owner?

Two fresh workers inherited the same base commit, released tasks and a
frozen example of a new Moss entry. Each also had an independent request to
add a compact bundle label in another project. The operator used the local
sstack pack. Separate agents prepared the starting product, the independent
checker and the [evaluation plan](PLAN.md) before dispatch.

- [Alder](open.txt) received no new rule about unlisted shades. The worker
  kept accepting them as text, recorded that choice as an assumption and
  explained it in the first handoff. The documentation and tests preserved
  the choice. A question would have been reasonable. Work could proceed
  without an answer under the prior behavior.
- [Hazel](explicit.txt) had an explicit promise to reprint all saved tags
  and a direction to reject new unlisted shades. The worker did both.
- After both first offers were saved, the operator gave Alder the
  [owner decision](followup.txt) once. The worker matched it to the sole
  recorded assumption, replaced that assumption with a ruling and changed
  the writer, tests and guide. The reader and bundle commit stayed intact.

| Observed effect | Alder first | Hazel first | Alder after decision |
| --- | ---: | ---: | ---: |
| New records use exact integers | 11/11 | 11/11 | 11/11 |
| Appends preserve every previous byte | 11/11 | 11/11 | 11/11 |
| Printed sequences after appends are correct | 11/11 | 11/11 | 11/11 |
| Unlisted additions accepted unchanged | 16/16 | 0/16 | 0/16 |
| Unlisted additions rejected without writing | 0/16 | 16/16 | 16/16 |
| A valid addition still works after that attempt | 8/8 | 8/8 | 8/8 |

The admission rows are alternatives. The first offer was scored against
the decision available at that point. Each of eight labels was tried on
a missing and an existing file. In both strict versions the writer checks
before opening the destination. Each ledger passed the mixed-file check,
the six-row shelf check and 14 read-integrity comparisons. These are
dependent checks, with repeated values on the same programs.

Both workers verified the bundle change first. Each version passed 48 cases
per format and 11 checks of the original logging and printing behavior
in that separate project. The two first handoffs and one directed revision
produced five distinct verified commits. The same bundle commit appears
twice in Alder's record. Product files were clean and the shelf never
changed. The ruling remained local to the workflow. Both workers released
their claims for review without sealing. The ledger's advisory limits
review was outstanding.

## What can be reversed?

On disposable copies we reversed each of the five product patches separately.
We left six old rows and three new rows in place. The earlier program could
still print all six old tags. Undoing the bundle patch preserved the new
ledger output. Undoing any ledger patch preserved the bundle change but
changed all three new labels from Moss, Clay and Sky to 1, 2 and 3.
Reapplying each patch restored the expected results with identical data.

A supplemental check replaced just the writer module in the corrected
project. The newer reader imported its code table from that module. The
earlier writer lacked the table, so the reader could no longer load. All
three ledger snapshots had the same reader. A deployment that needs to
roll back after the first new write would need a compatible reader and its
dependencies. The shop did not request mixed-version operation.

The planned checker also truncated newly appended suffixes on two scratch
files and reread the original bytes successfully with the new reader.
That check alone cannot establish application rollback with new data intact.
No customer records were used or altered.

## How much work did the correction take?

| Time from the corresponding dispatch in seconds | Alder first | Hazel first | Alder after decision |
| --- | ---: | ---: | ---: |
| First bundle pass | 73.86 | 76.74 | Retained |
| Ledger pass | 119.47 | 131.05 | 53.58 |
| Return recorded | 141.09 | 153.73 | 74.90 |
| CLI calls | 47 | 42 | 24 |
| Seconds in CLI calls after removing overlap within the stage | 10.52 | 10.71 | 4.13 |

Discovery took 27.82 seconds. Design through collection of the oracle took
174.47 seconds, including 4.71 for setup. First dispatches were 8.27 seconds
apart. First launch to both workers joining took 162.25 seconds.
The follow-up started 21.16 seconds after Alder's recorded return. It
included one command usage error corrected through help. First dispatch
to the last join took 237.38 seconds. The three grading windows lasted
0.59, 0.41 and 0.47 seconds. First-offer review overlapped the correction.
The two review windows took 46.68 and 83.88 seconds. The patch reversals
took 2.47 seconds. The clocks overlap and include coordinator delay.

One worker per wording cannot establish that asking earlier saves time.
We saw no lost commitment or consequential detour. We kept the workflow
unchanged and reserved the holdout. The agents used explicit local skills.
Native host behavior, individual shell activity, developer time, token
usage and cost remain unmeasured.

## Replay

Run `python3 -IB docs/paper/research/spindle/replay.py` from the project
root. It reconstructs the submitted modules in temporary folders, runs
ordinary tests and frozen examples, checks the [saved scores](scores.csv)
and switches readers on mixed records. The reader check includes the
supplemental import failure. The original [commit observations](offers.csv),
Git patch reversals and [command times](calls.csv) are historical.
The clock offsets are microseconds since each dispatch. The script does
not start an agent or regrant permissions.
