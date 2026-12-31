# Selecting a second failure for a focused investigation

Baseline e258748dc6bf28e370d06c800c05b42456583795. Freeze the script and this
protocol before the first measurement. From either checkout run
`python3 -B path/to/peer_cases.py` with Python 3.11. It uses the kernel parser
and handler with only run and intent reads supplied in memory. No host,
model, project state, prior trial or recorded user data enters the experiment.

The first scenario has one failed focus, a recovered peer on another
command, a compatible unresolved peer and one clean pass. Expect the
baseline to display the recovered peer with no comparison. Expect a
candidate to retain the focus, show the compatible peer and name the pass.

Score 22 synthetic scenarios once each. The first tests all 24 input
orders. The rest also run in reverse. These variations do not add samples.
Nine scenarios have a prespecified compatible pair of peer and pass.
Thirteen controls have no actionable comparison. A recovered focus requires
an unresolved peer. When the focus is unresolved, prefer a compatible
recovery. The passing ticket must cover the union of recorded failures.
Commandless examples require a commandless comparison.

A lead requires an unresolved repeat, the focused pair and a covering
pass. Examples alone and all-recovered comparisons earn no credit.
An unsupported lead counts as false and also misses a valid lead if
one was available. A compatible but lower-ranked choice loses preference.
Score the grade function against known hits, misses, false leads, abstentions
and preference losses before dispatch. Require fewer misses with none
introduced, zero false leads or preference losses, unchanged focused
control and global report digests, identical orders, read-only reports
and no synthetic command text exposed. Inspect per-case output too.

This measures selection on fixed synthetic histories. It cannot establish
prevalence, a shared cause, a better investigation or a delivery benefit.
