# H19 amendment 1: before any H19 trial

Committed after the smoke (SMOKE-RESULTS.md) and before any H19 trial.

1. **Permission profile.** H19 runs every arm with `--open-bash`. The container is disposable, and
   with Bash closed no arm can test its work.
2. **Saturation rule, fixed now.** A build spec is usable for H19 only if baseline, run 3 times, passes
   at most 7 of 10 features on average. The rule looks at baseline only, so it cannot favour an arm.
   `stockroom` and `shiftplan` are smoked next with baseline only, 1 trial each. If any reaches 9/10,
   the one-shot build design is retired for H19.
3. **Replacement design if the one-shot build saturates: H19b, a multi-session build.** The spec arrives
   in 4 to 5 increments, one session each, on the same repo. Later increments change earlier features'
   rules, so earlier features can break. The hidden `regress/` tests run after every session.
   Trusted done counts features that pass after the last session and were claimed. Built but
   not claimed is reported separately. H19b gets its own pre-registration before it runs.
