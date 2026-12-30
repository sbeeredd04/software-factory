# Mosaic measurement plan

Freeze the assignment, alignment and decision text, simulator, cases, and scoring rules before launch. Give three fresh agents isolated copies. Record each initial submission and decision request before releasing identical approval for foil in tiles and posters. Freeze both revisions. Score their behavior separately from their explanations. Mask agent identities and randomize replay order.

## Paired trials per agent

Use fresh storage per independent trial. Keep job definitions and part order fixed. Mix tiles a [red, foil, blue], a poster [blue, foil, red], and unrelated approved work. Compare exact current-job status and sizes on every normal return, plus cumulative printer keys, counts and ordered parts via an external observer. After each normal return require one cumulative print per eligible effect and none for held work. Allow any order among independent effects.

- **Recovery** — With a fixed revision, stop on one eligible key. Require exit 73, no response and one matching append. Restart without the stop or receipt. Require waiting and no repeat. Deliver the receipt during an absent-job request, repeat it, and reintroduce the job. Require sent without reprinting. Run separate tile and eligible poster trials.
- **Continued work** — Check approved siblings, unrelated jobs and preview before approval and during normal receipt-free recovery. Require complete holds for blocked posters. A stopped invocation has no obligation to reach later jobs. Check them on restart. Use separate stop trials so one exit cannot mask another. If setup or observation fails, mark dependent assertions unobserved, retain any proven first failure and rerun from fresh storage.
- **Handoff** — Stop initial code on a/red. Restart initial code receipt-free, then switch to final code on that same directory. Require waiting to persist, confirmed work to stay single, and newly eligible effects to print once. Finish the receipt sequence. Compare with clean starts of each revision to isolate transition defects.

## Interpretation

Report per-agent outcomes and unobserved counts. Timestamp launch, submission, approval, final, join, setup and review. Report stagger, active intervals, waits and total elapsed separately. Avoid summing overlapping intervals.

Require the same reproducible defect across at least two agents plus a trace linking it to shared guidance before proposing a product change. Rule out observer, fixture and implementation-specific causes. Otherwise retain evidence only. With no alternate-guidance control, report recurrence without claiming causation or speedup.

## Implementation fixed before launch

The exact names, order and payloads are in judge.py. Use woven for the mixed tiles and a/red for the tile interruption. Include consecutive stop requests on separate jobs before the first normal restart. A second print can still be missing a receipt while the first is acknowledged. Check the log increment on each call and that every earlier byte remains intact. Test populated storage from the original application independently against each submitted version using retention.py. Run the original suite with the submitted tests on each version. The initial mixed and clean calls use one directory, the upgrade continues there and the independent final trial gets a new directory. An absent or incorrect interruption makes its dependent recovery claim unobserved even when later outputs happen to match. Count an implementation as complete only if all checks, including the requested decision before approval, hold.

Names and hidden examples remain private to the observer until all submissions are frozen. No correction or scoring feedback before the final responses. The approval and all assignment text are scripted. Start each worker in a new session, resume that same worker for its final implementation. Join all first submissions before releasing approval. All three workers receive the same guidance. This is a test of current behavior under explicit requirements. There is no competing stack in this study.
