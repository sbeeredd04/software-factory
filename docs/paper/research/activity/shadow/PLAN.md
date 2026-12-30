# Can an activity signal be checked against independent observations?

**Hypothesis.** For an operator who knows which files bear on the current
criterion, comparing their contents and run evidence across successive
continuations can expose two repeated failure modes. An unrelated file
changes, or its timestamp changes while its bytes stay the same. Neither
should count as fresh evidence about the criterion. A comparable successful
control is a byte change to the requested file. This study uses a local
development script in observation mode. It cannot start, stop or redirect
a worker and cannot mark work as complete.

Freeze before writing the script. Use a fresh isolated run per phase
(build and verify), single owner, one explicit criterion and a known
relevant source. Exercise the unchanged Stop command between observations.
Compare with and without the shadow reader on the same sequence on fresh
projects. Use five unrelated edits and five timestamp-only updates per
phase, including timestamp changes to the watched file. Change watched
bytes twice, keeping the same size. Also send a job start, a corresponding
terminal receipt and a repeated read with no change. Compare the actual
hook outputs, phases, attempts, run histories and checkout. Preserve all
existing safeguards. Keep data in memory and emit only classifications.

Require identical Stop decisions, and surface every irrelevant continuation
as no new evidence in the declared scope. Separate a changed file, a job
that still needs checking, a reported job result and changed verification
or direction. No signal authorizes retry. Check missing observations, a
changed owner or context and malformed evidence separately. Protect the
case where reading alone produced a new refutation. Preserve that claim
for inspection without labeling it verified.

An omitted dependency outside the declared paths and an investigation
without a note are deliberate challenges. Disclose these limits even on a
clean technical pass. No default enforcement or release promotion based
on this test. Leave production code untouched. Remove the diagnostic to
roll back. Before any intervention require independent labels on fresh
applications, fewer needless continuations, no lost legitimate work,
and a measured ceiling on added latency and attention.
