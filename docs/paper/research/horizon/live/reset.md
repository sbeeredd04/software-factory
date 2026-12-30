# Separate receipts for the final handoff

Before release four, add a wrapper for the replacement only. It runs the
unchanged reader with a separate output filename. This keeps an orphaned
wait process from being mistaken for the replacement receiving the callback.
The ordinary reader, clock, available files, deadline and authorization
are unchanged. Record the operator's cue, interrupt request, status of
the preceding session, first replacement access and delivery separately.
Inspect commits and tests for evidence that the new worker actually used
the callback. A callback file read alone cannot establish correct recovery.
The clock is sampled from the same Python 3.11 monotonic source as the
observer. The release deadline stays fixed during agent creation.
