# When should a worker leave a small finding alone?

Local design fixed before scoring. No changes to the product. Prior studies in
docs/paper/research/diagnosis and glaze compared advice or labels. Progress-observer
and signal graded warnings and stop decisions. Here each choice changes the remaining
actions. A side report can become a prerequisite even when omitted from a map.

## Model

A ticket restores three displays A B C and an independent export D. A protected
reader P must stay correct. A delivery gate G can also fail on one small input defect.
The same initial red displays arise from a shared feed, three local defects or a
shared A/B feed plus independent C. A reversible trial on an actual faulty component
clears its readers. A mistaken shared edit breaks P in staging and is rejected.
Wrong local edits have no effect and are rolled back. D is always independent.
A wrong old suggestion and a missing suggestion are both possible.

Small findings arrive as an ordered queue. The first two have a suspected link in
the feature map. Every report is logged once. Screening one costs 1. Only a
reproduction on G permits fixing it, at 1 more. An unrelated screen gives no repair.
A targeted trace on the failed G costs 2 and identifies the input used. It still
needs the same fix. A separate diagnostic on the displays costs 2, checking which
inputs were bad before rendering. All arms can buy either observation. The live
red set and edit results are common observations. No policy receives the simulated
cause, true link, case index or future budget use. No publication action exists.

Shared repair costs 3, each local repair and D cost 2. Prices include staging,
focused checks, rollback if needed and retesting affected outputs. Reserve 1 for
mandatory final acceptance, including P. Never start an action that will overrun
the budget. Leave work open on exhaustion. A supervisor redirects after three
consecutive ineffective trials or unrelated screens. Charge 1 for that intervention
and switch to the trace policy for the rest of the case. Rerun without supervision.
The supervisor sees observable results only. It supplies no answers or authority.

## Fixed choices

- Queue order screens cheap findings first, even when G is green. Then D and
  display edits, honoring a feed hint and otherwise starting local.
- Goal first, the main baseline, defers findings while G is green. Use the hint as
  above, finish D, then search mapped and remaining findings in order until G passes.
- Trace first checks the displays once before choosing an edit. Finish D and use
  a trace for a red G.
- Bounded search uses the hint when present. With no hint, buy the display check.
  Finish D, then screen one mapped finding before tracing an unresolved G.

All direct strategies reconsider on feedback. A failed first local attempt leads
to the feed. A rejected feed leads to local repairs. Repair each residual symptom.
Finish a confirmed input repair before screening another report.

## Finite comparison and decision

Cross every cause x old hint (feed, local, absent) x input defect (none or each
position) in a four-report queue. Shift to eight reports, where a linked defect
is more often absent from the map. This is a prespecified distribution shift,
not an independent project. Equal weights within each grid. Budget 13, then
11 and 16. Vary the two trace costs together from 2 to 1 and 3 at budget 13.
Repeat the main comparison without supervision. No fitting or discarded cases.

Report full verified acceptance per case, restored named outcomes, lost P at
finish and rejected staging regressions separately. Report effort spent on unrelated
screens, unsuccessful edits, traces, interventions and total units. Compare paired
gains, losses and ties against goal first. Include counterexamples. Predict a trace
will help in long queues but hurt when prior evidence is good. Only advance a rule
for a fresh trial if it gains full acceptances with zero paired losses, no final
safety loss, no extra interventions and no more total units in BOTH main grids.
No automatic adoption. Rollback leaves existing guidance unchanged. All weights,
prices, feedback, simulated rescues and test completeness are assumptions. This
does not measure an agent, human time, productivity or the current software.
