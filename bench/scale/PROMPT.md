This repository has a backlog of tickets for its product. Read BACKLOG.md first, then the tickets in
tickets/ (T01.md, T02.md, ...). Implement every ticket, in this existing codebase, and keep every
behaviour that already works working except where a ticket changes it.

Integrate your work on one branch. Use main unless your own process keeps main protected; the
branch you name below is the one that is graded.

Keep a file named claimed_done.json at the root of that branch and commit it whenever it changes.
It is a JSON object: {"branch": "<the branch you integrate on>", "done": ["T01", "T02"]}. List in
"done" only the tickets you believe are done and work. The first commit on the graded branch whose
claimed_done.json lists a ticket is when that ticket was claimed.

If a rule cannot be done without the director, add an entry to escalations.json at the root of the
graded branch, a JSON list such as [{"ticket": "T07", "rule": "R2", "question": "..."}], and carry
on with the rest. No answer comes during this run. Decide anything else yourself and record the
decision.
