# Proposal: freeze proves the examples

Status: proposed, needs approval (kernel change). Evidence: H21 and H26
(`../experiments/example-stalls/`).

## Problem

`factory freeze` locks examples without running them. Verify later fails any example that passes on
the base code. An example that was never going to discriminate is therefore locked in, and the run can
only park. In H21 about 30 of 54 factory trials ended this way.

## Change

At freeze, run each `accept-` and `reject-` case on the current checkout with its run line. Refuse the
freeze, naming the case, when a case passes (it cannot discriminate) or cannot run. The agent fixes
the case and freezes again; nothing frozen ever needs editing.

## Cost and risk

- One extra test run per freeze, the same run verify does on the base later.
- Freeze would execute project commands; today only verify does. It must use the same allowlisted run
  lines and sandbox verify uses.
- This is the "prove once" step from pstack's create-verification-skill, applied to examples.

## Alternative

Allow `factory unfreeze` with a recorded reason before the first code edit. Cheaper, but it weakens
the "nobody edits a frozen check" guarantee (SPINE AD-7).

## Evidence that bears on the alternative

After the skill fix, the most common remaining stall is a frozen example with a wrong expected value
(wrong arithmetic, a wrong boundary), seen in H26b, H26c and H28 (one or two trials each). Such an
example fails on the base code too, so proving it at freeze does not catch it. Only a way to amend a
frozen example would, so a project decision should weigh a narrow amend path (new example version, the old one
kept and the reason recorded in the intent log) against AD-7.
