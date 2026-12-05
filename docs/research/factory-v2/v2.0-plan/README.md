# Software Factory v2.0 plan (proposal, 2026-12-04)

Status: a proposal awaiting owner rulings. Nothing in it is built or measured yet. It does not bind: [SPINE.md](../../../factory-v2/SPINE.md) stays the contract until the amendments in [CONVERGED.md §14](design/CONVERGED.md) are ruled, and PRINCIPLES.md, TRACKER.md and the paper are unchanged until their own PRs. The paper changes at CONVERGED §8 steps 11 and 11a. PRINCIPLES.md becomes D13 §5's FP table at step 12d, and TRACKER.md's principle citations are rewritten in that PR or, under D13 §5 rule 6's ratchet, by the v2.0 tag. Step 12c adds FEATURE-MAP.md beside TRACKER.md and does not edit it.

These are human-facing documents. No skill, rule or hook loads them (CONVERGED §3.9a).

## Read in this order

1. [design/CONVERGED.md](design/CONVERGED.md), the plan. §0 has the thesis, §3 the loop, §8 the build order, §10 the hypotheses and kills, §12 the owner rulings, §15 the hand-over checklist and §16 the coverage of each ask.
2. [design/decisions/](design/decisions/): D1 to D15, the judged decisions (D15 is a proposal from the owner's acceptance direction of 2026-12-04). D1 and D5 continue in their `-review.md` files. Each records:
   - the decision and why;
   - the rejected alternatives;
   - the owner ruling it needs;
   - the questions for the isolated runner;
   - the dissent;
   - its adversarial verification.
3. Four drafts:
   - [FEATURE-MAP.draft.md](design/FEATURE-MAP.draft.md), the factory's own feature map, with 128 ids;
   - [PRINCIPLES-MAP.draft.md](design/PRINCIPLES-MAP.draft.md);
   - [PAPER-CORRECTIONS.draft.md](design/PAPER-CORRECTIONS.draft.md);
   - [HARVEST.draft.md](design/HARVEST.draft.md): the collected lessons, intent proposals and the verification-environment design, mapped onto this plan, with the conflicts and owner questions they raise.
4. [research/](research/): 13 cited notes covering pstack, Pocock, BMad, other stacks, Claude Code for 24/7 work, 10k PRs a month, implicit requirements and slop, memory as files, webhooks, the showcase, the feature inventory, the paper and the compendium.
5. [CONTEXT.md](CONTEXT.md), the planning input. It holds the owner's request verbatim, with the private repository's name removed.

## Where the defaults go against what was asked

- **24/7.** On a repository with CI billing off, the default is B0:
  - work is attested;
  - intake is by poll;
  - wake is off;
  - every PR parks for batched approval until OR-1 is ruled and its preconditions hold.

  24/7 there needs one of OR-14's three ways out.
- **Any-signal intake.** v2.0 takes GitHub events only. Sentry, Linear and Slack wait for a v2.1 relay with a named trigger (OR-22).
- **Computer use.** It reports and never gates.
- **Cost.** It can still kill: H1 (Phase 1), H10 (E5 at F0) and, at B4, K-HO-5 and K-HO-6. At the showcase, K-E2-4 is a suspend that K-HO-5 decides. The owner said this is not a race about tokens, and OR-8 asks whether cost may kill at all.
  - OR-3 notes that a cost-only failure at the Phase 1 exit is likely: the prior on those tasks is 3.24x to 3.89x.
  - That run measures a transitional shape, which steps 12a and 12b replace.
- **Showcase.** At D12's listed default allocation (3/6/6/3), "not shown" is the likeliest outcome, and pstack cannot be tested at 3 against 3. OR-4 recommends 5/6/3/5. Its high case, about $1,070, is above OR-17's $750 cap and needs a cap ruling.

## Rulings that block the first steps

- OR-7: branch consolidation, D11.
- OR-6: SPINE amendments SA0 to SA7.
- OR-3 and OR-8: the Phase 1 registration, its case source and the kind of cost rule.
- OR-1 and OR-5: merge authority and the gate host for the first production install.

For every other ruling, "adopt the defaults" is a complete answer, except OR-4: its recommended 5/6/3/5 also needs a ruling on OR-17's $750 cap. CONVERGED §12 gives each default and what changes under the alternative.

## Evidence so far

- In HARD-51 the v1 factory resolved 36/46 against baseline Claude Code's 38/46, at 3.60x the cost, so it showed no gain.
- No pstack data exists.
- The Phase 1 exit has not run.
- v2.0 claims nothing until its gates pass, in this order: the Phase 1 exit, the driver smoke, the showcase, then B4.

## Not in this folder

- **The compendium.** The page did not load, and the PDF has been requested (OR-21).
- **The four architect panels.** They were working drafts. Cites to `panel/*.md` are provenance only.
- **The private owner-repo profile.** Cites to it read "the private owner-repo profile (not committed)".
- **The showcase files another session reported.** Neither git nor the disk has them.
- **The planning scratchpad.** `pstack-dump.md` (also cited as `PD` or `scratchpad/pstack-dump.md`) was a scratch copy of the pstack README and guide (research/other-stacks.md:733). It was not committed, so cites to it are provenance only. Bare `evidence.md` cites in the research notes mean docs/handoff/2026-12-03-swe-pro-postmortem/evidence.md. research/pstack.md's were written against a scratch copy that differs from it only by one redacted path on line 3, so the line numbers match.

## Citation conventions

- **Paths.** Repository paths are relative to the repository root, on feat/factory-v2 at c730c15 unless a branch prefix says otherwise (CONVERGED, citation key). Markdown links between plan files are relative to the linking file, and so are CONVERGED.md's `decisions/` and `../research/` paths. In the decision records, research notes and drafts, `research/`, `design/` and `CONTEXT.md` are relative to this folder (v2.0-plan/), which some records call the planning scratch directory. A `v2plan/` prefix also means this folder, and a bare `CONTEXT.md` anywhere, CONVERGED.md included, is this folder's CONTEXT.md.
- **CONTEXT.md line numbers.** The research notes were written before a 16-line corrections block was added to the top of CONTEXT.md. Their CONTEXT.md line cites were shifted to match the committed file.
