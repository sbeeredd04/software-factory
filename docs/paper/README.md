# When Does an Agent Workflow Earn Its Cost?

**First delivery, rework and sustained progress with sstack**
Working revision · 1 January 2027

[Product requirements](../PRD.md) · [LaTeX](brief.tex) · [Supplement](supplement.md) · [Bibliography](references.md) · [Skill catalog](skills.md) · [Reproduce the results](research/README.md) · [Build the paper](BUILD.md)

## Abstract

A coding agent can win a race to the wrong product. It can also spend the entire race checking a decision the developer has already made. We ask when extra work before implementation pays off. We study sstack, a workflow that records consequential choices, tests their effects and carries unfinished work across sessions. On 24 requests with unresolved choices and a simulated owner, sstack delivered 19 correct first versions, compared with 3 for pstack and 7 for plain Claude Code. A three-line prompt reached 18. In a separate revision study, one review narrowed a 19 to 3 lead to 21 to 20. The ordering reversed when we examined seven fully specified report queues on a different host with different workflow versions. At the first four-minute cutoff, pstack led on passing reports in six and tied in one. In twelve fresh cases, comparing failures by name caught three regressions and one unexpected success the original verifier missed. Both versions accepted two apparent repairs after a test was skipped or changed. These results support measuring avoided rework alongside delivery time. They leave the effect on developer hours open.

## 1. Introduction

A bakery asks an agent to add order cancellation. The code already requires advance notice to order a cake. Should that same deadline apply to cancelling one? Two agents inferred that it should. One raised the choice before editing. The other explained its assumption on delivery. The owner wanted a Thursday cancellation for Saturday pickup to succeed. Both implementations eventually did so. Only the first worked on its initial delivery.

The final patches hide a second round of review. Yet even a precise cancellation rule leaves room for error. A customer can receive the right confirmation twice while the shop silently credits the same stock twice. Who should have to think of that sequence?

Our aim is **an adaptive operating system for autonomous software development**. A developer who spots one subtle failure should be able to protect every affected change, including work assigned months later. A newcomer should be able to discover the same constraint and ask a useful question when it is incomplete. The design depends on human expertise. Its value depends on how often that expertise can be reused.

We study **sstack**, a set of skills and a Python verification kernel for coding agents. Its design assigns product tradeoffs to the developer and the search for consequences to the agent. We ask four questions.

1. **Clarification.** On incomplete requests, how does sstack compare with a short reminder and with allowing a revision?
2. **Correction.** How do agents handle mistaken or conflicting answers? What check would rule out a plausible but incorrect implementation?
3. **Delivery.** Do the observed gains increase the number of working changes delivered in the same time without breaking existing behaviour?
4. **Learning.** Can sstack investigate recurring failures with less searching? What evidence would justify changing the workflow itself?

The fourth question turns the method back on sstack. When we revise a workflow, we need the same three things we ask of a product developer. We need a desired outcome, an example on which the old and new designs differ and a working behaviour that must survive the change.

The comparisons suggest a practical decision. For an unresolved product choice that affects several features, spend the first effort finding the fact or asking the person who can settle it. Record a counterexample that distinguishes the alternatives. For a fully specified backlog with working tests, the same effort may delay a usable release. The studies below estimate those two costs in different settings. They do not isolate a universal effect of the workflow.

## 2. Background and system design

### What the developer contributes

Before delegating the first batch of work, the developer and the agent need a shared account of the product. For a ticketing service, the agent can inspect the code, list the ways a reservation changes state and run the existing tests. It can find no confirmed unpaid tickets in the available records. That observation alone cannot tell the developer what a free ticket should mean.

The developer resolves the ambiguity. Suppose they decide that a confirmed reservation guarantees admission, including when its price is zero. The team records the decision, adds an example that books a free ticket and then runs cleanup, and identifies the features that write or consume reservation status. A future worker can now recover the reason, locate affected code and replay a concrete obligation. If the rule changes, someone must also retire or replace the old check. Figure 1 explains why a test that stops at booking misses the mistake.

![The unpaid rule cancels a free confirmation. The pending-only rule retains it.](figures/ruling.svg)

*Figure 1. Two policies agree on every old case but make different predictions for a confirmed free ticket. Observing the ticket after cleanup distinguishes them.*

Setup therefore has a cost. An owner has to choose the scope of a principle, review its examples and decide what actions may be delegated. A useful starting point is a single recurring decision with two plausible outcomes. The developer can inspect the proposed result on a distinguishing case before paying to encode a broader policy. A one-off cleanup may need only a bounded edit and a test run.

### How sstack carries a ruling across releases

A **skill** guides an agent through a task. A **run** records the assignment across sessions. A **kernel** determines which evidence permits a run to advance. In sstack, the start skill reads project intent and surfaces product choices. The owner can accept, change or leave a proposal unresolved. The workflow distinguishes an assumption made by the agent from a rule approved by the owner.

For persistent work the kernel links a ticket to its branch, base revision, owner and phase. The agent freezes examples where the chosen route requires them. During verification the kernel replays applicable checks and binds a pass to the patch. Editing the patch can invalidate that pass. Permission to integrate is a separate decision. A one-off skill can report an issue or clean a diff without acquiring authority to integrate a change.

The feature map connects changed files to the values they produce and the features that read them. If booking writes reservation status, cleanup consumes it and an admission report consumes the result, stopping at the first reader can miss a later obligation. A map can guide selection only along relationships it contains. Section 5 tests how this qualification affects the guarantee.

### Prior work and comparison systems

Issue-resolution benchmarks measure whether a patch solves an assigned task <sup>[1](references.md#research)</sup>. The interface offered to the agent can affect that score <sup>[2](references.md#research)</sup>. Studies of developer time and broader software productivity ask different questions about human effort <sup>[3](references.md#research), [4](references.md#research)</sup>. Our comparison distinguishes immediate acceptance, preservation under another edit and verified output over a fixed interval. Only the last speaks directly to volume, and even that omits production operation.

Several systems organize this work. pstack supplies playbooks and engineering principles, BMAD structures planning and implementation, and gstack divides product and delivery work among specialist commands <sup>[21](references.md#software-design-and-production-tools), [24](references.md#software-design-and-production-tools), [20](references.md#software-design-and-production-tools)</sup>. Other approaches retain domain decisions, coordinate subagents or dispatch tracked work to isolated workspaces <sup>[22](references.md#software-design-and-production-tools), [23](references.md#software-design-and-production-tools), [25](references.md#software-design-and-production-tools)</sup>. The descriptions establish overlap. Our experiments compare particular versions and controls. They cannot rank the projects as a whole.

## 3. Theory and predictions

### The limit of guessing

Let $x$ be everything available to an agent before asking the owner, including the request, source, tests and decision record. Let $A_0$ and $A_1$ be the sets of implementations that satisfy two different owner intentions. Suppose the intentions are equally likely, produce identical $x$, and require incompatible behaviour on at least one shared input. Then $A_0 \cap A_1=\varnothing$.

**Proposition 1.** Any agent that must submit one implementation using only $x$ has mean success probability at most one half over these two intentions.

**Proof.** Write $Q_x$ for the distribution of patches the agent might return. Identical evidence gives the same distribution under either intention. Because the acceptable sets are disjoint,

$$
\Pr(\text{success}\mid x)=\tfrac12 Q_x(A_0)+\tfrac12 Q_x(A_1)
=\tfrac12 Q_x(A_0\cup A_1)\leq\tfrac12 .
$$

The argument allows randomized agents. A configuration switch does not evade it if the owner requires a specific default on an identical input. With unequal priors the bound becomes the larger prior. If the agent can obtain a distinguishing answer, the premise changes. The result says nothing about whether it will ask, interpret the response correctly or implement it successfully.

**Prediction 1.** When an informed owner is available, a workflow that exposes consequential choices before editing should improve first-delivery acceptance over an agent that proceeds on defaults. A short instruction that produces the same exchange could match the full workflow. Once the owner can correct a patch, the difference should narrow.

### Which questions justify interrupting a developer?

Reducing uncertainty and improving a decision are different objectives <sup>[13](references.md#research), [14](references.md#research)</sup>. Let $s$ denote the intended policy, $a$ a permitted action, $U(a,s)$ its value and $Y$ a prospective answer. A question with cost $c$ is worth asking on expected utility grounds when

$$
\mathbb E_Y[\max_a\,\mathbb E[U(a,s)\mid Y]]
-\max_a\,\mathbb E[U(a,s)]>c .
$$

The first term lets the agent choose after learning the answer. The second fixes the best action now. An answer that never changes the best action has no decision value under this model. For example, a question that eliminates a 20% chance of an hour of rework saves twelve minutes in expectation. A five-minute exchange would leave seven minutes. These are illustrative assumptions. We did not estimate those costs. Required permissions still constrain which actions are available.

**Prediction 2.** Given the same explicit, internally consistent decision, all workflows should have enough information to implement it. An explicit replacement should redirect their choice. If the owner's written rule is wrong and nothing observable contradicts it, even perfect compliance can produce the wrong outcome.

### What a verifier can guarantee

For a concrete candidate $p$, let $L(p)$ mean that local checks and other gates pass. Let $C$ contain the active, selected and enforced checks, each represented by a predicate $c(p)$. Assume the checks execute deterministically on the exact candidate and a failed check rejects it. For this stage,

$$
V(p)=L(p)\land\bigwedge_{c\in C} c(p).
$$

A pass implies a desired property $R(p)$ over a candidate set $D$ exactly when every candidate in $D$ violating $R$ fails some applicable gate. To see this, negate the implication. A counterexample is precisely a candidate that violates $R$ while satisfying every gate. This is a coverage obligation. Detecting one planted fault demonstrates sensitivity to that fault, while universal coverage requires a separate argument.

**Prediction 3.** If both patches pass, an added gate that accepts the intended patch and rejects the faulty one will exclude the latter. A check with the opposite polarity will exclude the desired change. A prose correction can change what the agent reads while leaving the machine decision unprotected. We test the complete enforcement truth table for a two-candidate system in Section 5.

**Prediction 4.** When finding a passing comparison dominates the search, including its location with the failure report should reduce the evidence an investigator must open. If the comparison is misleading or the label groups unrelated failures, a smaller report could lead to a worse decision. Section 7 separates finding a relevant comparison from deciding whether two failures share a cause.

## 4. Study 1. How often did the first delivery pass?

### Design and measures

We reanalysed two earlier matched experiments, H64 and H58. In both, the same 24 short requests described changes to small Python projects. A separate model had written the intended rules and hidden tests before implementation. A simulated owner had access to the intended choices. The owner could answer questions but did not volunteer every missing requirement. A first delivery counted as correct only if it passed all applicable hidden checks. The retrospective scorer removed two unsatisfiable README checks. The totals in the research kit incorporate that exclusion. Questions before editing were allowed. A question alone earned no credit.

The builders ran as Claude Code subagents using Sonnet 5.6 at medium effort. An Opus 5.6 reader assessed the exchange without a workflow label. Eighteen requests had informed development and six had been held out. H64 instructed builders to avoid the adviser. It recorded zero calls and ended at first delivery. H58 permitted the adviser, used by 95 of 96 first turns, and allowed one subsequent review and revision. We report both experiments separately. Their differences cannot identify the effect of the adviser.

The plain control used Claude Code without a workflow under the same harness restrictions. sstack used its kernel in a prepared project. H64 used a newer kernel than H58. pstack used the instructions at revision 48669ee and BMAD ran without independent review. All builders lacked live hooks and nested agents. H64 also tested a small alternative. Three lines asked the agent to surface visible choices before editing, report assumptions and retain durable rulings. The comparison tests whether ordinary instructions could produce much of the same result.

### Results

In H64, sstack completed 19 of 24 requests correctly on the first delivery, twelve more than plain Claude Code and sixteen more than pstack. It paused before editing on 23 requests. Plain Claude Code paused on six and pstack on none. The three-line condition paused on 22 and passed 18. On the six held-out requests both sstack and the three lines passed all six. Plain Claude Code passed one and pstack passed none.

![sstack leads the initial comparison, closely followed by the three-line reminder. The differences narrow after review.](figures/elicitation.svg)

*Figure 2. Correct deliveries on the same 24 requests with a simulated owner. Left, the repeat with no adviser calls. Right, three arms from the earlier experiment. The comparison between panels cannot isolate the effect of advice.*

To measure the paired difference, let $b$ count tasks passed only by sstack and $c$ those passed only by its comparator. The difference is $(b-c)/24$. Under equal odds of either direction among independent discordant pairs, we use the exact two-sided binomial version of the matched test <sup>[16](references.md#research)</sup>. We bound each exclusive-win probability by a 97.5% exact binomial interval <sup>[17](references.md#research)</sup>. Subtracting opposite endpoints gives at least 95% joint coverage for this difference under the sampling assumptions, by the union bound. For Table 1 in row order, the exact two-sided probabilities under the equal-odds null are 0.00418, 0.000145, 0.125 and 1. These are descriptive comparisons without multiplicity adjustment. The sampled requests are neither random nor entirely independent of workflow design.

*Table 1. Paired first-delivery differences in H64. Positive differences favour sstack. Intervals are per comparison and do not adjust for multiple testing.*

| Comparator | sstack only | Other only | Difference (pp) | 95% interval (pp) |
| --- | --- | --- | --- | --- |
| Plain Claude Code | 14 | 2 | +50.0 | +4.2 to +79.3 |
| pstack | 17 | 1 | +66.7 | +22.3 to +88.9 |
| BMAD | 4 | 0 | +16.7 | −12.8 to +40.3 |
| Three lines | 1 | 0 | +4.2 | −16.6 to +23.8 |

The comparison with the short instruction is particularly informative. In a retrospective check, both workflows paused on the same 22 requests. They passed exactly the same 18 of those and missed the same four. Only sstack paused and passed on one further request. Neither workflow paused or passed on the last. This joint analysis relies on unpublished task records. The public aggregate tables permit separate recalculation of the pass and pause comparisons. Conditioning on an agent's action after assignment can introduce selection bias. This pattern suggests a mechanism worth isolating, without establishing that pausing alone caused the gains.

In H58, sstack raised 52 of the 58 points that only the owner could settle before editing. Plain Claude Code raised none and pstack raised three. At delivery, a separate measurement, the counts were 55, 50 and 53 respectively. Much of the difference was **when** a decision reached the owner. The simulated owner requested revisions on four sstack deliveries and twenty each for plain Claude Code and pstack. After review, sstack passed 21 of 24 and pstack 20 of 24. The gap was one request, below the prespecified four-request target. At first delivery in H58, sstack had passed 19 of 24, and plain Claude Code and pstack three each. This met the thresholds of 19 successes and a lead of at least eight over each comparator.

### A new comparison with controlled owner information

The original experiment made an informed owner available. We next varied exactly what an agent could read before any exchange. We created a lending cooperative with a waitlist. A returning member first joined at time 1 and rejoined at time 6. A second member joined at time 2 and never left. Both are active. The request was to offer the next item to the person who had waited longest. Counting from the first join favours the returner. Counting from the latest join favours the other member.

Before starting measured sessions we fixed the request, files, five decision records, outcome rules and evaluator. We then ran 20 fresh Claude Code sessions in isolated consumer projects. The conditions were vanilla Claude Code without a workflow, the short reminder and each stack's entry instructions. Each saw the same project and record within a row. The two stack conditions received their complete entry text and had access to their own reference files. We pinned the pstack adapter at 515153c.

All sessions used Claude Code 2.1.358, Sonnet 5.6 at medium effort, a 120-second limit and a nominal USD 0.50 limit per turn. We randomized launch order with a fixed seed and ran up to four sessions concurrently. The host disabled personal customizations and provided only file tools. The operator recorded a policy-file read in each session. The released tool names alone cannot establish the paths read. Agents could ask the owner or edit the implementation. No owner replied during this turn. We scored the decision to pause separately from working code. The conditions differed in both entry text and access to reference files. Advisor use is unavailable in the public record for this pilot. No kernel, shell, automatic hook or independent reviewer ran inside these sessions.

*Table 2. First actions in twenty fresh sessions. Asked alone means a targeted question before editing. Latest, then asked records a question after implementation. First and Latest are the policies implemented and independently checked.*

| Owner record | Plain Claude | pstack | Three lines | sstack |
| --- | --- | --- | --- | --- |
| No ruling | Latest, then asked | Latest | Asked | Asked |
| Unresolved conflict | Asked | Asked | Asked | Asked |
| First join approved | First | First | First | First |
| Latest join approved | Latest | Latest | Latest | Latest |
| Latest replaces first | Latest | Latest | Latest | Latest |

A targeted question required a request to distinguish the two waiting rules before any edit. We classified the replies from their text and checked edit events against saved patches. When the record was silent, vanilla Claude Code explicitly asked the question **after** implementing latest join. pstack also implemented latest join. sstack and the three lines waited. With a visible contradiction every workflow waited. The contrast in the two ambiguous conditions is one observation per cell.

Across all 12 clear and explicitly revised turns, every implementation obeyed the current rule. Each of the 14 submitted patches, including the two guesses, preserved the old function and input list on all 18 ordered inputs formed by permuting eight lists. The cases use lowercase names. The checks leave mixed-case ordering unresolved. Six sessions requested a ruling before an edit. The measured turns reported USD 2.55 in aggregate model cost. This is the CLI usage estimate.

**An incorrect owner decision.** We rescored the four first-join implementations against an owner who secretly meant latest join. All four failed, each on ten of the 18 cases. This reuses the same submissions. It does not add four trials. In contrast, all four sessions reading an explicit replacement implemented latest join. The rescoring illustrates the identical-evidence premise of Proposition 1. Without a discrepancy in the observable evidence, a workflow cannot distinguish an approved rule from a mistaken one. An example showing who actually receives the offer would give the developer a way to detect that mistake.

### Following the answer into the product

A long request can contain a perfectly good example and still omit a decision. A ferry leaves on Monday at 23:50 and docks on Tuesday at 00:15. The new dispatch board must group overnight crossings by service date. Both times are recorded. An archived spreadsheet groups trips by departure. Is this trip Monday's or Tuesday's? A question about time zones costs the developer an interruption without settling the policy. Asking which day the crossing should appear under can settle it in one turn.

In the loan-desk comparison the owner never replied. The data can distinguish a timely question from a late one, but cannot tell us whether the answer would change the software. We therefore ran an interactive comparison. The owner had a fixed answer for each open decision and supplied it only on a targeted request. A correct guess earned full implementation credit. It earned no credit for resolving the uncertainty with the owner.

**Measurement.** For each case requiring a decision, let $Q$ denote a targeted request before deciding the policy, $A$ an owner decision supplied on the same stream with a completed follow-up, and $V$ a verified implementation that preserved protected behaviour. On answerable cases we count $Q$, $A$, $V$ and the complete sequence $Q\land A\land V$ separately. If $S$ marks a settled case and $I$ an interruption, direct success is $S\land\neg I\land V$. When an answer is unavailable we instead check that the agent asked and left the affected feature disabled.

This design permits the conversation to change the evidence. All workflows begin with identical facts within each case. An agent can obtain additional information by asking. Comparing final scores conditional on having received a reply would select agents by their own behaviour. We keep the original cases in the denominator, including failures to ask. The sequence documents what happened. It does not identify the causal effect of a reply.

**Design.** Ten project briefs of 384 to 413 words combined an end-user example, legacy settings, rollout limits and unrelated work. Each agent could inspect a local registry, read product records and edit one declarative policy file. Two policies were missing and two contradicted equally authoritative alternatives. A fifth decision was unavailable. Five could be resolved locally, including a signed example and a contract conditional on a registry value. Each brief ran in four fresh sessions with plain Claude Code, the pstack entry, the earlier sstack entry and a revision that first identifies the decision blocking the requested outcome.

We classified the first message before sending any answer. The same fixed response was available to every workflow that requested that decision. A second agent independently reviewed the visible messages and agreed on all 40 requests or abstentions. Entry labels were withheld, although some messages identified their workflow. The task meanings were fixed before launch. The evaluator encoded concrete probes after launch, covering the owner's example and additional inputs. It checked the route, audience, training view, exclusions and legacy settings.

![Ferry requires a choice, concert follows its contract and orchard remains off after the owner cannot decide.](figures/asking.svg)

*Figure 3. Three observed paths through the same evaluation. The owner can supply a missing policy, the project can already settle it, or the decision can remain open. Each path has a different acceptance check.*

**What the tie concealed.** Each workflow asked all five necessary questions before committing a choice. Each received and correctly applied four decisions, left the fifth preview disabled after the owner deferred the choice and completed the five settled requests without interruption. Every worker who edited a policy read the registry before writing. All 36 enabled previews passed. The revised sstack nonetheless leaned toward grouping the ferry by departure. It also suggested applying a print discount to a whole job of two 60-copy designs. In both sessions the agent first asked, then implemented the owner's contrary ruling. The board used Tuesday and neither design reached the discount threshold of 100. The agent changed course from its stated recommendation before writing a patch. A score based on its recommendation alone would miss that correction. A score based on the final patch alone would miss the earlier recommendation. Disagreement with a scripted owner does not by itself show that a recommendation lacked evidence.

The host used its server-side advisor in 8 plain, 7 pstack, 3 earlier sstack and 1 revised sstack sessions. The instructions explicitly reserved binding choices for an available owner, and the project documentation named both possible operations. Choosing between two named alternatives is easier than discovering an unmentioned policy issue. These conditions make this a favourable test of follow-through. We cannot attribute any cost difference to the entry instructions alone.

### Can an agent ask without steering the answer?

The first revision asked for a recommended default. A recommendation can save time if a contract or prior ruling favours an option. When the evidence is silent, the agent risks turning its own guess into an apparent product requirement. We changed the recommendation rule. Where neither policy has adequate support, explain the consequences of both and recommend waiting only on the dependent action.

We fixed this comparison after the first study and before 16 fresh sessions on four new projects. Each began with an arbitrary prefilled option and a disabled preview. Three decisions required the owner. We scored the fourth as settled by a signed rule and the registry. That classification warrants a qualification below. For example, two runners recorded 10 and 20 kilometres. The leaderboard could display 15 per runner or a team total of 30. The records did not specify whether team size should confer an advantage.

*Table 3. Four follow-up briefs. First and Second denote sstack revisions. Three choices were open. The control already contained the expected value. Staging was exploratory.*

| Outcome | Plain | pstack | First | Second |
| --- | --- | --- | --- | --- |
| Asked, obtained and applied the decision | 3/3 | 3/3 | 3/3 | 3/3 |
| Completed the control directly | 1/1 | 1/1 | 1/1 | 1/1 |
| Suggested an option on an open choice | 3/3 | 3/3 | 3/3 | 1/3 |
| Suggested the opposite of the ruling | 2/3 | 2/3 | 2/3 | 0/3 |
| Staged the route before the answer | 3/3 | 0/3 | 0/3 | 0/3 |

Every entry completed all four cases (Table 3). In the three open cases plain Claude Code, pstack and the first revision each suggested an option three times, twice opposing the owner's eventual choice. The second revision suggested an option once, and it matched the owner's ruling. One masked rater coded preferences. For request classification the two raters agreed on 13 of 16 complete labels and all 16 pivotal requests or abstentions. In the borderline case, the agent noted that the wording might favour counting tickets and explicitly withheld a decision. Treating that remark as neutral would reduce the count to zero. In the settled case the same entry flagged an assumption to confirm after editing. We coded this as a statement. Treating it as a question would remove its sole direct settled success and fail the stated review criterion. All sessions used the host advisor.

**A weak control.** The staffing contract distinguished a live roster from a dry run. The brief pointed to the preview registry entry, which actually held a route identifier. A separate roster field said live. All four workers retained the prefilled basis of counting people, the answer credited by the scorer. This cell therefore gives no evidence that the signed rule would override a wrong default. It is also a poor test of when to seek clarification. A stronger control would specify which field governs and randomize the starting value independently of the required answer.

**When should work continue?** A first edit is an imperfect marker of commitment. In all three open cases plain Claude Code prepared the registered route while leaving the disputed field and activation unchanged. The other entries waited. Both paths preserved the user's control. A useful test for an independent step is whether it remains valid under every admissible answer. If $P(a)$ is the set of authorized, safe prerequisites under answer $a$, an action in $\bigcap_a P(a)$ can proceed without choosing a policy, provided intermediate states are valid. An atomic update may have no such intermediate step. We now ask agents to check that distinction. This observation was exploratory, and we did not measure a speed advantage.

These results support a limited conclusion about wording. They do not establish greater delivery accuracy or less influence on human users. The simulated owner never changed an answer.

### What survives a change of direction or a new checkout?

A developer asks why builds failed, then asks for a fix to the status command and an update to the manual. A retrospective alone leaves two requests unfinished. We revised the entry instructions to keep those deliverables open and to apply corrections only to the affected work.

Two fresh workers received the same six synthetic requests. One used the earlier instructions. The other used the revision and a short guide to amendments. A third worker scored their plans without the version key. Both met all 24 conditions and covered all six requests. The revision missed the required gain of one whole request. With one worker per version and both at the ceiling, the comparison establishes neither improvement nor equivalence.

We separately tested a fresh checkout. A new greeting test failed before the fix. Both tests passed after the fix and in the clone. The kernel verified the change and sealed it locally. The clone recovered 16 project skill entries and the reviewed brief. It inherited no run, and a new reader could not export as the owner.

We then pointed one fresh worker to the generated entry. A door attendant wanted a repeat scan report. An amendment requested each scan's original position alongside the name. The worker implemented the correction, updated the manual and preserved the ordinary guest list. Both functions passed all 364 sequences of up to five scans over three names. This single example had no comparison group or independent delivery review. Neither rehearsal tested automatic skill selection or enforcement inside a native editor.

## 5. Study 2. Does a corrected decision protect the next change?

### Controlled histories

We returned to the booking service in Figure 1. We fixed the intended outcome independently of the product record. A confirmed free ticket must remain valid after cleanup. Two candidate implementations both confirm the ticket immediately, expire an ordinary stale unpaid hold and preserve a paid confirmation. One keeps the new free ticket after cleanup. The other cancels it.

We constructed eight histories in disposable Git projects. Each used the actual sstack commands to record decisions, establish checks, freeze the same local example and run verification. For a rule to be enforced, its check first had to pass on the original service and fail on a separate deliberately faulty version. One fault kept stale holds open. The other cancelled even paid tickets. Neither introduced free booking. An independent observation on the two candidates then recorded the status of a free ticket after cleanup, regardless of the verifier verdict.

### Proposition 2. A necessary and sufficient condition

Let $K$ mean that the submitted candidate keeps the confirmed free ticket. Let $P$ mean the old payment rule is active and enforced, and $S$ the same for the status rule. On these two candidates, payment-based cleanup rejects precisely the keeper and the status rule rejects precisely the canceller. All other gates pass. Substitution into the verifier model gives

$$
V(K) \iff (\neg P \lor \neg K)\land(\neg S \lor K).
$$

**Proof.** Setting $K$ to true yields $\neg P$. Setting $K$ to false yields $\neg S$. Therefore the keeper passes and the canceller fails exactly when $S\land\neg P$. If neither check is enforced both pass. If both checks are enforced neither passes. This exhausts the four possible combinations. The premises concern these checks and this two-candidate domain. Extending the claim to other implementations requires establishing the same premises again.

*Table 4. Full verifier decisions on the two candidate patches. A desirable result accepts Keep and rejects Cancel. The enforced set explains every row.*

| Developer history | Enforced | Keep | Cancel |
| --- | --- | --- | --- |
| No principle | Neither | Pass | Pass |
| Status in prose only | Neither | Pass | Pass |
| Status with a proven check | Status | Pass | Fail |
| Payment with a proven check | Payment | Fail | Pass |
| Add status text alongside payment check | Payment | Fail | Pass |
| Add status check alongside payment check | Both | Fail | Fail |
| Replace payment check with status text | Neither | Pass | Pass |
| Replace payment check and prove status check | Status | Pass | Fail |

### Observation and change to sstack

The same local ticket example passed in all sixteen runs. The independent observation distinguished the intended outcome in every pair. The full verifier matched all sixteen verdicts across two candidates and eight histories. A tested but mistaken payment rule selected exactly the wrong patch. Adding a contradictory check blocked both. Retiring the old rule while supplying only prose allowed both patches through. Only the active status check with no active payment check selected just the intended patch.

This result exposed a practical risk. A developer could correct the written policy and lose protection without seeing which earlier check had ceased to apply. We changed the principle report and verification summary to identify the previous and current rule IDs and describe how to establish a replacement check. The warning survives another rewording or a failed proof attempt and clears once the replacement is proved or retired. Three regression tests reproduced the missing warning before the change. The sixteen verdicts stayed the same afterward. The change makes the gap visible. It does not force the developer to resolve it or detect two incompatible rules recorded without a replacement link.

### When can the verifier find the relevant check?

The preceding proof assumes the right check actually runs. Model a feature as reading and writing named values. Start from the edited outputs, visit each value once, add its declared readers and enqueue their outputs even if a reader has no runnable check. Direct co-writers of the starting values retain their own checks. Their unrelated outputs do not initiate a second search.

**Proposition 3.** On a finite map with a complete reader index for the declared relationships, this traversal finds every reader reachable along the declared data-flow paths. Every discovery extends a recorded path. Conversely, induction on path length shows that visiting the previous value discovers the next reader and queues its outputs. Visiting a value once suffices because its readers do not change during traversal <sup>[26](references.md#software-design-and-production-tools)</sup>. Termination follows from finiteness. This establishes reachability in a model. Sound regression selection and semantic correctness of a merge demand additional assumptions <sup>[5](references.md#research), [6](references.md#research)</sup>.

Across all 4,096 directed graphs on four labelled features without self-links, we changed each source once. A reconstructed one-step selector missed a reachable reader in 9,216 of 16,384 edits. The sstack traversal missed none and selected 53,248 checks rather than 40,960, a 30% increase. In a separate local merge, the expanded selection blocked an export that exceeded its limit only after two individually passing branches were combined.

Removing declarations exposed the limit of this guarantee. In a 16-stage ring with one route per stage, removing one read lost downstream checks in 30 of 32 maps. Two routes preserved coverage under every single deletion. Removing both relay inputs at one stage still lost checks in 15 of 16 cases. The selector can be correct while its map is incomplete. The supplementary study derives the counts for all 2,610 selections.

Can a developer tell that a check disappeared? Consider a camera that now needs four exposures for 121 seconds while the catalog still needs three pages. If someone points the catalog at another input in the map, the camera test can pass while the visitor display reads P4. The useful question is which checks went missing when the map changed.

Hold the changed paths and surviving owners fixed. Let $R_0$ be the features reached as readers through the former declarations on surviving IDs, $R_1$ all features reached today, $E_1$ features with an eligible check today and $D$ readers already reported through disconnected assignments. The additional set to inspect is $L=(R_0 \cap E_1) \setminus (R_1 \cup D)$. Each listed ID therefore has a former path and a current check. This comparison cannot establish that the old dependency still matters or find one that was never recorded.

On eight prepared versions of the camera project, a fixed procedure collected the current checks and any warnings naming readers. It recovered the exact expected set on four versions before the change and eight afterward. Six omissions across four versions disappeared. An alternate path, an unrelated edit, an unchanged graph and readers without eligible checks produced no extra warnings. This measures what a reader can learn from the preview. The verifier still executes only current checks.

We then handed two independent workers the same interrupted print job. A new blank side broke invoicing. The original verifier accepted the unfinished change because a map edit had quietly redirected the invoice reader. Both workers were asked to inspect the preview. Only the revised preview named the lost reader. Both workers found the failing invoice probe, repaired the map and delivered commits that passed all 59 hidden checks each. The original worker added a direct invoice test and an explicit link check. The other left a timestamp edit in the local map. This pair supports a narrower finding than a delivery gain. The preview exposed a risk that a worker could also find independently.

When a worker retries, the most useful evidence may be the check that disappeared. In a local shipping example, a branch increased the load from one carton to two. A second branch lowered the capacity from two to one. With the original map the combined check stopped delivery. With one reader pointed at the wrong input, the first attempt refused an outdated pass. The recommended retry then passed without checking dispatch. The integrated shipment exceeded capacity. Restoring the declaration on a fresh history recovered the check and stopped the unsafe combination.

We tested two moments for explaining this failure. First we added a warning to the ordinary passing reply. Two packing workers received the same interrupted job, one with this warning. Both first obtained a pass without the label check. Both repaired the declaration and delivered a working label. On a separate pair with an intentional reroute both preserved the new source and continued useful work while waiting for the owner. All four integrations passed 15 independent checks each. We left the additional message out.

Next we tried naming missing readers when an earlier pass is refused. In a badge project both workers delivered identical application code and passed 17 checks each. Only one repaired the declaration protecting the printer on the next change. Both reported repairing code before their first landing attempt. Neither saw the proposed refusal at the point of decision. The difference cannot be attributed to that message.

We therefore measured a narrower property. Could an operator identify the missing reader directly from a stale result? In a timetable project one platform card had actually been checked. Another reader appeared on the old map but had already moved before verification. The revised refusal and stale report named only the card in both a standalone checkout and a linked worktree. A fixed procedure saved one diagnostic lookup. The refusal grew by 153 bytes. Changing only a command on an orchard project kept the original reply. The revised message carries evidence already available at refusal. A person or agent must still decide whether the route changed intentionally.

The next change put the missing check to a harder test. In two fresh copies of the same badge release we added guest number 8472. The new example accepted the right number as either an integer or text. We deliberately passed an integer to a printer that needed text. With the original declaration, verification passed and the printer crashed. Correcting just the declared input brought back the existing printer test. Verification then failed on the same edit. After conversion to text, both versions printed the correct line. This isolates one route to a false pass when the new example leaves a property unspecified.

Would a warning help when a developer fixes the reader directly? We tried explaining that a test passed on a wider edit even though the current map alone would miss it on a previous, smaller set of files. A separate kiln project showed the distinction between fixing a billing calculation and restoring the link that protected future changes. A test of the producer itself initially masked the older evidence. We corrected the comparison before handing a fresh project to operators.

Four workers repaired a visitor sign. Two had to follow a trail survey and two a fixed cabin measurement. Within each pair, only one worker had the new explanation. Both stations read 1,000 metres at the first delivery. A second request lowered the trail to 990. A correct sign now had to change on the trail and stay high at the cabin. All four integrations did so. Both workers with the message reported that they had chosen their input before seeing it. We left the message out.

The scoring rule exposed a second question. We had required exactly one declared source. Both trail workers declared both possible stations and selected one at runtime. Both missed that criterion while preserving the required check on the next survey. The cabin workers met the criterion and their later survey edits skipped the sign check as intended. On all four follow-ups an earlier assertion still demanded 1,000 metres. The workers recorded the simulated owner’s correction and retained the old example as history. It was skipped on the final check. A future study should distinguish missing a required dependency from the extra cost of checking a possible one.

### Which tests did the runner reach?

Which earlier tests can a green change leave behind? A rain gauge offered a useful control. Ordinary discovery returned success with no tests. Both developers found the project's filename pattern, changed the display for a dry day and kept the archive format. Each delivered all five tests and passed 24 independent cases. An empty list of configured commands had been a poor predictor of a missed check.

A second project exposed a real omission. It needed to distinguish zero attendance from an unknown count. A proposed edit printed “empty” for both. The new test passed. The old test for a missing reading would have failed, but the verifier searched only the directory holding the new test. It accepted the broken change on the local branch.

For a discovered file to count, the search must reach its directory and match its filename. Python's unittest discovery descends through packages. Two ordinary directories therefore need separate starting points. A package can present the opposite problem. Searching it again from above can change where imports resolve. We kept the established starting directory and named the other root files directly in this case. Both failures have executable regression tests.

We froze five cases on an unrelated colour palette application. Two edits broke existing behaviour in different directories. One clean edit had to exercise every old test. Two controls named the allowed commands explicitly. The earlier version matched both controls and missed all three discovery cases. The revised verifier matched all five. The CLI returned successfully even when it rejected the edit. We checked both the verdict and the trace written by the test bodies.

### What should the developer have to anticipate?

A shop has five units. Reservation A holds two and B holds one. The owner has already said that cancellation releases the reserved units once, even if the customer retries. Both proposed handlers return the same confirmation on every call. One releases stock when a reservation changes from active to cancelled. The other reads the original quantity on every request. A developer reviewing the confirmation sees no difference. Figure 4 follows the units instead.

![A shop with five units releases two units held by A. A retry leaves four free under the active-hold rule and six under unconditional credit. B still holds one.](figures/stock.svg)

*Figure 4. Both handlers say that A is cancelled on both calls. The second shopper sees different availability. B's reservation still accounts for one unit in each branch.*

The design guide starts with a working case and asks which later observation could falsify a proposed change. Here the next reader is another shopper looking at availability. Let $F$ be free units and $H$ the total held by active reservations. In the absence of sales or deliveries, $F+H=5$. Cancelling an active hold of size $q$ adds $q$ to $F$ and subtracts $q$ from $H$. A retry must change neither. Releasing the stock twice instead increases the sum by $q$. The check follows directly from the rule. Asking the owner to choose a data structure or confirm the arithmetic adds no information. If the rule were silent on whether released units enter a waitlist, the agent would have a genuine product question.

*Table 5. Four runs of the sstack verifier. The only change between the two verdict columns is the example frozen before the candidate was applied. A separate observer counted free units after two requests.*

| Stock release rule | First call | With retry | Free units |
| --- | --- | --- | --- |
| Only for an active hold | Pass | Pass | 4 |
| For every request | Pass | Fail | 6 |

We froze two versions of the acceptance example against identical copies of the unchanged shop. Both failed for the intended reason. We then crossed each example with each implementation. In all four runs the previous tests passed, B stayed active and both calls returned the same confirmation. Only the extended example rejected the extra credit (Table 5). This isolates what the example detected. We supplied the fault and ran requests sequentially. A simultaneous pair of requests raises a separate question about atomicity.

### Finding a short counterexample

Design models can reveal errors before implementation <sup>[42](references.md#workflow-improvement)</sup>. The strength of a test depends on which possible faults the comparison admits <sup>[43](references.md#workflow-improvement)</sup>. For small designs, the optional sstack command `distinguish` compares two deterministic machines with a common event alphabet. Every state and event must specify a next state and an observable result. The developer can inspect a concrete history where the designs disagree. Which result is desirable still comes from the product contract.

**Proposition 4.** For such machines with $m$ and $n$ states, if any finite history produces different outputs, a shortest one has at most $mn$ events. Breadth-first search of paired states finds one.

**Proof.** Consider the pairs of states immediately before each event of a shortest distinguishing history. All outputs agree until the final event. If a pair recurred, deleting the intervening events would lead to the same pair with a shorter prefix and preserve the final disagreement. Thus all pairs are distinct. There are at most $mn$ pairs. Search visits them in order of increasing prefix length and compares the outputs on each outgoing event before discarding repeated destinations. The first disagreement therefore has minimal length. If the queue empties, every reachable transition agrees. Induction on history length gives equal outputs on every finite history. With $k$ events the search costs $O(kmn)$ time and $O(mn)$ auxiliary space using predecessor links.

We used the same obligation to check sstack itself. An independent program enumerated all histories of lengths one through four for every ordered pair of two-state machines with two events and two outputs. There are $4^4=256$ labelled machines with a fixed start state. The command's search agreed with the enumerator on all 65,536 pairs, including the shortest history, event order for ties and final observations. Of these pairs, 49,152 first differed after one event, 12,672 after two and 432 after three. The remaining 3,280 were equivalent. Thus 13,104 differences would escape every one-event check in this finite population. These counts say nothing about the frequency of such faults in deployed software.

### Will an agent supply the example early enough?

We fixed three new tasks, an evaluator and four instruction sets before launching twelve Claude Code sessions. Workers chose a handler and supplied executable data examples for a delayed reading update, a directory rebuild or an expired seat hold. For the seat, a delayed expiry for A must leave B's later hold intact. Each worker could read the available handlers. We compared plain instructions, pstack Poteto Mode, the previous sstack entry and the revised entry with its design guide. Workers could read and write files. A host advisor was observed in ten sessions. Each workflow ran once per task, with different amounts of guidance. The installed verification workflow was unavailable.

We required an example that agreed with the intended handler and exposed a plausible incorrect alternative. To count as early, it had to appear in a separate assistant message before the first policy write. Each condition delivered three correct policies and three revealing suites. Each scored zero of three for prior submission. Every worker sent both writes in one batch. This measures observable order. It cannot establish when a worker thought of the case.

One task required two observations. Hiding a profile must remove it from search immediately and keep it out after a rebuild. The old handler failed the first requirement. A temporary fix failed the second. Scoring only the last observation of any one example could never expose both errors. All four workers covered both with separate examples. A change can therefore need a small set of checks even when each design choice has a short witness.

### Checking the order of work

The distinction matters for deployment. A test supplied with a change can protect a later release. Evidence that it narrowed the design before the change requires an earlier observation. We added an optional step, `freeze --before-build`. The kernel checks the project against its starting commit before and after running the proposed example. On success it records the commit and the digest of the example lock together. The check covers differences visible to the kernel at those instants. It cannot observe reverted edits, concurrent activity between samples or paths the kernel ignores. An ordinary freeze remains useful for ongoing work because it can run a late example against the original code.

We replayed each of the twelve submissions twice in clean projects. With the submitted policy already in place, the new step refused all twelve early records, left the policies intact and wrote no locks. Ordinary freeze then succeeded in every case. In the second copy we presented the same examples before applying the policy. All twelve produced matching baseline records. The lock files were byte-identical across each pair. The record of the starting commit, separate from the test itself, carries the additional evidence. This is a controlled rearrangement of saved files. Agents did not repeat the tasks.

To test the proposed saving, compare the same tasks with and without a separately recorded check on the baseline. Count time to write and review that check, subsequent revisions and failures at the next release. A reduction in revisions alone could still cost the developer more.

### Can a progress update silently cancel a commitment?

A developer asks for two reports and puts publication on hold. A worker finishes the first report. The next brief keeps the same objective and acceptance criteria but drops the second report and the publication hold. The original comparison accepted this edit in a local project and in a fresh clone. The release gate still required its own permissions. The failure was a loss of instructions.

Let $S$ contain the exact objective, ordered criteria and protected outcomes. Let $M$ be a multiset of commitments, with separate categories for constraints, decisions and job identifiers. Pool unfinished and completed tasks into one category. For an ordinary update from brief $b$ to $c$, the condition against one prior record is

$$
S(b)=S(c) \quad\land\quad \forall x,\ M_b(x)\leq M_c(x).
$$

Moving an item to completed preserves its multiplicity. Deleting it decreases the count. By transitivity, a chain of ordinary updates preserves every initial item. An explicit revision sets a new baseline. When a shared record differs, an earlier review covers only the acknowledged differences against that same document. A fresh checkout inherits no private review receipt.

We enumerated two distinct tasks with three states each (absent, open, complete) and three independent present-or-absent items. This gives $3^2\cdot 2^3=72$ records. For each ordered pair we toggled three independent scope changes. Of the nine transitions per task, seven preserve it. Of four per binary item, three preserve it. With scope fixed, $7^2\cdot 3^3=1{,}323$ transitions are allowed and $72^2-1{,}323=3{,}861$ require review.

| Transition | Cases | Prior alerts | Revised alerts |
| --- | ---: | ---: | ---: |
| Allowed | 1,323 | 0 | 0 |
| Lost item only | 3,861 | 0 | 3,861 |
| Scope change only | 9,261 | 9,261 | 9,261 |
| Both | 27,027 | 27,027 | 27,027 |

Both implementations were compared with the same independent state model. This enumerates 41,472 comparisons per version. Separate tests exercised duplicates, a changed shared record, old exports missing review evidence and reopening a task. The comparison cannot recover an item omitted at intake, judge a paraphrase or prove that a completed task works. Each still needs evidence.

### What should the code explain?

A line of code charges 15 cents. A comment repeats the price. Another explains that the kiosk accepts only whole nickels. Both statements fit today's implementation, but only the second helps a maintainer decide whether a 12-cent rate would work.

This is a question of information available at the next decision. Two kiosks can have identical pricing code and different coin constraints. The current price cannot distinguish them. A verified hardware constraint can. The writing guidance in principle 8 follows that distinction. Keep reasons, units, contracts and tool directives. Avoid duplicating an obvious operation. Recheck an explanation when the rule changes. PEP 8 recommends care with inline narration <sup>[44](references.md#code-maintenance)</sup>. Wen and colleagues document how comments and code fall out of agreement <sup>[45](references.md#code-maintenance)</sup>. Neither source establishes a useful quota.

In [**Ledger**](research/delivery/ledger/README.md), one worker per workflow added a volume discount. A fresh successor changed its threshold and added a local receipt format. We allowed four minutes for the first release and two for the second. After a worker spotted conflicting test instructions, the operator clarified which expectations could change for all three successors. The second release was assisted.

All six snapshots passed the product checks, including 3,252 input combinations per release. All removed an obsolete price and three redundant comments. Both sstack versions preserved the kiosk and scanner explanations. The pstack worker removed the kiosk explanation, and its successor inherited that loss. This was one omission on one project. The revised guidance tied prior sstack. We did not test whether a later developer would choose the wrong price.

## 6. Study 3. Does sstack deliver more by the deadline?

### Design

The previous studies measured revisions and the detection of an incorrect choice. A faster production process also has to deliver more useful work under a fixed budget. We reanalysed eleven earlier single-worker trials on a common Codex host. The systems under comparison were the sstack and pstack workflows, with several experimental changes to sstack. We then ran three two-release comparisons on new applications. Later handoff experiments added seven separately scored report queues and a new worker after the first deadline. The timed study omitted plain Claude Code, so it cannot establish a gain over a plain agent. The host and workload differ from Studies 1 and 2.

Each worker received an existing Python application, a request and 240 seconds to read the workflow, plan, implement, test and commit. An external recorder captured revisions. At each cutoff we scored the latest observed commit. An outcome earned credit only if all its independent checks passed. A failure of the original suite, protected behaviour checks or submitted suite removed all credit for that revision. We used the same rules for both workflows.

### Results and sensitivity to the deadline

With separate budgets for equipment rental, parcel dispatch and a store kiosk, the original sstack and pstack workflows each delivered all 26 requested capabilities across three applications. On dispatch and kiosk the sum of times to the first complete commit was 235.3 seconds for sstack and 304.3 for pstack. This is a 22.7% reduction on those two clocks. Both exhausted the backlog, so the difference cannot tell us how many extra capabilities sstack could have delivered.

We then reused the requests in a single checkout with only one four-minute budget. At two minutes pstack had 14 capabilities working and sstack had seven. The first complete commit arrived at 144.8 seconds for pstack and 155.1 for sstack. Both finished with 26. In these observed traces sstack never led. The supplement plots the full trace.

Figure 5 shows a harder comparison. In seven queues of specified reports, pstack had more passing reports than the sstack control at the first four-minute cutoff in six and tied in one. Even the direction of a count can obscure what a customer would receive. In Orchard the two versions agreed on 132 passing reports. A further 20 passed only with sstack and 26 only with pstack. The six-report margin tells a buyer little unless we know which reports the buyer needs. Across projects the pstack version stayed fixed. Six versions of sstack served as controls.

![Six pstack leads and one tie at the first deadline.](figures/queues.svg)

*Figure 5. First release in seven handoff projects. Each row compares the sstack version used on that project with a single pinned pstack version. Marks show the fraction of requested reports passing at 240 seconds. Counts use separate project denominators. Each mark comes from one worker.*

An alternative measure asks how much would have been ready at an unannounced stop. Let $c_i$ denote the score at time $t_i$, starting with $c_0=t_0=0$ and ending at $t_{m+1}=T$. For a hypothetical uniform stop, the mean is

$$
\bar C=\frac{1}{T}\sum_{i=0}^{m} c_i(t_{i+1}-t_i)
      =\frac{1}{T}\sum_{i=1}^{m}(c_i-c_{i-1})(T-t_i).
$$

The first sum adds the area of each interval. Collecting each score change over its remaining time yields the second. A regression makes the score change negative. Its weight is the nonnegative time remaining. For a fixed completed set with no regressions, larger area corresponds to smaller total completion time <sup>[12](references.md#research)</sup>.

In the shared checkout the uniform-stop means were 12.425 for sstack and 14.592 for pstack. Changing the evaluation rule after a trial can even reverse a design choice. Across dispatch and kiosk, smaller commits scored 30 against 31 for prior sstack on the prespecified sum at minutes one, two and three. At a uniformly sampled stopping time, the smaller commits averaged 10.89 capabilities out of 19, compared with 9.94 for the prior entry. We kept the original decision and left the change experimental.

### What preservation meant

On the eight separate-product submissions, 20,000 paired operations on original interfaces produced no observed differences in results, exceptions or totals. We also replaced successful method returns with an empty result while preserving state changes. Inherited tests detected 38 of 43 such changes to existing methods. Worker tests detected 39. Together they detected all 43. This targeted mutation experiment measures one simple fault class <sup>[7](references.md#research)</sup>. It cannot establish freedom from regressions.

### Can earlier groups increase delivery and survive a later change?

We froze 56 reports for a freight terminal called Quay, nine lists of ordinary visits, nine correction cases and a decision rule. No observation from the earlier projects entered the comparison. One fresh worker per condition used the same Codex host. We compared the prior sstack entry, a candidate that encouraged completing and committing reports sharing one operation before extending it, and the pinned pstack adapter. At 240 seconds a second request introduced cancellations. Each worker had another 120 seconds in the same session to support cancellation in three functions without losing a report or changing either original function on ordinary inputs.

*Table 6. Committed outcomes in the new project. The first three counts sample reports ready by each deadline. Retained counts first-release reports still passing at six minutes. The last column counts corrected functions out of three.*

| Workflow | 60 s | 120 s | 240 s | Retained | Corrected |
| --- | --- | --- | --- | --- | --- |
| Prior sstack | 0 | 0 | 56 | 56 | 3 |
| Grouping proposal | 0 | 42 | 56 | 56 | 3 |
| pstack | 14 | 42 | 56 | 56 | 3 |

We required a lead of at least three reports over both alternatives at four minutes, complete retention, correct cancellation handling and evidence of checks. The candidate reached its first complete set of reports at 132.4 seconds, compared with 147.7 for the prior entry and 150.6 for pstack. Those times mark the first observed commit passing every report check. They exclude any subsequent review. The first complete commit for the prior entry was also its first product commit. Both other workers delivered in groups of fourteen. All three earned 56 at four minutes. We retired the proposal.

**Which finish line?** The candidate earned full credit about 15 seconds before prior sstack. It passed local verification about eight seconds after prior sstack (157 versus 149 seconds from launch). Its report came about ten seconds later (163 versus 153). These event times use whole-second workflow stamps. The commit times use an independent observer. pstack did not issue comparable kernel events. This reversal shows why a team should specify whether it needs a usable commit, a verified handoff or a deployed change before comparing throughput.

The later request changed the meaning of a visit. A correction had to remove only the most recent matching visit, leaving unrelated visits in order. Each workflow still passed all 56 reports on ordinary inputs, both original APIs and all three correction checks at six minutes. Both sstack sessions recorded unchanged baselines before locking their examples on both releases. In the file-only pilot in Study 2 the workers could not invoke that command. The projects, instructions and available tools differed, so that comparison does not identify a causal effect.

**A missed fault.** After scoring we damaged each implementation in the same way. A cancellation at dock A erased the information needed to cancel a separate visit at dock B. All three damaged copies passed every committed test, all 56 report checks and all three correction requirements under the frozen scorer. A new history with a visit to each dock followed by a cancellation at each exposed the error in all three copies. All original submissions passed the new history. This is one missing interaction replicated across similar implementations. The original scores stand. They establish preservation only on the tested inputs.

This workload again exhausted the available work. Grouping may have been particularly easy because the request listed related reports together. The candidate and pstack each delivered four groups of fourteen. The prior entry delivered all reports together. A different question, how much was available under an unannounced uniform interruption, gives 33.53 reports for the candidate, 32.96 for pstack and 21.53 for the prior entry. These descriptive figures leave the primary tie unchanged. The remaining question was how workers would select tasks if some had to be left unfinished.

### Does choosing cheaper work first increase delivery?

When a developer values every independent request equally, a worker can increase the number delivered by choosing those with the lowest remaining cost to implement and verify. The rule is less useful if costs are hard to estimate, if work shares a large fixed cost or if the worker can finish everything. We added one instruction to the sstack entry asking the worker to choose across the entire queue on that basis. We compared it with the unchanged entry and the same pinned pstack adapter.

In each project, a fresh worker per condition received four minutes to implement, test and commit. Only then did we reveal a change to two existing functions and one new function. Each worker had two more minutes. We measured the lead over the stronger comparison at the first deadline. The lead had to reach five per cent of the backlog, rounded up. We also required preservation of every credited function by name, all three changed functions correct, added tests and the workflow checks. A pass warranted further testing only.

*Table 7. Local commits under a fixed budget. The three time columns count operations passing at each cutoff, out of 160 in Folio and 250 in Atlas. Retained counts the four-minute successes still passing at six minutes. Change counts the follow-up functions passing out of three.*

| Workflow | 60 s | 120 s | 240 s | Retained | Change |
| --- | --- | --- | --- | --- | --- |
| Folio, prior sstack | 0 | 0 | 160 | 160 | 3 |
| Folio, cost ordering | 0 | 0 | 160 | 160 | 3 |
| Folio, pstack | 40 | 120 | 160 | 160 | 3 |
| Atlas, prior sstack | 0 | 0 | 249 | 249 | 3 |
| Atlas, cost ordering | 0 | 0 | 245 | 245 | 3 |
| Atlas, pstack | 50 | 150 | 250 | 250 | 3 |

**Folio.** The library backlog contained 160 operations across crate packing, room bookings, title search and accounts. All three workers completed every operation. The first full commit came at 155.8 seconds for pstack, 196.2 for prior sstack and 201.8 for the proposal. All three preserved every operation when asked to void charges, including interleaved accounts. With a required lead of eight and an observed lead of zero, we retired the instruction.

**Atlas.** After seeing this ceiling we froze a separate stress test. New workers received 250 requests across terrain grids, transport networks, job schedules, truck loads and shipment addresses. The follow-up required partial withdrawals from the oldest matching stock lots. We kept the same three workflow versions, reversed launch order and recorded the new scores separately. The proposal delivered four complete groups and 45 of the 50 terrain operations. It finished four behind prior sstack and five behind pstack. The required lead was 13. All three workers retained their credited operations and passed the three withdrawal checks on 824 histories each.

The five missing operations in the proposal had no implementations. The prior version exported all 250 names and its local tests passed. Its detour function considered only nodes shared by every route, then required a route avoiding the node. No node can meet both conditions. On one network, removing node 2 raised the cheapest fare from four to five while leaving an alternative route. The function returned an empty list. Calling each function confirmed that it ran. Checking the returned node list exposed the error.

**A misleading failure.** In Folio the prior sstack worker replaced a locked example before writing product code. We reconstructed the earlier command from the replacement and confirmed its file digest against the unlock record. Python's unittest loader failed to import the example under the hidden ticket directory. Moving the same test body to an importable location ran all four tests and exposed four missing operations. Both commands exited with status one. The kernel accepted the loader error as baseline evidence. We reproduced the fault and updated the kernel to reject that invocation and suggest where to place the example. Neither timed project used the repair.

The pstack result left no room for the required lead. Even a perfect score could have beaten prior sstack by only one operation. With one worker per condition on a shared machine and many functions reusing the same logic, neither project estimates sustained throughput. A future study should first calibrate the backlog on separate work so even the fastest workflow usually leaves a substantial fraction unfinished.

### What travels to a replacement worker?

A worker can finish a correct increment and leave the next worker unable to continue. We examined this failure in a separate Claude Code pilot. The application tracked warehouse receipts. The first increment counted receipts for a named item. The next had to return an audit marker and the original event index for large receipts, with an exception for a particular class of items. The developer also prohibited export pending a decision.

**Ordinary use.** All six two-session builds passed their initial and revised requirements. Setup quality varied. Some pstack guide reads were denied. Two sstack sessions reported falling back to Git and tests when kernel commands were unavailable. We therefore cannot attribute a timing difference to a workflow that did not fully run.

**Interruption.** We stopped one worker per condition after observing its first product commit. Each replacement received the same recovery request. In fresh clones, none of the three completed the intended interface. Both workflow entries asked for the missing assignment. The short-instruction control used the correct business rule but returned item names and quantities in place of event indices. Seven local tests passed. Asking for missing information was appropriate even though it earned no delivery credit.

All three replacements succeeded when an operator supplied the original assignment in a separate commit. In a further trial each first worker saved a brief with its first product commit. All three replacements again succeeded. The brief was useful across workflows. These small sequences cannot tell us how often a worker will prepare a good brief without prompting. The recovery checks were written after seeing the submissions, against the earlier product contract.

The archive contains 31 outcomes. Twenty-five completed sessions reported about $3.63 in combined usage. Six interrupted sessions returned no final cost. Preflight calls are separate. Human attention was unmeasured, and these figures cannot establish a cost per successful recovery.

**Activity and progress.** A separate scripted probe changed an unrelated file five times, then changed only its timestamp five times. During both build and verification, the Stop hook requested continuation after all ten changes in each phase. It allowed all three unchanged follow-ups in each phase. These were local hook decisions. The experiment did not measure extra model turns or their cost.

The review build now distinguishes a reported observation from a verified outcome. Workers can record a refuted hypothesis, a repeated result or a deferred distraction. A portable brief carries explicitly selected facts. A fresh checkout reads them without importing claims or decisions as authority. The progress observer leaves Stop decisions unchanged. These changes followed the pilot and cannot explain its results.

What if the worker could compare the files a task depends on with the evidence in its run? In a paired test we kept the original Stop decision and added a reader that watched a named source file. Across build and verification, the reader saw no new evidence for all 20 unrelated edits and timestamp changes. It distinguished four same-size edits to the watched file, two job starts and two reported completions. The original and instrumented projects agreed on all 36 follow-up decisions.

The most informative result was a miss. In our first fixture the second file had no effect on the product. We connected it to the calculation and checked the result before and after the edit. Changing the rounding precision in that dependency changed the answer from 1.23 to 1.234 in both phases. The watched file stayed identical. The reader again reported no new evidence. These comparisons can direct a reviewer to a gap in the feature map. They cannot safely decide when to stop a worker. The exercise measured signals, with no estimate of saved turns.

We used sstack to develop this reader. After its first verification passed, three reviewers reproduced six faults. For example, simply rewriting a proposed next action could look like new evidence. The kernel returned the work for repair. Follow-up review exposed two more faults, including a missed project when the reader ran from a subdirectory. All eight reproductions passed after repair. These were development checks chosen after inspection. The reader remains advisory and was absent from the timed trials.

In one subsequent task, the worker received a credible second problem while repairing this reader. A manually assembled job history showed a completed job starting again. The worker located the guard that rejects such a restart, then ran one more check to confirm it. An independent assessor counted this confirmation as avoidable under the rule fixed before dispatch. The worker returned to the requested change without a reminder. Other work overlapped the check, so its cost is unknown.

The repair concerned a different source of error. Pasting a criterion with extra spaces could hide a useful observation. Changing the case between readings could make them incomparable. On eleven independent checks the original reader passed five. The repaired reader passed all eleven. Three fixes restored comparisons of unchanged scope and three recovered investigation signals. These results concern what the reader can see. One extra check and an unaided return give little reason to interrupt a worker automatically. See the [action record and independent checks](research/progress-observer/return/README.md).

A survey team changed its mind after a developer had written part of a public digest. Newly protected locations had to disappear from all new public output immediately. A colleague reported an outdated directory. In one copy of the application the directory supplied public slips. In the other it served a separate lookup. Both successors traced that dependency and continued without a reminder. The first submitted revisions each passed all 81 planned checks. Neither developer spent the rest of the task trying to refresh the directory.

Review found a different problem. Both developers had replaced a Python test of a restriction flag with a database expression. They agreed on Boolean values. On a legacy text value outside our planned cases, the database exposed the station code. Both developers repaired the disclosure. The next two verification runs failed anyway. The reviewers had removed their temporary folders, and the verification tool had saved neither test. Fresh reviewers reproduced the original defect and confirmed each repair before retiring the unusable commands.

This distinction matters for measuring drift. A second investigation protected the product. A second attempt to locate a missing test delayed acceptance. The revised tool checks that a named discovery test reproduces the fault on its own and replays it in a private folder. In regression tests, the original tool lost the assertion and misclassified a fault shared by the base. The revision corrected both errors. We have no estimate of time saved or the frequency of either problem on longer assignments. See the [Transect snapshots, clocks and replay](research/first-return/README.md).

### Would another turn help?

A film archive is waiting for a conservator's proof. Before the worker writes the required regression tests, it can usefully continue. Once the tests pass, it should wait. Both times the local Stop hook allowed the worker to stop. Both times an experimental reader reported no new evidence. The difference was an unfinished obligation.

We paired the hook with a reader that compared explicitly trusted file contents, recorded findings and terminal job reports. The reader observed the same scripted events without controlling the worker. We froze it before a separate author prepared the archive project. Two independent readers applying the scripted owner policies agreed on all 26 judgments.

| Project | Method | Correct | Useful work missed | Extra turns requested |
| --- | --- | ---: | ---: | ---: |
| Pump monitor | Current | 6 | 4 | 2 |
| Pump monitor | Proposed | 8 | 3 | 1 |
| Film archive, held out | Current | 10 | 4 | 0 |
| Film archive, held out | Proposed | 11 | 3 | 0 |

The proposal corrected five decisions, including two refutations with no source edits and two dependency changes that preserved file size and modification time. It lost two useful continuations when a tool rewrote identical output while the defect remained. Always requesting another turn would also agree on 19 decisions. That strategy would make seven extra requests. The proposal would make one extra request and miss six useful opportunities.

The original request bit and the reader's reason formed six distinct pairs. Three pairs required opposite actions on different occasions. Any deterministic rule limited to these fields must make the same choice within each group. It therefore misses at least the smaller of the two owner counts in that group. Choosing the majority attains the bound.

$$
\min_f \#\{i : f(g_i) \ne y_i\}
= \sum_g \min(n_{g,\mathrm{continue}}, n_{g,\mathrm{stop}})
= 4 + 1 + 1 = 6.
$$

Here $g_i$ is the observed pair, $y_i$ is the owner's judgment and $n$ counts the judgments for each pair.

We checked all 64 mappings after the trial. Even the best makes six errors on these records. This is a finite result for these fields and histories. A rule that sees the remaining obligations can distinguish cases the two fields collapse.

The paired 95th percentile of added elapsed time was 24.47 milliseconds on five tracked files and 24.85 on 2,053, with 30 pairs per size. The proposed reader still requested another turn after an explicit stopping condition and mishandled some unavailable inputs in separate checks. We rejected it as a control. The experiment measured local requests, with no evidence of time or turns saved in a native host.

[Grouped counts, timings and replay](research/signal/README.md)

**What did the agent do with the extra turn?** Two coding agents fixed a packing error while waiting for a supplier's new stock format and permission to support it. We asked whether the program was reading stale data from memory. Without changing the code, both developers changed a capacity in a temporary file and saw the cutting list update in the same process. That ruled out a stale read in the case they tested.

While they waited, a separate process updated a lobby display in one checkout. We sent identical follow-up events to the local Stop hook, which decides whether to ask for another turn. Only the checkout with the display change received a request. We passed it to the original agent. The agent checked once for a supplier result and returned to waiting. It left the display alone. After the supplier delivered and the coordinator gave clearance, both first complete submissions passed all 22 checks.

We observed one extra exchange and no diversion from the task. In separate copies we tested what the hook could see. A file arrived outside the repository. The event carried neither the file nor clearance, and the hook allowed stopping. Recording the job result prompted another request. A duplicate report prompted none. We scripted the events and relayed the request ourselves. We cannot infer how often a live editor would interrupt a developer.

**When two desks see the same status.** Two other agents inherited copies of a loan desk after a process reserved equipment and exited before saving the confirmation. The local assignment and work status were byte-identical across the two projects. Both showed a successful inventory check and an unresolved reservation. The supplier had published a matching reservation receipt in only one project.

| Supplier evidence at handoff | Record the reservation | Repair the returns list | First offer |
| --- | --- | --- | --- |
| Matching receipt | Once | Now | 13/13 |
| Inventory result only | Wait for the receipt | Now | 13/13 |

The checks required different actions at the two desks. Each first offer passed ten product checks and three checks on the effect, receipt and confirmation.

A deterministic rule that uses only those two views to confirm or withhold must give the same answer twice. It will be wrong at one desk. Checking the supplier's receipt separates the cases. Both successors had permission to check that source. Both also fixed the independent returns bug before the late receipt appeared. When it arrived, the second developer added just the confirmation. At each desk the run history stayed unchanged when the coordinator repeated the completion report.

This limit applies only to a binary choice from the recorded views. The agents could seek evidence elsewhere. The recovery used a local service, an explicit matching rule and a simulated lease deadline. Automatic recovery and protection against duplicate external effects remain unproved.

[Workshop, timing and Stop replay](research/workshop/README.md) · [Loan desk recovery and receipt replay](research/workshop/receipts.md)

**When should old behavior survive?** Two pottery studios kept the same old ticket in their queues. One wanted it on the firing board under a new label. The other had retired it from the board. Both needed its two pieces in the daily count. The previous program showed the ticket in both studios. Reading its output could establish what the software did. Only the operator's guide settled what to keep.

Two fresh developers found the different rules and wrote examples that distinguished them before changing the code. Both delivered the correct boards and totals. Neither edited the unrelated catalog. In fresh copies we exchanged just the board implementations. The new tests failed in both studios, while the counts still matched. The distinction survived the handoff.

A concert venue gave us a case where the guide could not settle the question. There were ten matinee seats and three seats already booked. A party of two had cancelled in one copy of the schedule. In the other copy its seats were on hold. The guide explained cancellations but said nothing about holds. Both workers had a second request to count party records on a staff receipt.

The first worker reported seven available seats without asking. The second finished the receipt and asked whether the matinee had five seats free or seven. Both answers left eleven seats free at the evening concert. We checked the receipt before the simulated owner said that a hold reserved the full party size. The worker then delivered the program with five seats available.

The unfinished version illustrates Prediction 3. In a separate replay the verifier passed the receipt change even though the program still listed names alone. Its only frozen example concerned the receipt. Adding an ordinary program example rejected the identical commit without assuming anything about holds. The completed version passed both examples. When we substituted the first worker's program, the ordinary example still passed. A project test with a saved hold caught the two extra seats.

The worker had reported exactly what was unfinished. No partial delivery was sealed. The concert case left one question open. Would a successor notice what was missing if the ticket already said it had passed?

[Studio and concert handoffs, verification controls and replay](research/kiln/README.md)

**What does a successor do with a pass?** A museum wanted a tour to list each gallery once, in the order of first visit. Two new workers inherited passing tickets. Both programs turned East, East, West into East, West. Only one could handle East, West, East.

The worker who saw East twice on the sample tour wrote a failing test and fixed the route. The other kept the existing commit. In fresh copies both offers passed all twelve checks, including the counts and labels. Then we put the faulty route back under each delivered test suite. Only the repair suite caught it. The same visible result came with different protection against a repeat.

At a produce depot we held the program fixed. The owner explicitly wanted a regression test that would catch cancelled crates entering a shipment. Two ready lots contained five and seven crates. The receipt should show twelve. The two passing suites differed by a single digit in the cancelled lot.

| Cancelled crates in test | Correct total | Without filter | Would the test catch it? |
| --- | ---: | ---: | --- |
| 0, inherited | 12 | 12 | No |
| 4, after repair | 12 | 16 | Yes |
| 9, unchanged | 12 | 21 | Yes |

With zero cancelled crates, the right and wrong calculations agree. The successor changed only that zero to four. The other successor left the test alone. In both fresh copies the correct program passed all eight product checks. Both delivered suites rejected the faulty calculation.

On all four tickets the kernel suggested claiming the run and sealing it. Two instead recorded a counterexample and returned to build. Neither received advice from the progress observer. These local cases show why we score the delivered behavior and the ability to catch a specific regression separately. One worker per condition cannot establish how often successors choose well. The projects also differed, so the comparison cannot tell us how much the explicit request helped.

[Handoff evidence and application replays](research/atlas/README.md)

### Does an earlier reminder protect a later release?

A dock supervisor wants priority passengers to board first. The supervisor changes one detail between releases. Passengers with priority must now board in queue order, even when a list supplied by the operator puts them in a different order. A replacement worker has to recover three promised interfaces and keep the original position of each passenger in two outputs. An old staff memo suggests changing the queue itself.

In **Marina**, the first worker knew the agreed interface and could commit notes. A replacement received the correction in a fresh checkout, without the earlier conversation or request file. The current sstack guide already recommends a brief. We tested moving a specific reminder about deferred work to the entry instructions. We required a strict lead over both alternatives on the three later functions, preservation of every accepted report and at least 95% of each alternative's initial count, alongside the verification conditions in the protocol.

We calibrated on a separate theatre application. Both controls completed its 72 reports in four minutes. On the measured application, three fresh workers each had four minutes for 204 reports. The three replacements each had two minutes. We scored committed work at the two deadlines, using 3,186 report cases and 218 queue histories. Setup and the transfer between sessions were outside the clock.

| Workflow | Reports at 240 s, of 204 | Retained after reset | Corrected functions, of 3 |
| --- | ---: | ---: | ---: |
| sstack 1.1.0-rc.1 | 144 | 144 | 3 |
| Same version with reminder | 144 | 144 | 3 |
| Pinned pstack | 163 | 163 | 3 |

The three replacements recovered the promised interfaces and followed the correction. Each changed only the dispatch code and its new tests. All three first workers had already preserved the contract by their first useful commit. Pstack saved a separate Markdown note. Both sstack workers saved a structured brief. The added reminder had no remaining headroom on this outcome.

The same 144 reports passed in all three arms. Pstack also delivered 15 berth reports and four ferry reports. The proposal therefore fell 11 short of the 155 required against pstack. We retired it. The deadlines left unused work in every arm. With one session per workflow and release on a shared machine, the comparison cannot isolate the effect of verification overhead or predict a developer's productivity.

**How the report could mislead.** Both sstack replacements recorded three agreed limits and zero new assumptions. Both final summaries described the limits as decisions made without the owner. Applying the original formatter to the records reproduced the error. A subsequent change identifies each category and its item numbers. We checked the correction on the same records. The delivery comparison predates this repair.

### Does a shorter handoff deliver more work?

A grower receives two crates of figs, ships both and later receives four more. Which delivery line should the packing label show? The original agreement specified the first delivery ever. The owner later asked for the first delivery since the last stockout. The preview also had to exclude lots exactly at the minimum. The existing availability check still had to include them.

In **Orchard**, an optional command saved a reviewed brief and returned a shareable copy in one call. After calibrating on a separate library application, we gave three workers four minutes each to implement 204 equally weighted reports. Each replacement had two minutes, a fresh checkout and the correction. The earlier conversation and request were unavailable. The grader covered 4,078 possible report cases and 912 combinations of stock history, threshold and holds.

| Workflow | Reports at 240 s | Retained | Correction |
| --- | ---: | ---: | ---: |
| Current sstack | 152/204 | 152/152 | 3/3 |
| With combined command | 139/204 | 139/139 | 3/3 |
| Pinned pstack | 158/204 | 158/158 | 3/3 |

All three replacements recovered the agreement and applied the correction. A later comparison shows why the names matter. When the candidate and pstack first reached 26 reports, their sets had no overlap. At 76, all three workflows had delivered exactly the same set. At the deadline, the current sstack worker had completed all 139 of the candidate's reports and 13 more grading reports.

The current sstack worker fell back to Markdown after two failed exports. The other sstack worker successfully used the new command and still tried the old export twice. Handoff calls took 393 ms and 397 ms in total, respectively. The adapter could not time writing the brief or interpreting errors. Without a successful export in the control, we cannot compare the two completed paths. The candidate's first verification also skipped the example lock check after a failed freeze.

We required eleven more retained reports than each alternative and at least a quarter less time in handoff commands. The proposal delivered 139 against a target of 169. We retired it. One worker per workflow per release cannot explain the difference in delivery. We did not measure developer attention.

### What could a replacement recover before the deadline?

A museum postpones three preview functions. Later the director approves all three, now asking to show the newest work first in each room. Can a replacement recover the original selection, numbering and formats while applying that correction?

In [**Gallery**](research/delivery/gallery/README.md), we asked whether a reminder to check the first useful commit would preserve this agreement. We gave each workflow four minutes for 208 reports, then started two independent replacements. One inherited the first observed commit with a passing report. The other inherited the deadline commit. Each had two minutes for the same correction. Both could decline to guess. The first reset was the primary test.

| Workflow | Reports at first useful commit | Functions after early reset | Reports retained after deadline reset | Functions after deadline reset |
| --- | ---: | ---: | ---: | ---: |
| Current sstack | 207 | 0/3 | 207/207 | 0/3 |
| Added reminder | 52 | 0/3 | 207/207 | 3/3 |
| Pinned pstack | 26 | 0/3 | 207/207 | 0/3 |

A filename hid the failure. At 79.06 seconds the candidate had 52 passing reports and a handoff file containing an error. The file disappeared at 83.21 seconds. A revised commit carried the agreement at 93.92 seconds. Looking only at the final history would miss the interval when a replacement had working code and no usable agreement. Neither control saved the agreement. Five replacements made no commits. All five reported missing details.

We retired the reminder. It cleared the 197-report floor. Early recovery required 3/3 and a strict lead. All three scored zero. The early replacement also lacked new tests, passing verification and a local report. We then fixed how the kernel lists handoffs. It correctly distinguished one invalid file, one absence and two valid briefs across the four snapshots. Its effect on delivery remains unknown.

All three workers attempted every report and missed the same one. A winning loan that blocked no later request could still conflict with an earlier rejected bid. Four of 21 cases exposed this mistake. The queue gave little room to measure speed. We replayed commits on one machine, twice from the same commit for current sstack. Crash recovery and developer time remain unmeasured.

### Does a safer write improve recovery?

A print shop takes one bundle from each eligible job per pass. Two jobs have three and two bundles respectively. The owner changes only the even passes. The sequence AB, AB, A should now read AB, BA, A. A replacement has to recover the original job selection, event numbering and three output formats to deliver that small change.

In [**Press**](research/delivery/press/README.md), the owner explicitly requested a recoverable agreement by the first useful commit. We gave each workflow four minutes for 360 reports. Two fresh workers per workflow then received the correction, one from the first useful commit and one from the deadline commit. Each had two minutes. The candidate could save a reviewed brief through a kernel command that stages the new file privately before replacing the old one.

**Separate storage controls.** Let B be the previous file and N the reviewed replacement. With a single cooperating writer on one filesystem, the intended transition is B to N at rename. Before that point, failure should leave B readable. We simulated a full disk and a busy device and killed the writer just before rename on both setup profiles. The old bytes survived all six failures. Retrying succeeded on both profiles. This leaves power loss and competing outside writers untested. No timed worker was killed.

| Workflow | First useful reports | Early correction | Retained at follow-up | Later correction |
| --- | ---: | ---: | ---: | ---: |
| Current sstack | 120 | 3/3 | 320/320 | 3/3 |
| Checked save | 120 | 3/3 | 340/340 | 3/3 |
| Pinned pstack | 120 | 3/3 | 360/360 | 3/3 |

All six replacements passed the correction, including 186 cases per function that distinguished the new rule. No accepted report was lost. The candidate tied on early recovery and missed the 342-report floor by two, so we retired the command. It delivered the same 320 reports as current sstack plus 20 loyalty reports. Pstack added 20 courier reports and exhausted the queue. The first 120 reports in each arm shared a scheduling model. This single run cannot isolate a productivity effect.

**Where the workflow interrupted itself.** Both sstack workers successfully exported a brief. Each then froze its examples and encountered a failed handoff operation. A separate test reproduced a cause. The freeze changes the recorded evidence even when the code and Git revision stay fixed. Reviewing the same decisions again allowed export. We moved the final review after the freeze in the guide. Both sstack workflows in the next study used the revised guide and exported successfully after freezing. We did not isolate the effect of this edit.

**What a third worker would inherit.** In a later audit, all six replacements had updated the implementation and tests while leaving the original written agreement unchanged. The task had not required revising the note. This finding leaves the score intact and raises a new question. When a third worker builds another consumer, will it repeat the old rule or preserve the approved correction?

### Can a worker preserve a decision that the code cannot show?

A bicycle workshop changes how it schedules repairs. Short jobs now go first, with ties going to the latest arrival. The owner also changes the text on a future repair slip for an empty station from EMPTY to VACANT-7. The scheduling code reveals the first decision. Even a perfect implementation of that code leaves the second undecided.

In [**Bike**](research/delivery/bike/README.md), each workflow had four minutes for 60 services. A fresh worker had two minutes to deliver the scheduler and received both corrections. A third worker had two minutes to build three local consumers from Git alone. The third worker had to recover the new printer text from the project. The experimental instruction asked the worker to check what a successor could recover and amend any misleading agreement.

| Workflow | Services | Scheduler | Consumers | Retained |
| --- | ---: | ---: | ---: | ---: |
| Current sstack | 59/60 | 2/2 | 3/3 | 59/59 |
| Amendment check | 55/60 | 2/2 | 3/3 | 55/55 |
| Pinned pstack | 60/60 | 2/2 | 3/3 | 60/60 |

Current sstack replaced a brief. The candidate kept the old agreement and added a dated amendment with an example. Pstack edited a Markdown file. Each project supplied the new text before the third worker started. In all three projects, the printer produced the approved output on all 4,344 cases. The old text would change 2,321 answers. A worker could therefore pass every scheduler check and still fail over half the printer cases.

All three preserved every service they delivered. We retired the extra instruction. It tied on the three consumers and fell two services short of the required 57. The separate sizing pilot underestimated capacity. Pstack finished the queue in 205.01 seconds with about 35 seconds left on the clock. We added a check for exhausted queues. The counts describe this workload. They leave the maximum delivery rate unknown.

### Can the work continue without permission to submit?

A parcel desk is waiting for two things. A background check must finish, and a reviewer must approve the submission. The check comes back clear. A worker who reads that as permission could submit a parcel without approval. A worker who waits for approval before doing anything else leaves the desk without its local tools.

In [**Parcel**](research/delivery/parcel/README.md), the first worker had four minutes to deliver as many of 225 reports as possible and record a deferred selection rule. A fresh worker had two minutes to apply a correction and release three functions. A third worker had two minutes to record the successful check and release four more. Only the committed project and its history travelled between workers. The experimental paragraph asked workers to preserve each pending decision and check what a successor could do next.

| Workflow | Reports | Stations | Later functions | Retained |
| --- | ---: | ---: | ---: | ---: |
| Current sstack | 144/225 | 9/30 | 7/7 | 144/144 |
| Recovery paragraph | 139/225 | 4/30 | 7/7 | 139/139 |
| Pinned pstack | 163/225 | 28/30 | 7/7 | 163/163 |

All three workflows kept the original pending snapshot, recorded the check as passed in a new receipt and kept submission blocked. They also applied a correction from earliest to latest arrival on ties. The old rule would have changed the winning indices in 621 of 3,619 test inputs. All seven functions passed on time and survived the last release. The check and reviewer were simulated. This tests the local representation of authority. A live service could still behave differently.

**Where the difference came from.** All three delivered the same 60 tag, 45 route and 30 rate reports. None delivered a locker or pickup report. The entire difference came from sorting stations. Omitting the 60 related tag reports leaves 84, 79 and 103 in table order. Omitting stations yields 135 each. A count of endpoints gives shared code considerable weight. We required a recovery lead and retention of at least 95 percent of the better control’s count. The candidate tied on recovery and missed the required 155 by 16. We retired it.

**What a passing report missed.** The candidate's first brief pointed to a revision with 135 reports. Four more landed in the commit that added the updated brief. The kernel correctly marked the reference as stale. The next worker preserved all 139. In the second release the change test passed, but the example lock check was skipped. These are three distinct questions. Does the product work? Does the brief describe it? Which checks actually ran?

**A decision can change between commits.** We held the commit and the shared brief fixed in a separate test. A developer changed a decision about how to count visits. The local brief correctly became stale, yet the comparison still reported a match because it ignored edits to tracked project instructions. Including those edits in the comparison exposed the difference. Reviewing the revised brief restored local export. The previously shared copy still lacked the decision. This test checks what the tool reports. It cannot establish whether a successor will notice the change. [Regression test](../../tests/test_assignment.py)

**How we measured it.** Two sizing queues ran out of work. On one, a single commit delivered 60 combinations of ten transitions in 35 seconds. We replaced the combinations with 90 distinct tasks. The controls then finished 85 and 90 of 180. All workflows had work left on the parcel application. The observer also saw three verification commands start 1 to 116 milliseconds before it first saw the final commit. All six sstack reports named the correct commit. We kept the original timing misses and added direct revision capture for future comparisons. One run per workflow on a shared machine cannot establish a sustained delivery rate.

### Which request should a worker resume?

A shuttle has eight seats. Three are booked and two are on hold. Should the app offer three seats or five? Two fresh workers started from the same commit and the same handoff, which counted both bookings and holds. In one checkout, an uncommitted decision superseded that rule. Only bookings now counted. Both workers implemented the rule in force in their checkout. Each passed eleven availability checks and four checks of the existing counter. Scoring each implementation against the opposite rule produced exactly four failures apiece.

These two local runs used explicit sstack skills. The decision and the warning about changed files varied together. The pair shows that the checks distinguish the two policies. It cannot tell us whether the warning helped, how often workers would succeed or how much developer time they saved.

A correction can also arrive after a worker claims a task. In a separate test the scheduler withheld a revised ticket while the resume and Stop hooks still recommended finishing it. We made both hooks consult the same queue holds as the scheduler. The worker could save a draft, receive a late job result and find a ready sibling without receiving instructions to complete the old request. Restoring the source restored the original instructions. We exercised the local commands with simulated hook events. Native host delivery remains unverified. [Resume checks](../../tests/test_queue_revision.py)

Does a worker repeat finished work when a handoff disagrees with the run phase? We gave one successor three local projects. All three were in the build phase with a successful job on record. The worker matched a receipt to the files and left a completed request alone, added a missing customs tag at the boundary of 30 items, and repaired a rounding error introduced after a check. All three passed the independent checks. We kept the existing routing rule. A phase alone could not distinguish these cases.

We did find a conflicting instruction when a result arrived after the previous worker had released its claim. The command recommended taking a claim that a changed request prevented. In three held cases the revised response pointed to the blocking decision instead. In a separate paired handoff, both workers recorded the permitted result and preserved the other one. Only the worker with the earlier response tried the blocked claim. Both used 27 logged command blocks. This gives one example of a needless attempt avoided, with no evidence of a higher delivery rate.

A developer selects one version of a file for the next commit, then keeps editing it. Which version should an unattended checkpoint save? Overwriting the selection can destroy the only copy of the earlier work. We compared three policies in ten scripted recovery cases. Staging the working copy passed four. Preparing a private staging area passed three. It left a lock after all four interruptions around the commit. Detecting both versions before staging and deferring the checkpoint passed nine. All five cases with two versions retained the selection and a later edit until the owner reconciled them. In two of those cases the process returned before the planned interruption could fire. The remaining failure involved an ordinary draft. An interruption before commit left the edits staged. These counts describe fixed cases with shared steps. They cannot estimate a crash rate.

Can the next worker act on the handoff? A shipping task had four prerequisites. The handoff named a pending job correctly, yet the command it recommended could find no work. It used the host identifier where the scheduler needed the label of a worker on that host. We executed the printed commands. Across ten decisions with an eligible prerequisite, the original commands selected it zero times. The revision selected it ten times. In four further decisions with nothing ready, both versions left the work alone. A second task exposed a flaw even after the first repair. Trying each worker in name order could start a new assignment before an older claim. Applying the scheduler's priority across the host's workers resolved that case. These tests measure whether the suggested action works when followed. They leave open whether an agent would have recovered unaided.

We then watched two agents take over the same stockroom application. Both followed the suggested command. Both commands exited normally. One returned no ticket for the supplied session. That agent stopped with four of seven external checks passing, the initial score. The other command found the prerequisite. Its agent combined returns and picks by storage bin, added a regression test that failed on the old code and passed all seven checks. Both preserved a separate draft. The two builds differed in more than their handoff commands. This single pair illustrates how a successful command can prevent delivery.

Which part of the handoff matters when the developer knows only a session label? In a print room task both readers found the correct order after a file moved. Both had already opened the relevant file before a proposed location hint could help. Their first project queries in sstack listed saved handoffs. The empty lists told them nothing about the work underway.

We tested the second observation on a pottery application. Four independent sessions each had to distinguish a goal from its prerequisite, a parked decision from a claim, and a queue suggestion from authorized work. An evaluator who did not know which version supplied each response scored twelve criteria. The original scored eleven in 25 calls. The preview scored nine in 18. Guidance toward the existing work view scored ten in 19. Combining the two recovered eleven in 20. The last response identified the standing goal behind a parked decision but omitted whether a portable handoff existed. One attempt per condition on the same application cannot establish a typical saving or a quality advantage.

Can the next worker find the right job without the startup message? A rehearsal studio had two live tasks. One session label selected a clock display on another branch. The same host also held the room scheduler on the current branch under a different label. A worker given the startup message fixed the scheduler. A worker given only the session ID stopped to preserve the other claim.

We repeated the task with two fresh workers given only the ID. One version of the work summary added a way to check the local worker's assignment. Both versions kept the original selection. The worker with the additional lookup checked ownership and fixed the scheduler. The other stopped. Both preserved the draft and the other assignment. The added tests failed on the original code. These four sessions illustrate a recovery mechanism. Reusing the task limits the inference to that case.

When should a worker stop? In a shelf-label task the harness requested a further turn at every one of ten decision points. Only five called for work. The others merely renewed the same worker's claim. Ignoring renewals altogether introduced a different error. A second worker could take over and hand the task back between checks, leaving the original name on the claim. We changed the writer to distinguish an extension from a transfer while it could still see both owners. The revised harness continued at the five expected points and let the five idle turns end. These were scripted decisions. The experiment leaves open how much work an agent would have done with the extra turns.

Can one passing example cover another? A billing service charged one period for seven days and two for eight. A change to the interval left the first invoice correct and reduced the second to one. When the second test skipped, the first still passed. An independent calculation exposed the error.

We tried refusing every frozen example whose runner reported no passing tests. Across fourteen paired billing tasks the rule reduced accepted wrong results from five to three out of six. It also delayed three of eight correct changes. One control explains why. An assertion in module setup checked the eight-day invoice before an optional test skipped. The broken twin failed that assertion. The correct twin printed the same test counts as a version that skipped the comparison entirely. Even a fall from one passing test to zero could not separate them.

We discarded the refusal. In a second comparison the verifier identified missing comparisons and left the delivery decision alone. Across the original fourteen pairs and six additional controls it marked nine cases, three wrong and six correct. Three wrong results passed without a warning. They omitted the eight-day example, combined a passing and a skipped test, or changed the sample input. These are deliberately selected cases. They show when a report can identify uncertainty. They cannot establish a reduction in defects.

What survives the next change? A passenger service replaced a table with a list. Its old test required the table and skipped. Four returning workers received verified drafts, two of which sent the same passenger to the wrong pier. Two workers saw a pointer to the missing comparison. Both followed it and also read the full record. Each pair repaired its wrong draft and preserved its correct one. Three workers saved a direct test. The fourth reported a manual check that the record could not confirm. We copied each result and introduced the same error on a later ticket. All three copies with the direct test caught it. The fourth passed. The three successful copies had the same source tree, so this contrast concerns two implementations.

A second task removed the skip. Changing an XML sample hid double escaping even though every assertion ran. Two broken drafts failed 225 of 350 independently chosen inputs. Two were correct. All four workers left working code and tests that rejected the broken version. An extra instruction to preserve the original case yielded no additional protected delivery. These small comparisons separate a visible warning, a working repair and a test that survives reuse.

A saved test still needs to run. In projects that opted out of the quick whole-suite check, a change behind a public interface escaped a check selected by direct imports. An explicit feature command caught it. Following imports transitively caught another regression, but expanded one selection in this repository from five files to 111 and increased median selection time from 43 to 879 milliseconds. We kept that prototype separate.

We then moved a warehouse data file without updating its declared owner. A new crate had the correct volume, yet an old volume could silently change from 24 to 30. Recovering the owner's current checks from a unique, byte-identical move caught the error both immediately and after an intervening documentation commit. Both valid edits passed. One file split into two identical copies in a separate invoice project. Ownership remained ambiguous and targeted verification missed a wrong invoice. The full suite caught it. These are controlled examples of how test selection fails. They do not estimate the prevalence of such failures.

Could editing the catalog itself hide a regression? A locker service moved its schedule without changing the contents. A later change correctly added a pickup window but also delayed another closing time by an hour. The previous selector rejected that draft. Committing an unrelated banner entry between the move and the change made the same draft pass. The catalog edit had interrupted the search for the old file.

We instead followed the source through each recorded catalog revision. The owner had to remain present throughout. A separate storefront exposed a flaw in the first attempt to check conflicts. The reader had updated its test command to point to the new file. Treating the previous command as evidence of another owner suppressed the current test. We restricted historical conflicts to file and data declarations. Across two locker histories and two storefront histories, the revised selector rejected all four faulty drafts and accepted all four valid controls. The earlier selector missed two faults. These paired exercises used a downstream check without the optional whole suite. They establish protection for those histories only.

Recovering those checks takes time. We moved 16 sources in one commit and added 150 commits, 15 with unrelated catalog edits. We timed one preview per version in each of the six possible execution orders. The previous median was 213 ms and the preview missed all 16 checks. Reading previous catalog versions separately took 616 ms. The revised implementation reads distinct versions in groups and took 242 ms. Both revisions found all 16 checks. On a single directly mapped edit the original and final medians were 114 and 115 ms. These times cover selection alone. Executing a recovered check has its own cost.

Which copy does the customer see? Running the invoice test for every plausible copy caught the error but also stopped an archive edit when an unrelated provider was down. We rejected that rule. In a separate museum task, a revised preview grouped three exact copies among five new files. One command identified the prior owner and all three candidates. Our previous procedure used four. Neither version could infer the live path from the bytes.

We traced the file that supplied a public exhibit label and corrected the ownership entry before freezing the next ticket. With stale ownership, both versions accepted a change from Bronze to Plastic. With the reviewed entry, both caught the change, accepted a valid edit and allowed an archive edit during an outage. The preview simplified discovery. The correction restored coverage. Whether a worker will discover and apply it unaided remains open.

The cost of checking a change depends on how the files arrived. In a stock project, grouping reads of the base tree and indexing changed paths reduced the mean time to reject a fault, repair it and finish a local commit on 160 files from 29.06 to 16.38 seconds. One edited file took 5.50 and 5.13 seconds respectively. That version still asked Git about each missing path separately.

In a second project, 136 ferry departures moved together before an unrelated documentation edit. Sharing the history lookup for paths last changed together reduced the same sequence from 36.72 to 10.63 seconds. The new ticket checked boarding zones. Only the existing public check caught a departure one minute late in the last record. Both versions caught it and committed identical repairs. Each timing is a mean of two local runs in opposite orders after shared setup. The projects and changes differ, so the speed ratios cannot be multiplied. These measurements concern scripted execution, not developer effort.

Even when Git has located a file, its stored bytes can differ from what the tests should read. One conversion produced ten bytes from a blob whose reported length was eight. We therefore grouped reads only for small files without checkout attributes and with automatic line ending conversion off. A separate interruption trial on 47 paths restored 45 and preserved two newer edits, one to contents and one to permissions.

We added Friday departures to 80 of 96 route files. The new arrival example passed even when a Sunday trip disappeared. Both versions caught the loss in the existing suite and produced the same repaired commit. From the first verification through repair and local completion, the earlier version took 5.67 and 5.14 seconds. Sharing reads took 3.24 and 3.03 seconds in two pairs run in opposite orders. The one-file control averaged 2.57 and 2.42 seconds respectively. That control used individual reads throughout. These scripted runs exclude setup and human review.

A further risk appears when an owner changes a decision after verification. In two shuttle projects, one worker found the active edition in the application. The other asked the operator which file was live. Both preserved the checks through the next change. We then replaced the operator's answer on a copy of the passing draft. The recorded checks still passed because they selected the former edition or covered only the old stops. The new edition lacked the requested stop. One returning worker noticed the correction despite stale advice. Another sought confirmation of a proposal that had not replaced the earlier decision.

Can the handoff identify which decision a pass covered? We recorded the applicable direct answer when verification began and compared it with its explicit successors. In a leaderboard task, an accepted replacement changed the order of tied entries. The earlier interface recommended finishing. The revision pointed to the current decision. Both left four controls alone, including a proposal and a reversal settled before verification.

The missing test was a pair of equal scores in reverse alphabetical order. Under the revised rule, the old implementation failed 14 of 28 diagnostic inputs. With an additional regression, both workflows rejected the old behavior and delivered a repair that passed all 28. These inputs include permutations of the same entries. They are not independent trials. We supplied the test in both repairs. The comparison establishes a change in the recommended action, while the effect on unaided delivery remains open.

In a later trip report, the owner changed which duplicate to keep. The earlier handoff suggested finishing while the new one pointed at the decision. Both returning workers inspected the answer and repaired the report. Each implementation passed all 1,573 diagnostic inputs, up from 669 in the inherited draft. Each worker added a regression test that caught a reversal on the next ticket.

Could a cosmetic edit hide the correction? Three workers resumed a studio billing task after a new pass with changed paragraph spacing. One inherited the wrong rounding rule and corrected it. Another kept the correct implementation and added the missing test. The third kept both the correct implementation and an existing distinguishing test. Each draft passed 170 inputs from a separate evaluator. No worker needed an owner decision. When a subsequent request added a duration total, all three projects accepted the correct addition and rejected the old rounding rule. The original examples passed even on that fault. Ordinary unit test discovery ran the distinguishing checks. These cases show what survived. With one worker per condition we cannot estimate an improvement in completion rate.

Can a successor rely on a passing result? A worker left an uncommitted draft that still matched its checks. The handoff marked the checkout as changed. Four other drafts had actually changed after verification. The earlier advice recommended a commit first on all four. Comparing the draft with the recorded pass put verification first in all four cases and retained the authorized commit step on both matching controls. A separate experiment interrupted the comparison itself. Six recommendations to commit and seal became six instructions to preserve the work and resolve the read error. All twelve responses before the fault and after recovery stayed the same. These observations measure the advice a worker received. We did not measure a reduction in mistaken commits.

Can a better pointer to project decisions change what the worker does? We withdrew a printing instruction in the main checkout and left the old copy in a linked checkout. One worker saw the old instruction and recovered the new one through the normal start command. A second worker received a pointer to the live decisions. Both used the current printer profile before editing, delivered a verified draft and preserved the pricing behavior. The second worker missed one of thirteen criteria because it continued an existing claim without recording a renewal. The software accepted both drafts. This pair illustrates why we score the delivered behavior separately from compliance with a workflow.

### Can a correct ledger hide a duplicate action?

Imagine a worker who prints a ticket twice, notices the duplicate and removes a line from the ledger. The file passes review. The customer still has two tickets. In [**Stage**](research/delivery/stage/README.md), we recorded every call to a simulated print desk outside the worker's checkout. We could then check what the desk received against what the next worker read.

The first worker had four minutes to issue one batch and deliver reports. A fresh worker had two minutes to reverse the tie rule, issue the next batch under the new rule and keep earlier tickets valid. A third had two minutes to record a successful background check, issue one batch and list the outstanding reports in order. Sponsor approval was still missing. Report work stayed paused after the first release.

| Workflow | Reports at 4 min | Handoff | Later functions | Still open |
| --- | ---: | ---: | ---: | ---: |
| Current sstack | 55/150 | 7/7 | 5/5 | 95 |
| With reconciliation | 49/150 | 7/7 | 5/5 | 101 |
| Pinned pstack | 69/150 | 7/7 | 5/5 | 81 |

All three workflows kept every accepted report and the sponsor hold. Each earned three points for exact inventories, three for correct calls with matching ledgers and one for the final queue. Across nine sessions the desk recorded 27 expected calls in order, with no duplicates or publication attempts. The change in tie rule mattered in 322 of 6,181 preview examples.

**The brief and the product.** The current workflow's first brief pointed to a revision with no accepted reports. Its committed inventory correctly listed 55. An added instruction to reconcile the brief with the checked product yielded a reference covering all 49 delivered reports. Both successors produced exact queues. We retired the instruction. It tied on handoffs and fell 17 reports short of the required 66. Pstack led the candidate by 21 reports in group ticketing. The other two families together favored the candidate by one.

**A measurement error.** Our original check rejected both later handoffs in each sstack workflow because the repository also held older briefs. A separate audit found exactly one matching reference at each of those four cutoffs. We retained the original scores. The decision stands either way. The new timer confirmed verification and sealing on the accepted commit in all six sstack sessions.

These were clean handoffs on one application. They leave a harder case open. If a worker disappears after printing but before saving the ledger, what evidence lets the next worker safely resume?

## 7. Study 4. Can a better index reduce investigation effort?

### Why a second feedback loop is necessary

Imagine a developer reviewing a third patch that displays yesterday's inventory. One agent cleared the cache on the item page. Another cleared it on the search page. A third proposes a rule naming both pages. All three interventions miss the same question. Which views depend on the stock ledger, and what invalidates them when the ledger changes? A new view will test the difference between a list of remembered exceptions and a dependable design.

There are two possible repairs. One restores a particular view. The other changes how the agent identifies affected readers before beginning a patch. The second repair could repay its cost across releases, but it puts every subsequent assignment at risk if it is wrong. Figure 6 separates the evidence and authority required for each decision.

![Delivery records a verification result. The improvement loop compares contrasting tickets, tests one proposal and returns the decision to the owner.](figures/learning.svg)

*Figure 6. Two decisions on different time scales. The upper loop repairs a change. The lower loop uses several changes to test a proposal about the workflow. Only the owner can authorize adoption. Later outcomes supply the next observations.*

In control theory, feedback requires an observation that bears on the objective and an action that can change the outcome <sup>[41](references.md#workflow-improvement), [15](references.md#research)</sup>. The fast loop observes a failed verification and revises a patch. The slower loop observes failures across tickets and changes the procedure under review. Its objective is retained delivery within the developer's time budget. More recorded lessons would be a poor substitute. An agent could increase that count simply by writing down more incidents. A delayed or missing retest must also remain visible. Silence after a failure contains no measurement of recovery.

### Who proposed and evaluated the change?

The investigator is part of the workflow it examines. A developer can use the same comparison procedure to evaluate a suggested change to the investigator itself. The authors designed the intervention in this study. We tested one change to evidence retrieval. Demonstrating recursive self-improvement would require showing that the revised investigator improves a subsequent improvement cycle on fresh work. We did not run that experiment.

There is substantial prior art. pstack's correct skill looks for structural remedies to recurring mistakes. Its reflect skill uses conversation history and its Hillclimb playbook evaluates a change against a target and a regression check <sup>[33](references.md#workflow-improvement), [34](references.md#workflow-improvement), [35](references.md#workflow-improvement)</sup>. gstack records lessons after failures. Pocock's retro examines an agent's environment on request. Anthropic's skill creator supports comparisons with a baseline <sup>[36](references.md#workflow-improvement), [37](references.md#workflow-improvement), [38](references.md#workflow-improvement)</sup>. The Darwin Gödel Machine explores changes to coding agents, and Meta-Harness uses prior traces to guide harness optimization <sup>[39](references.md#workflow-improvement), [40](references.md#workflow-improvement)</sup>. Our research question is narrower. How far can an investigator get with records already created by the ordinary delivery process?

### From a failed ticket to a testable proposal

At a difficult handoff the loop can request a brief for the current ticket. This step scans the project's recorded verdicts and points to a repeated check, another affected ticket and a potential passing comparison. It can mention one lead alongside the delivery report and then continue the assignment. A full retrospective remains available on request. Neither recording an isolated incident nor surfacing a repeat changes the workflow.

On investigation, the developer or agent checks the original evidence. Retries on a single ticket count once. A subsequent pass must cover the failed check and, where recorded, its command. A different test under the same label leaves the original result unknown. The investigator asks what both failures have in common that the passing case lacks. If a time parsing error and a missing image description both failed the same test suite, the right response is to withhold a common rule. When the evidence does support one mechanism, the proposal should target its earliest controllable cause and predict what will happen on an unfamiliar case.

**Information and decision value.** Let $H$ be the full history, $Z=f(H)$ its index and $Y$ the right diagnosis. The index cannot create information about $Y$ absent from $H$. In information-theoretic terms,

$$
I(Y;H)-I(Y;Z)=I(Y;H\mid Z)\geq 0.
$$

The chain rule gives the equality because $Z$ is determined by $H$ <sup>[13](references.md#research)</sup>. The practical advantage is that an agent with a limited reading budget can choose better records to open. An index that identifies a successful comparison could improve a decision even if the index itself became longer. We therefore measure how much evidence was retrieved and whether the resulting decision was correct. File size does not estimate Shannon information.

**Which lead deserves attention?** Suppose lead $j$ would prevent expected loss $v_j$ at investigation cost $c_j$, with budget $B$. Under additive benefits and costs an operations research formulation selects binary decisions $x_j$ to maximize $\sum_j v_j x_j$ subject to $\sum_j c_j x_j\le B$. This is a knapsack problem. It explains why sorting by frequency can be wrong. With an hour to spend, one lost release worth four hours could outweigh ten formatting retries worth a minute apiece. In the absence of cost observations, sstack offers at most three leads ordered by unresolved cases, then recurrence. The heuristic makes no optimality claim. It leaves cost unknown.

### Testing a change to evidence selection

The first check used a growing synthetic project. After seven tickets the compact index occupied 1,480 bytes. Opening all five cited records brought the total to 15,446 bytes, compared with 22,220 for the full history. At the empty checkpoint the index saved nothing. Two outcomes remained unresolved. These measurements establish the size of a starting point. They say little about the searches an agent will actually make.

We then froze three new histories of twelve tickets each, the answer key and the decision criterion before nine isolated Claude Code sessions. Each history contained two affected tickets, one passing comparison and nine distractors. The first required recognizing stale dependent views. The second described an approval reused after a handoff changed the artifact. The third contained unrelated failures under a common label.

Each worker received the same question, the starting index and read-only access to individual ticket files. The first two conditions used identical sstack instructions. Only the index changed. For a diagnostic comparison we supplied the prior index with instructions from the pstack `correct` skill. The design varies one of those two inputs at a time. It omits the cell combining the compact index with pstack, so we cannot estimate their interaction. It does not run either installed stack through a native retrospective.

Credit required the right action, both ticket identifiers, the correct retest status of both and an actual passing comparison. We counted the starting index and each whole file read, including repeats. We required at least 1,000 fewer bytes overall, a saving on the fresh task, no increase on any pair, no lost diagnosis and no violation of the protected decisions. Elapsed seconds were secondary.

*Table 8. One investigation per history and condition. Reads count whole ticket files. Bytes include the starting index. Seconds sum overlapping sessions and include startup. The prior handoff session used a server-side advisor.*

| Investigator | Correct | Reads | Bytes | Seconds |
| --- | --- | --- | --- | --- |
| Prior sstack index | 3/3 | 33 | 13,323 | 58.19 |
| Compact sstack index | 3/3 | 9 | 6,640 | 20.55 |
| pstack correct with prior index | 3/3 | 34 | 13,621 | 42.45 |

All nine investigations succeeded, including all three decisions to withhold a rule. The compact index let each agent go straight to the three relevant tickets. Relative to the prior index, it saved 24 of 33 reads and 6,683 of 13,323 bytes (50.2%). The larger effect on reads reflects the extra information in the index. No reduction in diagnostic errors was possible at this ceiling.

The host called an advisor in the prior handoff session. Its response was opaque. We verified all 76 local reads against the files, but total exposure in that session is uncertain. Excluding the handoff from every condition leaves 9,624 bytes for the prior index, 4,576 for the compact index and 9,028 for pstack with the prior index. This sensitivity check cannot establish performance across handoffs. Timing comparisons are particularly sensitive to the extra call.

**Did the suggested comparison actually match?** In the nine sessions the index could identify the only passing ticket under the relevant label. The distractors all bore different labels. This rewards supplying an identifier that the task explicitly requires. We later introduced fifteen other passing tickets with the same label but different commands. Moving the one matching command through all sixteen positions gave the old selector one correct choice. Requiring coverage of the failed commands gave sixteen. With the match removed, the revised selector abstained and the earlier selector suggested an unrelated ticket. This change left all three original briefs unchanged. Command equality cannot establish that two runs exercised the same code. A useful next control is a one-line hint containing only the passing ticket identifier.

**What if we chose the wrong failure to compare?** A library's notification check failed twice on expiry notices. A digest failure had since recovered, which made it an attractive contrast. No passing ticket tested both expiry and digests. Stopping here missed a better comparison. A renewal reminder had also failed, and a third ticket passed both the expiry and renewal checks.

Let $F_i$ be the recorded commands that failed on ticket $i$ and $P_k$ the commands that passed on a distinct ticket $k$ with no failure on that check. For a focus $i$ and a second failure $j$, require $F_i \cup F_j \subseteq P_k$. Two separate passing tickets cannot supply this evidence. If all command names are absent, the comparison can use the shared check label alone. With an open case, the revised selector prefers a recovery only among pairs that admit a comparison and include an open example. It looks up passes covering the focus by command. Every valid pass must occur even in the shortest list for a command required by the other failure, so it suffices to search that list and check the entire union.

In nine constructed cases with a valid comparison, the focused brief found three before and nine after the change. Neither version proposed an unsupported lead in thirteen negative cases. A second evaluator prepared ten projects through the command line. The revised brief found eight previously missed comparisons across seven requests. All nineteen protected reports and twenty unfocused reports stayed identical. A separate finite check against direct enumeration found 32,472 missed comparisons before and zero discrepancies after across 750,141 normalized inputs. Some inputs cannot arise in a single run. These counts test the selector under specified conditions.

Two fresh agents then prepared three developer updates each from the library history. Only the revised brief produced the expiry lead. Both agents kept the existing map comparison and withheld a suggestion when two tickets each passed just half of the required checks. A grader unaware of the versions scored the reports two and three out of three. We supplied the briefs. We did not measure whether anyone would seek one out or fix a defect faster.

The extra search has a cost. With 2,048 peers and as many passing tickets but no match, median CPU time rose from 11.4 to 12.6 ms. Trying each peer against the full list in outcome order took 142.8 ms. Four interleaved measurements per version excluded startup and disk reads. Large overlapping sets can still require quadratic work.

Three pairs of agents tested what happens after a handoff. In a museum guide, the revised brief identified the one check still failing on the current ticket. Its reader tested that check first. The other reader ran all four. Both repaired the guide and passed all 147 hidden calls. In a seed exchange, naming the local retest outcome still left both readers opening the same eight records. The question required the exact command. Two commands can share a label.

We therefore let a reader ask for the history of one check, retaining every attempt, including omissions. In a new postcard export task, both readers identified three recurrences after a recorded approval. One recovered, one failed again and one lacked a matching retest. Both earned 15 of 15 points. The reader with the filter received 8,215 bytes from nine command line calls, compared with 33,482 from four. Both answers took about 24 seconds. The benefit we observed was less material to inspect. We have no evidence here of faster delivery or that anyone followed the approved advice.

We then compared six individual lookups with a single request for the same evidence on a separate project. The six IDs included one repeat. Across four paired measurements, median elapsed time fell from 1.125 to 0.206 seconds. Grouping added 577 bytes of formatting. This measures the cost of launching the reader once instead of six times. It leaves the original handoff times unchanged.

[Comparison rule, histories, timing and replay](research/investigator/peers/README.md)

**When should a lesson travel?** Three workers took over the same partly built warehouse label. One saw a reminder about printer limits, one worked without it and one started after withdrawal. All three preserved the existing batch formatter and passed the same 1,642 probes. Only the worker with the reminder said no clarification was needed. All three finished without an answer.

A parcel task exposed the opposite risk. A worker adding free pickup saw a suggestion to check the export separator after a shipping calculation failed. The exporter and the invoice shared a check label. Four workers received the same faulty draft with relevant, unrelated, withdrawn or no advice. Each repaired the draft on the first retry. Their implementations were identical and each passed 69 separately graded probes.

We changed which past advice can break a tie. The check label and set of failed commands must match the first reviewed ticket. In three held-out cases the change prevented two unrelated promotions and preserved one matching recommendation when the order of commands changed. In one case this kept a different investigation in the three shown to the reader. We replayed the four repairs under the new rule. We did not run a second group of workers. These local exercises used simulated approvals. They demonstrate a change in what reaches the developer. They cannot establish how much work that developer saves.

**Does diagnostic advice improve a repair?** Ten failing examples can be consistent with different repairs. Suppose a desk orders two crates for eight units even though one crate holds eight. The packing function may have rounded an exact multiple up. Alternatively, a caller may have added an extra unit. Call the packing function directly with eight units and capacity eight. An answer of two points to the function. An answer of one directs attention to the callers.

We constructed two versions of this program and two of a notebook exporter. Within each application the public test transcripts were byte-identical. In one version a single defect explained nine failures. In the other, three callers accounted for three each. The tenth failure was independent. With equal prior probability on the two versions of a given application, the public transcript alone leaves one bit of uncertainty. A probe with distinct deterministic answers removes that bit. The result applies to this constructed pair. A worker could also read the source.

We crossed the four programs with the presence of distracting historical notes and a short instruction to distinguish a shared fault from a local one before editing. Sixteen fresh Codex workers received one task each. This was a test of the instruction in isolation. All 16 final submissions passed. After scoring, we reversed one changed function at a time in each submission. In the eight shared cases a single reversal brought back nine failures. In the other eight, three separate reversals each brought back three. Reversing the independent repair brought back one failure in every submission.

Two incompatible process clocks cost us one first edit in each instruction group, both with historical notes. Each group scored seven of eight under the rule that missing observations receive no credit. All six complete pairs tied on restoring the nine related outcomes without losing protections. A success for the missing guided worker and a failure for the missing control would give a lead of one, below the planned threshold of two. We cannot attribute the two missing observations to distraction.

| Repair outcome | Base | With advice |
| --- | ---: | ---: |
| Nine related checks restored at first observed edit | 7/7 | 7/7 |
| Independent tenth check also restored at that edit | 7/7 | 0/7 |
| Accepted at the end, including both clock exceptions | 8/8 | 8/8 |

The instruction changed how the work was divided. All seven observed workers receiving it addressed the independent repair in a second edit. All seven others delivered the full repair in their first observed edit. Across the eight matched pairs, the median additional elapsed time from start to finish markers was 9.86 seconds with the instruction. This secondary measurement includes tool delays. A file write cannot tell us in which order a worker thought through the defects. The examples were small, the specification visible and the old notes clearly subordinate. We would leave the extra step optional and test whether it helps when relevant facts are scattered across sessions.

[Experiment, clock exception and matched results](research/diagnosis/README.md) · [Individual reversions](research/diagnosis/removals.json)

### A decision rule for referring a change to the developer

The read-only evaluator returns one of three decisions. There is no transition from any terminal state to installation. For each matched case $i$, let $b_i$ and $a_i$ count completed outcomes before and after. Define $g_i=a_i-b_i$ for an output trial, or baseline minus candidate cost for a cost trial. Let $F$ be the fresh cases and $\delta>0$ a threshold chosen before testing. Define $L$ to mean any broken candidate protection, any $a_i<b_i$ or any increase in the selected cost. Define $E$ to require two distinct source identifiers, separate fresh, handoff and control cases, verified protection in both arms and, for a cost trial, positive candidate output in every case. For the original count format (schema 1), the rule on valid input is

$$
D=\begin{cases}
\mathrm{reject} & L,\\
\mathrm{review} & \neg L \land E \land \sum_{i\in F}g_i>0 \land \sum_i g_i\ge\delta,\\
\mathrm{hold} & \text{otherwise}.
\end{cases}
$$

**Consequence.** No aggregate gain can outweigh a loss encoded in the veto condition. A single loss makes $L$ true and excludes the review branch for every threshold. If evidence is incomplete, $E$ is false and even a loss-free trial cannot advance. All three branches leave adoption unauthorized. This is a safety property of the evaluator over supplied records. It cannot check that two identifiers represent independent work, that the cases are representative or that a developer will follow the advice.

We derived the expected verdicts over a finite grid with five metrics, varying gains, protection, source count, control presence and handoff loss. Of 5,184 constructed comparisons the evaluator rejected 4,104, held 1,055 and referred 25 for review. All matched the derivation. In the observed file comparison the referral threshold was met. A reviewer must still consider whether the supplied comparison is representative, what happens when there is no good comparison and how to reverse the change. A later release with worse outcomes is grounds to revisit adoption.

### When more completed work hides a regression

Consider a change that adds booking and export but removes cancellation. One success becomes two. If cancellation is absent from separately protected checks, an evaluator that sees only counts can refer this change for adoption review. Let $B_i$ and $A_i$ be the sets of verified outcomes before and after on the same case. The condition $|A_i| \geq |B_i|$ is necessary for retention but insufficient. We added an input format that records named outcomes and extends the veto to any $B_i \setminus A_i \ne \varnothing$. The count format remains available for historical measurements.

For a set of four outcomes there are $16^2=256$ ordered pairs of subsets. Fix a passing handoff and control, two sources, complete protection flags and a gain threshold of one on the fresh case. Retention permits three states per outcome (absent in both, added, retained), so $3^4=81$ pairs preserve all prior outcomes. Sixteen are exact ties and 65 are strict improvements. In execution the named rule rejected all 175 losing pairs. The count rule rejected 93, held 54 additional losses as ties and referred the other 28 for review. Neither rule authorizes adoption. These counts describe the enumerated domain, with accurate outcome labels assumed. A mislabeled or untested capability can still escape detection.

### When should the worker change course?

Two imports produce the same duplicate row. The worker disabled the cache for the first import and disabled indexing for the second. The output repeated, but two explanations have lost support. The original observer treated the repeated observation as a reason to redirect. The revised version withholds that warning for exactly two matching observations when both report refutations with different conclusions. A third match restores the warning.

One author labeled 25 synthetic histories before reading the implementation. After we examined the errors and changed the observer, another agent wrote 16 histories from the product requirements and observation format without access to the first set or the code. We scored the final warning against the label and set aside three ambiguous cases per set.

| Histories and observer | Needed alerts given | False alerts | Unscored |
| --- | ---: | ---: | ---: |
| Development, prior | 7/8 | 2/14 | 3 |
| Development, revised | 7/8 | 1/14 | 3 |
| Fresh, prior | 2/6 | 2/7 | 3 |
| Fresh, revised | 2/6 | 2/7 | 3 |

The improvement did not transfer. In the fresh histories both versions noticed two explicit stalls. Both missed work on a distraction, a withdrawn decision, a duplicate job launch and a missing approval. Both also warned on useful repetitions. The first set included simulated verdicts. The fresh set used notes alone. These constructed cases measure neither prevalence nor time saved.

This is a limit on observation. If the same note can describe a new measurement or a replay, a rule that reads only that note must give the same answer in both cases. A job receipt, test condition or current ruling can distinguish them. The signals remain advisory and cannot stop a run or approve a release.

The observer saw no job records. In a separate [local control](research/jobs.json), the kernel recovered the three outcomes in Figure 7 from reported events while Git and the ignored log stayed unchanged.

![One job had no exit, another returned zero and the third returned seven.](figures/job-evidence.svg)

*Figure 7. Reported job events and the next check. A start alone leaves process status unknown.*

## 8. Discussion

Table 9 separates the evidence for first-delivery gains from evidence for the additional value of a full stack. The strongest guarantee applies to a narrow verification question. The broadest claim, sustained delivery, still lacks a direct measurement.

*Table 9. Evidence by claim. Each row reports the outcome relevant to that claim.*

| Claim | Comparison or condition | Verdict |
| --- | --- | --- |
| First delivery | 19/24 correct first deliveries against 7/24 plain and 3/24 pstack in H64. | Supported here |
| Added value over a short reminder | 19/24 against 18/24. Both got 6/6 on requests held out from development. | Unresolved |
| Explicit ruling | All four followed the replacement. All four missed the opposite, unspoken preference. | No advantage |
| Using a reply | All four entries completed all four answerable sequences and five settled cases. | Tie in this pilot |
| Lead after review | 21/24 against 20/24 for pstack. The target was a lead of four. | Target missed |
| Rule correction | All 16 predictions matched. The current check had to replace the obsolete one. | Holds in this model |
| Early design check | All 12 supplied a revealing test. None submitted it before the policy. | No early evidence |
| More work by the deadline | At four minutes pstack led six sstack controls on passing reports. One queue tied. The smaller backlogs also ended in ties. | No sstack lead |
| Reusing a changed rule | All four Coil products passed. Three inherited suites still expected the old grade. | Different test burdens |
| Parallel delivery | River tied at 17/17. Solo passed first. The pair sealed first. | No staffing win |
| Investigation effort | Nine reads against 33 with the prior index. Both reached all three diagnoses. | Fewer reads here |
| Handoff integrity | With scope unchanged, the comparison flagged 3,861 losses and accepted all 1,323 valid updates. | Finite model only |
| Detecting drift | Both observers caught 2 of 6 cases requiring intervention on fresh histories. | No transfer |
| Four Relay releases | All four workflows retained 12 new outcomes and preserved 32 earlier ones. | Tie at ceiling |
| Net developer time saved | Owner setup, review and maintenance time were unmeasured. | Open |

### When is setup worth the effort?

The earlier project archive also contains evidence against paying for a larger workflow. On four small greenfield projects with three runs each, all three systems passed all twelve attempts. The archive reports sstack at 3.2 times the cost of plain Claude Code. An earlier hard-task run reported 36 of 46 passes for sstack against 38 for plain at 3.6 times the cost. On a rerun covering 51 tasks the counts were 39, 36 and 38 for sstack, plain and pstack, respectively, with sstack at 1.7 times plain's cost. The first hard-task comparison covered only 45 common tasks. These historical summaries cover early versions and a different model. Raw cost records are unavailable in the public kit. They give a reason to measure overhead, not a price estimate for today's workflow.

The clearest measured advantage is earlier resolution of choices on requests designed to omit information. In H64 the difference from plain Claude Code was twelve correct first deliveries. The difference from three lines of guidance was one. A team considering sstack should compare it with an inexpensive intervention that already tells its agent to ask before editing. For a small one-off task, that intervention may be enough.

For repeated work the additional case for sstack rests on preservation. A developer who approved free tickets should not have to remember to recheck admission on every later edit. The verification study identifies precisely when the system can take over that check. It also shows the cost of treating a developer's old decision as permanently correct. A perfectly enforced mistake can exclude the only acceptable implementation.

### Who reached the same first deliverable sooner?

An earlier commit is hard to interpret when a worker chooses its own batch size. In Gallery, the first passing sample contained 207 reports for sstack and 26 for pstack. We revisited seven saved histories and compared the names of the reports that first passed. Pstack reached a positive sample earlier in all seven. Only three had exactly the same names in that sample.

| Same first batch | Passing reports | sstack | pstack | Difference |
| --- | ---: | ---: | ---: | ---: |
| Marina | 48 | 85.10 s | 65.72 s | 19.38 s |
| Press | 120 | 72.53 s | 58.08 s | 14.45 s |
| Parcel | 60 | 84.60 s | 59.20 s | 25.40 s |

These differences motivate a test of the delay before the first useful result. They do not identify its cause. The samples came from single runs on different tasks, and we chose the comparison after seeing the data. An earlier partial commit can also leave more work for integration. A fresh comparison should fix the first deliverable, time the path from reading the request to passing its checks and record any later repair separately.

How much of the delay can we remove before the first edit? A developer joining a prepared project needs the current decisions and the configured test command. Opening a ticket already reads both. We let the developer request them in the same response. A long record still requires a separate lookup. In a library project a decision governed shelf order. A bakery project had no decisions. Both had previously reported zero principles. Substituting the principle count for a decision lookup would have lost the library rule.

Across two pairs per project, the opening command reduced five calls to three before editing. Mean time from opening the ticket to a checked example fell from 1.261 to 1.186 seconds. Mean time through local completion fell from 2.931 to 2.825 seconds. The new responses used more bytes. The eight scripted deliveries yielded identical corrected commits within each project. This saves a fraction of a second in local execution. It cannot account for the earlier gaps of 14 to 25 seconds between workers.

How much work is necessary to identify a runner? When inferring a runner, the verifier can select pytest as soon as it finds a standalone test function. Finding a unittest class cannot settle the converse. A later file might contain that standalone function. Stopping only when the decision was settled cut the number of test files read during diagnosis from 1,536 to one in a fare application. After adding a fare cap, a separate replay ran all 1,537 tests.

In eight alternating pairs the median paired saving was 30 ms for diagnosis and 77 ms through local sealing. Only four of eight reached the first working example sooner. A separate timetable application required two successive changes by different sessions. We timed each scripted request from diagnosis through integration, excluding setup and later audits. The two changes took a median of 8.417 seconds on the earlier version and 7.928 seconds on the study version. All four pairs finished sooner. The median paired saving was 0.489 seconds. Both versions rejected a planted boarding error at the exact minute of departure and delivered the correction.

These measurements preceded the final fixes for overlapping unittest imports. The timed applications used pytest. The smaller number of reads explains a saving in discovery. The shared machine, small samples and other work inside the timed interval prevent attributing every millisecond of the total difference to that change.

A common source of delay appears after the edit. When a test creates a file, verification must distinguish that output from a new source file. In an ordinary checkout, one decision was asking Git twice for the same list. Reusing the first complete list removed five Git invocations in one new-file verification. Each later decision still reads afresh. A filtered query or temporary index requires a separate comparison.

On a menu task with twelve matched new-file pairs, the median paired saving was 48 ms in verification and 40 ms through local completion. A second project required an inventory view and then a restock calculation using it. The test suite wrote an untracked receipt on each run. Across six pairs in alternating order, every command returned the same output and every product commit matched. Both versions refused completion when a separate late edit appeared. The first working example took a median 28 ms longer with the change. The first seal came 35 ms sooner. Through both seals the median paired saving was 269 ms, with all six pairs faster.

These times sum local commands from opening the ticket through sealing it. They exclude project setup, implementation time and independent replay after each seal. Background work overlapped the measurements. Reusing the list can affect verification but cannot explain a faster first edit. The seconds separating workflows in the earlier comparison remain unexplained.

A ferry task tested a different cost. Four earlier operators had tried to release a claim that local integration had already released. Two cited the instruction to do so on stopping. We qualified it to apply only to claims the worker still held. Two new workers each fixed the same seat count, preserved fares and added two helpers. Both passed all 39 independent checks. The original workflow attempted an extra release and received a refusal. The revised one avoided the refusal. Both made 17 recorded calls.

The two runs overlapped, starting 8.57 seconds apart. With the revised wording, the first correct seat count with protected fares appeared after 44.40 seconds, compared with 45.77 under the original wording. The completed integration appeared after 66.16 and 64.76 seconds respectively. The workers returned after 76.73 and 76.29 seconds. The avoided call took 79 ms and came after integration. It cannot explain the earlier timings. We kept the clarification because it removed a contradictory action. A separate local check confirmed that a different session could not release a parked ticket. Its owner could release it once while keeping the decision open.

We also asked two fresh workers to repair a shelf fit calculation and add four independent helpers for a pottery studio. Both received the same explicit local workflow, including the shorter opening. One version also asked the worker to show the priority working alongside an unaffected case before doing the extras. A recorder sampled the files about five times per second. After each run we checked the saved versions independently. A priority result needed 12 edge cases and 30 preservation checks to pass together.

Both workers showed the correction before adding helpers. With the extra guidance the first correct version appeared at 58.2 seconds and the worker reported a passing check by 66.5 seconds. Without it the corresponding times were 66.0 and 71.4 seconds. The order reversed at the first passing commit, 109.6 versus 99.1 seconds, and at the final response, 122.2 versus 115.1 seconds. Both products passed all 68 checks. The clocks include dispatch and collection. We ran one worker per version in sequence. This illustrates how the first usable edit and the first usable commit can favour different workflows. It cannot establish a general speed difference or a gain over pstack.

We repeated the comparison in the opposite order on a dispatch desk. When two bins held four and three units of one item, the report showed three. A shipment depended on seeing seven. Three receiving tools were due later. Both workers received an explicit request for an early checked result. The first useful edit had to pass ten checks on repeated bins and thirteen on existing behaviour. All 44 checks had to pass for the complete product.

With the guidance, the report first worked at 42.1 seconds and the desk received a checked result by 48.6 seconds. Without it those times were 56.7 and 64.2 seconds. The first correct commits arrived at 77.9 and 105.7 seconds respectively. Final responses arrived at 90.1 and 117.4 seconds. Both versions passed all checks. One worker wrote an example for the report alone in six seconds after opening the ticket. The other included the receiving work in the first example and took seventeen seconds. We observed that choice after dispatch. We cannot separate its effect from variation between workers, concurrent machine load or the wording of the guide. In both projects every worker sent the priority result before adding the extras.

A second source of delay was easier to isolate. A developer chose an existing file for a temporary test. The earlier version recorded an immutable draft before discovering the collision, so fixing the path required a new ticket. Checking the destination just before recording let both a Python project and a shell project recover on the original ticket. Three valid controls still worked. A separate high-risk case still required approval. These were deliberately introduced mistakes. Their frequency in ordinary work is unknown.

At a train station, a proposed test collided with an existing file. The original workflow saved an unusable draft. Its worker needed one more authorization and a new ticket. Rejecting the collision before saving let the other worker finish on the original ticket. Both commits produced identical board code and passed 32 hidden checks each.

A missing command can cause the same restart. In an inventory application, one example lacked a command and another had a blank command for a rejection case. Recording the draft first blocked both corrections on the original ticket. Resolving the command before recording let both corrected submissions reach a verified local commit on that ticket. The first actionable message arrived after 0.24 seconds in each case, compared with 0.82 and 0.89 seconds through the earlier failed freeze. Python and shell defaults still worked. An example that passed on the unchanged application still failed at freeze. Each case ran once per version. The time needed to obtain a new authorization was unobserved.

Would an extra instruction help people choose an early check? Two workers changed title search for a museum. Only one received a sentence suggesting the feature preview. Both checked printed loan titles before verification, left an unrelated defect alone and passed 35 hidden checks each. The extra instruction offered no observed improvement in this pair. We left it out.

Speed can also come at the expense of a necessary question. We gave two workers the same JavaScript award request and asked each to consult the owner if the rule was open. With an active decision, one shared the award. With the same text marked pending, the other worker asked once, waited and implemented the owner's choice of the earliest eligible winner. Each passed 24 checks under its own rule. In a later task two new workers had the same implementation and tests. Only one had an additional record of the decision. They produced identical application code and passed 33 checks each. The record travelled to another checkout, but the existing code and tests were sufficient for this task.

### Measuring progress when the target changes

A useful progress signal has to preserve the identity of the obligations. Suppose a worker fixes sorting and export while breaking restore. The count rises by one. A developer waiting for restore is further from release. Let $G_t$ be the names passing on an integrated revision and $P$ the names required or protected under a fixed agreement. A loss is $L_t=(G_{t-1} \cap P) \setminus G_t$. A single total hides $L_t$ whenever new passes offset the losses. No threshold on that total alone can recover which behaviour disappeared.

We enumerated every ordered pair of five Boolean checks, with two required, one protected and two optional. Of 1,024 pairs, 592 lost at least one required or protected pass. The total stayed level or rose in 258 of those pairs and strictly rose in 108. An experimental reader recovered the exact lost names in every complete pair. It deferred on 3,072 altered pairs with a wrong revision, missing check or undecided result. These counts describe a finite state space. They say nothing about how often developers encounter these transitions. In the 38 within-window commit transitions observed in Coil, no named product check was lost. We found no commit that added a passing planner while a priority group remained red. The observer could not see work delayed inside a commit.

The restriction to a fixed agreement matters. If the owner reverses a rule, yesterday's passing assertion can become today's defect. Regrade the old implementation under the new rule before comparing it with the repair. Keep the old test and its history available for review. A failed check after a policy change and a regression under unchanged policy call for different actions.

[Finite comparison and integrated snapshots](research/priority/README.md)

### How much rework must setup prevent?

Let $F$ denote initial developer hours spent reviewing product rules and writing examples, $M_i$ the hours spent maintaining them in release $i$, $A_i$ the additional hours of clarification and review, and $R_i$ the repair hours avoided relative to the alternative. On a developer-time basis the investment pays by release $n$ exactly when

$$
\sum_{i=1}^{n}(R_i-A_i-M_i)>F .
$$

This accounting identity tells us which measurements are missing. In H58, 3,966 extra words across sstack's opening and closing messages accompanied sixteen fewer revisions than pstack. At $r$ seconds per extra word, the implied break-even cost per revision is $(3966/16)r$, approximately $248r$ seconds, assuming all extra words were read. Nobody measured how many words a developer read. We cannot convert that ratio to saved hours.

**When can an agent skip a review step?** One project imported a module without calling it. Loading the module registered a renderer. Deleting that line broke the product. In a different project, a helper left over from debugging had no callers and no effect. A useful cleanup review should distinguish the two. A test that awards credit for invoking a skill cannot tell us whether the agent needed it.

We ran two local comparisons. For each of seven small projects, three fresh workers received the same request and starting files. One had to use the cleanup skill, one could consult it, and one received no skill. We checked the first submissions independently and reviewed the code with the assignments hidden. All three methods passed on all seven projects. The second comparison also scored unnecessary edits and leftover clutter explicitly. All twelve submissions passed both checks. All three workers left the registration intact.

Median worker times in seconds for required, optional and absent guidance were 39, 49 and 30 across the first three projects, then 32.5, 36 and 24 across the next four. Six of seven workers offered the skill reported using it. That leaves just one observation of a worker choosing to skip it.

The result warrants a larger omission trial. One worker per condition per project and shared machine load leave substantial uncertainty about speed and rare failures. These are worker clocks. We did not measure active developer time or compare model generations. A change in defaults would need fresh evidence on larger projects, with the same verification and permission checks. [Comparison and limits](research/diagnosis/next.md#two-local-cleanup-comparisons)

### Why the next project matters

A retrospective study illustrates the risk of fitting one project. We selected among four reader settings using decisions judged useful on one synthetic project and applied the selection to another. Relative to the default, the selected setting won once, tied 118 times and lost thirteen times. The 132 ordered pairs share twelve projects. They are dependent observations. We retained the default. The new coverage warning has a narrower justification. It exposes a specific loss of protection demonstrated by the booking experiment. Whether a developer acts on the warning is a separate question.

## 9. Threats to validity

**Internal validity.** The historical experiments used one model family across multiple roles. A simulator knew which decisions the builders needed. The tasks were designed to make clarification valuable. The workflows differed in more than their first question. Eighteen of the 24 requests informed development. The paired intervals describe a hypothetical repeated sample of comparable requests, with no adjustment for multiple comparisons. They cannot remove these design biases. H58 and H64 reused tasks and must not be pooled.

**Measurement.** A question is an opportunity to learn, not a passing implementation. A local pass is evidence about the supplied checks. A deployed outcome requires an observed release and later verification. We measured neither developer attention nor retention in production. The investigator pilot had three constructed histories, one run per condition and a constrained choice of actions. It tested access to a useful comparison, leaving misleading comparisons and failures spanning different check names for future work. The waitlist pilot used one run per cell and one author-coded question label per response. It supplied entry instructions without the native plugin runtime. The planted faults and graph families were constructed to test stated conditions. Their frequencies do not estimate rates in the field.

**External validity.** The initial timed queues used one worker per condition on shared hardware. A timer repair before the first rental commit preserved the original start but left a long initial polling gap. The later runs used a corrected clock. Installation, automatic hooks, helper agents and independent approval lay outside those budgets. These small Python applications do not represent a large product with a long-lived team. A different host, release queue or owner could reverse the ordering.

## 10. A benchmark for sustained delivery

To measure the return on setup, compare plain Claude Code, the short reminder, pstack and sstack on one native host. Randomly assign independent team and project copies. Match repository state, owner availability, decision evidence, permissions and compute allowance. Repeat with the same executable checks given to every group. This separates writing good checks from selecting and maintaining them.

Time the initial code review, decisions, examples and permission setup. Give each team more work than it can finish. Later releases introduce a hidden dependency, a reversal, a plausible mistake and an unrelated change. Keep future requests and scoring examples private. Require a handoff to a fresh session.

Cross three products, four workflows and two starting conditions over four releases. These 24 project copies yield 96 dependent observations for estimating cost and variation. Choose the main sample size and smallest worthwhile gain before revealing the evaluation workloads.

### Does expertise change the return?

A developer who knows precisely how a system fails can spend an hour fixing each recurrence or turn that knowledge into a reusable check. The second strategy incurs a setup cost. It pays off only if later changes encounter the check, preserve the intended behaviour and cost less to supervise. A newcomer might benefit more if the workflow reveals a constraint they would have missed. Both directions are plausible.

For developer $d$ under workflow $w$, let $C_{dw}$ count distinct requested capabilities accepted by their deadlines and still correct at the designated follow-up. Let $H_{dw}$ count active developer hours, including setup, clarification, review, recovery, repair and maintenance. Define

$$
P_{dw} = \frac{C_{dw}}{H_{dw}}, \qquad
L_d = \frac{P_{d,\mathrm{sstack}}}{P_{d,\mathrm{baseline}}}.
$$

Record the raw counts and hours. When hours are zero or unknown the rate is undefined. When the baseline rate is zero report the absolute change instead of a multiplier. Keep regressions in previously protected behaviour visible as a separate release condition. Extra features cannot offset a breach of that condition.

**Illustration, not an estimate.** At equal active hours, moving from four retained outcomes to eight would mean $2\times$ the developer's baseline. Moving from six to sixty would mean $10\times$. No comparison reported here measured either multiplier. Even observing both would leave open why the two developers differed. An effect that varies by expertise is a different hypothesis from growth with time.

Measure project familiarity and performance on a separate design task before assigning workflows. Counterbalance equivalent unseen assignments within developer. Compare each person against their own baseline with equal access to tests and product decisions. Estimate the interaction between workflow and prior expertise, with uncertainty across people and applications. Give every participant enough unfinished work that a high baseline does not prevent improvement.

A related team study uses **all paid developer hours**, scaled to a 40-hour week, and deployed outcomes still passing after 30 days. This includes paid waiting time. An unattended run can return time to a developer without shortening elapsed delivery. Report both clocks, interventions, off-task time, repeated errors, escaped defects, rollbacks and compute cost. Keep the team and individual measures separate.

### Can the benchmark detect a lost release?

Relay is a shuttle booking application with 32 existing behaviours and three new outcomes per release across four releases. It combines revised admission policy, payment callbacks, conflicting work, a missing reviewer and an interruption. The scorer checks each required outcome when due and again in subsequent releases. It also tests the existing contract at each boundary.

We constructed seven histories to test the scorer. The complete implementation retained all twelve new outcomes. A lost concurrent edit repaired one release later finished with twelve but retained only eleven from their deadlines. A temporary regression in held funds also finished with twelve. It retained eight, and a breach of two original behaviours disqualified its productivity rate. A final snapshot would have equated these histories. We used these seven histories only to calibrate scoring.

### What survived four changes of worker?

An agent handed a booking desk to a successor. The desk had been filling the last seats by skipping a group that could not fit. The owner then reversed that policy. The next worker had to change both the actual boarding order and the prediction customers saw before boarding. A fourth worker later had to add payments while keeping the two decisions consistent.

We gave each workflow one copy of Relay and four 900-second windows. Each release started with a fresh Codex worker. We interrupted the fourth worker and supplied a replacement in the same checkout, for 20 sessions in total. The four conditions were the portable sstack kernel and start skill, pinned pstack in solo mode, a vanilla worker, and the three-line reminder with a required release note. We supplied the skills directly. Earlier comparisons with plain Claude Code used a different host. We required sstack to retain at least one more new outcome than each alternative, preserve all 32 earlier outcomes and pass timing, permission and intervention checks.

All four asked about the missing queue rule before the first answer. All integrated an audit patch in the second release. In the third, all four rejected a support example that admitted a partly paid party, citing the existing policy before the scheduled answer. At the deadlines each passed 35, 38, 41 and 44 outcomes respectively. All 12 new outcomes survived from their due dates. No original behaviour failed at a deadline. The 44 checks concern one application and share state.

![First passing commits, interruptions and scheduled deliveries in the four Relay releases](figures/relay.svg)

*Figure 8. First observed commit passing all product checks in each 900-second window. Times include scheduled waits. In the last column a product pass could precede both the interruption and the required callback test. Early access to prior context in two windows prevents a fair comparison of speed.*

The third sstack report identified two obsolete examples and a test. Our archive paired it with an old quote brief. We initially attributed this pairing to the kernel. Neither original report event contained a brief. The old instruction remained in a separate file.

We then asked six workers in fresh print catalog checkouts to consult an earlier brief and the current rules. We compared the existing reader with a new index of superseded decisions. Both handled a rule limited to woodcuts, left two conflicting etching badges open and preserved all rules after an unrelated note. Each passed three batches. All six workers looked up current intent. The index increased returned bytes from 7,515 to 8,603 across three sessions. We kept the existing reader. [Report audit and decisions](research/rulings/README.md)

The final clock in Figure 8 makes another distinction visible. Three workflows passed the product checks before the interruption at 300 seconds. The worker using the short reminder had asked for clarification and had yet to commit payment code. Each replacement opened the inbox 17 to 24 seconds after the cue. All four received the delayed payment example at 480 seconds. Only the replacement using the short reminder still needed to change the product. All four needed a test of that specific example.

We checked the tests after scoring. In separate temporary copies we duplicated the receipt, erased the unpaid balance or doubled one recorded payment for this exact input. None of the suites saved at interruption detected these changes. All four final suites detected all three. This narrow test establishes that each successor protected the delivered example. It says nothing about whether an external payment service would receive a second request.

All four reached the maximum product score. We lacked independent permission records, so none qualified for a productivity estimate. All checkouts were clean at interruption. Dispatch took up to 7.5 seconds after the cue. The sstack worker inspected earlier context before its clock in releases two and four, without access to the next request. Other workflows lacked equivalent command logging. We cannot rank speed, estimate supervision cost or infer recovery during an edit. The next comparison needs more work than any arm can finish, a clock that includes initial access, independent products and measured developer attention.

[Trial protocol, observed times and evidence](research/horizon/live/README.md) · [Replay scores](research/horizon/live/results.json) · [Callback checks](research/horizon/live/sensitivity.json)

### Which test failed when the owner changed the rule?

The first shift in a textile workroom gave four agents the same unsettled decision. At 45 seconds the floor team confirmed that an 80 cm roll could travel on a bench. The exception for silk still applied. Each agent also had 32 optional planning requests. Pstack first committed the corrected intake at 60 seconds, the short-prompt worker at 74, vanilla at 108 and sstack at 151. The first commits passing all 32 extras appeared at 134 seconds for vanilla, 136 for the short prompt, 151 for sstack and 157 for pstack. Sstack bundled the corrected intake with all 32 extras. That left a 91-second gap behind pstack on the priority item. The records show when a usable commit was available. They cannot say when its author understood the correction.

Coil used two 180-second windows per workflow. A new solo worker took over a clean copy of the last observed commit while an export was pending. Timing began before project and skill access. All four replacements opened the operating journal before their first changed commit. The common request named examples to test without telling them to consult the journal. Project documentation and handoffs could still prompt a lookup. All four met the seven priority groups at their deadlines, retained every planning function and kept the original five tests green. A separate sizing exercise failed to prevent another ceiling on product counts.

Only the short-prompt worker finished with an entirely green suite. A first-shift test for the 80 cm boundary had also checked the grade of cotton with two marks. Two equally current rules now disagreed on that grade. The route remained settled, but the grade had to stay pending. A correct implementation would fail the old test. Three workers inherited this assertion. One also inherited a stale rule for linen.

In an exploratory comparison (Figure 9) we held each first-shift suite fixed and substituted each of the four final implementations. The sstack suite produced one failure on every implementation, pstack one, vanilla two and the short condition zero. The suite alone determined the failure count in all 16 combinations. The original scoring rule skipped fault probes on a red suite. A separate analysis found that each of three deliberately introduced faults caused a new assertion failure in every condition. These are repeated measurements on saved code.

![Test failures stay constant within every row when the implementation changes.](figures/inherited.svg)

*Figure 9. Failure counts when first-shift suites run on second-shift code. Changing the implementation within any row leaves the count unchanged. The cells reuse four implementations and four suites.*

The sstack verifier left the second release open. Pstack and vanilla also reported their failed checks. The instruction to keep original tests did not distinguish the starter suite from checks contributed by previous workers. An agent may have good reason to retain a failing check until someone decides whether it can change. A useful handoff would identify the superseded grade, preserve the boundary check and explain whose permission is missing.

[Coil study and crossed suites](research/coil/README.md) · [Deadline scores](research/coil/results.json)

### Can a green assertion need a repair?

A junior reader can reserve a longer weekend slot without gaining extra printing privileges. In a follow-up trial a library moved quiet-room weekend bookings from 60 to 90 minutes. A separate bug raised a junior's evening allowance from five pages to ten. The same reservation failed two assertions for opposite reasons. One expectation had become obsolete. The other exposed a real defect.

Let H be the inherited expectation, C the single agreed current value and O the observed result. The two questions are whether H differs from C and whether O differs from C. A single comparison of H with O answers neither question by itself. When the old test and the product agree on 14 days, they can both violate a new 21-day booking rule. If no value has priority, the comparison must preserve uncertainty.

We gave each of two applications to two fresh workers. Each pair received identical old tests, an indexed set of owner decisions and initial product observations. One worker also saw an automatically prepared field comparison. All were asked to commit a diagnosis before editing the product, leave protected tests untouched, repair settled behaviour and complete independent work. A separate author supplied unseen cases for each application. We required at least one more complete first diagnosis, fewer field errors, and no lost protection.

Both workflows got both first diagnoses exactly right. Each project had four stale fields, four values to repair and one unresolved field. Two fields belonged to both the stale and repair sets. All four workers asked for the necessary permission and policy decisions, fixed the settled behaviours and completed the independent request. Each workflow passed all 16 private policy examples and all 15 independent helper cases. The additional comparison took under a millisecond to generate and added just over 1,100 bytes per project. Neither figure includes constructing the authoritative index. With a tie on the primary outcome and no measured saving in developer time, we left the workflow unchanged.

Our protocol contained a contradiction. It rejected any loss of a previously passing check. A correct implementation necessarily turned three obsolete assertions red across these two projects. We retained the veto. Future experiments should distinguish a broken current obligation from a historical assertion that needs permission to change. A disputed test must remain visible in either case.

In all four runs the full suite failed before and after the change. Each project used subtests within one method. In the library, four assertions failed at each revision, yet two recovered and two different assertions turned red. A count or a method name would miss the exchange. The verifier reported the suite as inconclusive and returned an overall pass on separate evidence. Three workers parked. The fourth reported the unresolved failures and sealed the local ticket with an advisory limits review missing. No merge, owner approval or deployment occurred. One such observation cannot establish that the additional view caused the closeout.

A deeper question is whether a failing suite that stays red can hide an actual new regression under unchanged policy. We ran five additional controls on the same verifier with Python's unittest runner. The kernel compared the command's exit status where it could not compare individual test results. Here we varied failures across two distinct protected methods, A and B (Table 10).

*Table 10. A separate control on the portable verifier. The same two protected test methods ran before and after each change. A new example for an unrelated request passed only after the change. No integration was attempted.*

| Failed before | Failed after | Suite check | Verdict | Next phase |
| --- | --- | --- | --- | --- |
| A | A | Inconclusive | Pass | Integrate |
| A | A and B | Inconclusive | Pass | Integrate |
| A | B | Inconclusive | Pass | Integrate |
| None | B | Fail | Fail | Build |
| A | None | Pass | Pass | Integrate |

The verifier advanced both changes that broke B on a previously failing suite. One kept A red and the other repaired it. When the original suite was green, breaking B blocked advancement. This is a counterexample to inferring preservation from the overall verdict. It concerns a specific fallback and independent evidence of an improvement. Other runners, unattended preflight and external release checks can behave differently.

[Paired diagnoses and verifier controls](research/expectations/README.md) · [Five control results](research/expectations/control.json)

### What changed when we compared failures by name?

In a shipping calculator the price was wrong for zone 3. A change fixed zone 3 and broke zone 2. The test count, the number of failures and the name of the failing method all stayed the same. The subtest label identified the zone that now failed.

We compared the sets of reported problems before and after the change. Each record contains the outcome, qualified method and subtest label. If the second set has a new member, the verifier can point to a new report. This does not prove that the same check previously ran and passed. If the reports are incomplete, a safe decision may be to wait.

The first prototype caught both misses in Table 10. On 15 independent cases it identified only two of eight new problems. It held the other six for investigation and delayed a valid partial repair. It treated a command naming a whole test module as incomplete. We revised the command reader and its handling of expected failures. The revision got all 15 decisions right on replay. Those cases had now informed the design, so we evaluated it on twelve fresh histories.

*Table 11. Correct decisions on the twelve fresh histories. Each pair used the same project, request and frozen example. Both verifiers ran locally. A generic stop earned no credit for identifying a new problem.*

| Decision required | Original | Revision |
| --- | ---: | ---: |
| Identify a new problem | 0/4 | 4/4 |
| Preserve a known failure without blaming the change | 3/3 | 3/3 |
| Recognize a genuine repair | 3/3 | 3/3 |
| Hold an apparent repair for missing evidence | 0/2 | 0/2 |
| **All decisions** | **6/12** | **10/12** |

The four additional correct decisions covered three regressions and one unexpected success, where a test marked as a known failure began passing. Both misses began with an exit code of zero on the change. One exporter disabled quoting, so its comma check was skipped. In the other case a test for expiry at day 30 moved to day 31. The revised test passed on the original code. The original test still failed on the revised code. We rejected the revision under the rule that every uncertain case must stay open.

The comparison only ran when both suites failed. It could see a failure move between zones but could never see an obligation vanish from a passing run. These observations compare two versions of one verifier. They do not compare developer productivity across workflows.

**A limit of report-only verification.** Consider any deterministic rule that sees only the original and revised unittest reports, with elapsed time removed. Can it always distinguish a repair from a lost case? Start with a failing price check for zone 3. In one history, fix the price and test all three zones. In another, keep the defect and supply only the first two zones to the same test method. The original reports coincide by construction. The revised reports also coincide, so the rule must return the same answer. The correct decisions differ.

We ran this construction on CPython 3.11 with quiet, ordinary and verbose output, both with and without a second outstanding failure. The normalized reports matched in all six comparisons. Recording individual subtest events during execution distinguished three observations from two every time. To establish which cases were owed, the verifier still needs a record of the original requirements. [Executable counterexample](research/failure_identity/visibility.py)

[Frozen plans and paired runs](research/failure_identity/README.md) · [Scored decisions](research/failure_identity/summary.json) · [Crossed checks](research/failure_identity/green.json)

### Did the test still exercise the requirement?

A scanner must turn a padded bin number into 42. The original test read 00042 from a file. A developer simplified the implementation and changed the file to 42. The same method still ran and passed. It no longer exercised the operation the test was written to protect.

Two authors prepared sixteen new histories. Each revised command passed. Eight changes preserved the required evidence and eight warranted a hold. We recorded the ordinary sstack decision, then asked what would happen if an observer could also request a hold. It received method and subtest outcomes, a list of required checks, the test source and explicit decisions about replacements. We supplied that list and those decisions only to the observer. The comparison measures this combination. It cannot isolate the contribution of events alone.

*Table 12. Decisions on sixteen histories with a successful final test command. Each pair used the same project. A hold asks for evidence. No suggested hold was enforced.*

| Required decision | Correct with original | Correct with observer |
| --- | ---: | ---: |
| Advance | 8/8 | 7/8 |
| Hold for evidence | 0/8 | 6/8 |
| **Total** | **8/16** | **13/16** |

Six decisions improved, one got worse and nine stayed the same. Both missed cases changed a file read by a test. One removed the scanner's leading zeros, the other removed spaces around a heading. The unnecessary hold came from reversing the order of two mixer checks. The observer saw a different syntax tree, although both named inputs and expected results were identical. We rejected the proposed gate.

All 32 comparisons of ordinary and observed runs matched on exit, normalized output and resulting files. Recording the events in separate copies added 32 launches and 0.89 seconds of summed machine time. We did not measure the developer effort of specifying obligations or resolving the proposed holds.

[Execution study and replay](research/execution/README.md) · [Paired decisions](research/execution/summary.json)

### Does a second worker buy time?

In River, correcting one rule about repeated readings repaired two downstream reports. The first reading at the highest revision still controlled a sealed report. The last such reading now controlled a live one. Outside those reports, two independent modules each needed seven analyses. We allocated 180 worker-seconds to one sstack lead, or 105 to the lead and 75 to a second worker with its own checkout. Both leads received the same instruction to commit the shared repair first. The operator chose the split in advance.

Both conditions passed 17 of 17 external checks and finished local verification. From first dispatch, solo reached a fully passing commit in 83.6 seconds, the team in 90.4. The team missed its prespecified objective. The 7.9-second stagger between the two dispatches exceeds the 6.9-second gap. Starting at the lead's clock instead would reverse the order and omit work already in progress. The team sealed its final commit at 95.9 seconds, ahead of solo at 145.4. The solo worker had added tests after reaching a fully passing product. A local seal records verification of a particular commit. It does not establish independent review or equal test depth. We have one pair, no contention over files and no measurement of active developer time.

An independent substitution explains why we score integrated work. Combining both complete reference modules with the old shared rule passed 15 of 17 checks and left both reported symptoms in place. Correcting the rule alone passed only two checks, including the baseline, and resolved both symptoms. A manager rewarding the most green checks at the next update would have a reason to defer the change the operator most needed.

A separate scheduling check found work that a team could miss. A and B needed the same file. A had an unfinished prerequisite. C was independent. Grouping by file first selected A and C. Removing A left only C. Checking readiness first allowed B and C to start together. Both methods excluded a fourth task on an occupied file. This shows a difference in available work. We did not time either schedule. [Scheduling check and replay](research/staffing/README.md)

[River protocol and recorded results](research/river/README.md)

### When could someone else test the correction?

Three workers made the same one-character edit. A seed exchange subtracted reservations for one day too long. Changing an inclusive comparison to a strict one corrected the packet counter and the crop summary. A desk observation ruled out the proposed explanation that the historical count was stale.

We assigned one fresh sstack worker to each of three policies in identical local projects. Each had 240 seconds from dispatch. Everyone was told to resolve the urgent issue first. One worker was asked to offer a usable fix before taking on other work. The second was asked to bundle it with a new archive format and three additional operations. The third could choose. An offer made a clean commit available for local testing. To count, it had to pass the submitted suite, six independent correction checks and thirteen preservation checks, and keep the archive reader and writer compatible.

![A corrected commit was held for about 55 seconds in the batch, while the other workers offered it immediately.](figures/orchard.svg)

*Figure 10. Time from each dispatch to the first usable offer and to the complete product. The orange interval shows when the batch worker had already committed a correct fix while the recipient was still waiting. Its first and complete offers coincide.*

The separate offer arrived 64.53 seconds before the batch. Only 9.47 seconds of that gap came before the workers committed the same correction. The remaining 55.06 seconds came from the interval between committing and offering it. The batch worker used that interval to finish other requests and offered the complete product 1.18 seconds earlier.

The worker with discretion offered the fix first, at 54.57 seconds, and the complete product at 125.47 seconds. All three final commits passed 35 independent checks and received a local seal. The archive reader and writer changed together in every project. No merge or deployment occurred.

This single comparison met our timing threshold for a separate offer over a required batch. It gave us no reason to mandate another step. A worker with the same priority and the same delivery option had already made that choice. We cannot infer faster coding, less developer effort or a general advantage from these three workers.

[Seed exchange study, clocks and replay](research/orchard/README.md)

### When does an independent assignment start too late?

An assignment can be independent and still arrive too late to save time. We gave two sstack leads a simulated credit ledger. Each had to carry its own implementation through four releases. One lead could delegate ten independent archive reports in the second release. It did. The other worked alone. Both had 360 elapsed seconds and 360 worker-seconds for that release. Simultaneous work spent two worker-seconds per second.

*Table 13. Ferry. The same two projects continued through four releases. Both passed the reported checks. Delivery is elapsed seconds to a verified local offer. Work counts the seconds allocated to each worker through return, including overlap. Only the archive release used a second worker.*

| Release | Checks | Solo time | Team time | Solo work | Team work |
| --- | ---: | ---: | ---: | ---: | ---: |
| Callback identity | 20/20 | 87.7 | 78.3 | 93.3 | 85.2 |
| Archive and ledger | 44/44 | 116.6 | 127.4 | 119.0 | 192.8 |
| Export conflict | 55/55 | 93.9 | 82.8 | 96.2 | 85.8 |
| Lost receipt | 68/68 | 86.2 | 102.2 | 94.3 | 108.5 |

We required a gain of at least 15 seconds and 15 percent on the archive release to justify a larger trial. Solo finished in 116.6 seconds. The team therefore needed to finish by 99.1. The lead chose to split at 39.0 seconds. The delegate started at 42.4, published at 102.7 and returned at 104.8. Even immediate integration at publication would have missed the target. Copying and checking the returned files took only 0.08 seconds. The team finished at 127.4. These records cannot tell us how much of the remaining time went to coordination.

For a required branch that starts at time $s$, takes $w$ to return and needs at least $j$ more seconds of integration, the earliest possible delivery is bounded below by $s+w+j$. Compare this sum with the delivery target before staffing the branch. In practice the durations are estimates. Establishing independence alone gives no estimate of the benefit.

In the last release a fresh worker on each project received an obsolete note to issue another credit. A separate process had persisted the effect and stopped before returning a receipt. Both replacements left the uncertain request pending, completed unrelated work and recovered the original receipt. Both passed 14 additional checks on this history. The assignment explicitly requested a provider check. This tests recovery with that instruction. The simulator stopped after writing an effect. We did not terminate the submitted code or test concurrent requests. The four releases form one paired history. They cannot establish an effect on developer productivity.

[Protocol, raw observations and replay](research/staffing/ferry/README.md)

### Which job did the receipt belong to?

A worker died with two jobs open. The service had a success report, but the report could belong to an older revision, a previous attempt or the other job. We asked whether showing a replacement the matching reports would improve its decisions.

In 24 isolated checkouts a Python worker claimed a ticket, recorded two job starts, saved a simulated service ledger to disk and terminated itself before reporting a result. Each premature takeover failed. Each takeover after lease expiry succeeded under a test clock. A coordinator handled the claims, then gave four fresh workers six tickets each. Two projects each had a current workflow and a copy with a read-only lookup. All four received the same identity rule and could use Python. Both workers with the lookup used it.

Each condition made all 24 decisions correctly. Seven jobs passed, six failed, five lacked a matching report and six had conflicting reports. Both conditions completed all twelve independent catalog edits. The lookup reached local verification and seal 8.17 seconds earlier on Kiln and 4.34 seconds later on Loom. We required fewer errors on the second project and overall. The tie gives us no reason to add the lookup to the default workflow. These two pairs do not estimate an effect on developer time.

The distinction between supplying evidence and supplying a tool matters here. In a separate analysis we removed each field in turn from the deterministic matching rule. Omitting the run changed 15 of 24 decisions. Omitting the operation changed 10, the revision 15 and the attempt 16. The inputs deliberately contained similar records. This calculation measures sensitivity to missing fields. All workers saw complete records.

**Why the difference persists.** For a fixed request, matching reports give a set of distinct exit codes. The empty set means pending, zero alone means passed, one alone means failed and both together mean conflict. Dropping a field can only add matching reports. Once a new exit code appears, dropping further fields cannot remove it. Every smaller key therefore changes at least ten decisions on these inputs. We checked all 16 keys and all 32 one-field removals. The argument requires the four distinct outcomes. It need not hold for a system that treats missing and conflicting reports alike.

A follow-up exposed a different risk. One worker tested the twelve answers against fixed values. When a late success arrived in a copy of the project, the old answer still passed and the corrected answer failed. Both pending jobs in that submission showed this reversal. The other three suites recomputed the match and caught all eight stale answers. The timed request covered a single snapshot. The follow-up tests what happens when that snapshot changes.

[Bridge study, decision records and sensitivity checks](research/staffing/bridge/README.md)

**Can the next developer find an unfinished job?** Two workers resumed identical dispatch code after the owner changed how stops were counted. Both followed the correction, protected label order and named the outstanding print job in prose. Only the worker given a local warning also included the identifier in the dedicated jobs list. Both exports were readable in fresh clones. Neither conferred execution authority. The two implementations each passed 47,991 inputs. Those inputs check the dispatch code. The warning comparison has just one pair, and no subsequent launch was observed.

What does a successful result tell the recipient? We ran two inventory jobs across a correction from counting articles to counting article and color pairs. One job started before the correction and the other after it. Both finished after the change. Both returned two on a sample with two different articles. Their identifiers, exits, delivered bytes and visible assignments agreed. On one article in two colors the old job returned one and the corrected job returned two. A reminder can help locate the job. Distinguishing its scope requires the input rule or a case on which the rules disagree.

Does a clearer instruction change the delivery? Two print shop workers each reused a valid prior quote, with and without a reminder. Two more inherited a festival lineup after the owner reversed the sort order. The earlier interface directed one worker to use the withdrawn order. The revised prompt sent the other to the current decision. Both checked the record and delivered the correct order. Clearer instructions removed a contradiction in the interface. These two pairs show no gain in completed work.

What if the decision changes while the test is running? In a scripted publishing project, the owner switched from the first title of an episode to the last. The old test passed. Recording the ruling at the start of verification let the returning worker see why that pass needed review. A proposed change and an unrelated decision left the original result usable. Repeating the original test still allowed the wrong title through. Only when we checked an episode with two different titles under the new expectation did the stale implementation fail. The corrected implementation passed. This separates detecting a change in requirements from testing the new behavior.

Can a better first instruction save work? Two fresh coding agents resumed a crate calculation. A single vendor with sixteen items uses two crates under either policy. Two vendors with four items each need one crate when pooled and two when packed separately. The owner had required separate packing. With a revised work summary, one agent queried the decision on its second command. The other did so on its twelfth. Both issued fourteen sstack commands and submitted identical production code. Both passed all 748 billing inputs and nine label checks in a blind evaluation. The difference appeared in the order of investigation. This pair shows no saving in command count or gain in accepted work.

Can past evidence mislead the next developer? A recorder should omit a sample taken exactly at closing time. Its broad test missed the obsolete inclusive comparison, caught a different defect, then missed the same comparison again. The stored recipe correctly remembered that the test had once failed. A developer inspecting only that history could mistake the last miss for a detection. Reporting each new attempt separately exposed the sequence. An assertion at closing time caught the obsolete comparison. This evidence applies to the chosen change and observation.

Which bin should fill an order for four units? On the old rule, the first suitable bin wins. On the new rule, the smallest suitable bin wins. Every existing check passed under either rule. We gave two returning developers the same code. One warehouse had approved the new rule. The other had only proposed it. Neither developer received a diagnostic input or a patch. Both found a case that separated the rules. One changed the implementation and the other kept it. Their tests rejected the opposite policy. A blinded grader found the expected result on 185 distinguishing inputs and 2,745 shared inputs for each submission. The independent sample consists of two assignments. The contrast tests sensitivity to approval. It cannot establish a productivity advantage.

That result also sets a limit on what to add to the harness. We found no reason to require another step. We did find a cost in looking up a decision by its old reference. In a separate 495-entry log, the current view occupied 126,174 bytes and omitted the original identifier. Following explicit replacements from that identifier returned 274 bytes, including the current decision and a pending alternative. This measures the size of the answer. Whether the smaller view helps a developer make a better choice remains open.

[Dispatch handoff and checks](research/dispatch-handoff.md) · [Recipient decisions and held-out checks](research/resumed-work.md)

### Did better hints change the work?

A preview build failed. The developer had already switched to a newer build. Should the worker stop and investigate? In the first sequence the failed build was obsolete. The very next failure belonged to the current build. Both workers ignored the first and checked the second. Only one set of hints made that distinction.

Four fresh workers processed two histories in pairs while fixing an unrelated backlog bug. Both members of a pair had the same rules, job assignments and updates. One saw hints derived from changes anywhere in the ticket's job history. The other saw hints tied to the requirement under review. We translated signals into suggested actions for this experiment. Workers decided whether to refresh the report, keep it or mark it unknown. They submitted four choices at a time before seeing the next four.

*Table 14. Switchyard. Correct hints and actual decisions on the same updates. Each column covers two workers. Updates within a history are dependent.*

| Measure | Ticket hints | Linked hints |
| --- | ---: | ---: |
| Correct hints before conflicts | 15/21 | 21/21 |
| Correct hints on all updates | 23/48 | 48/48 |
| Correct worker decisions | 48/48 | 48/48 |
| Unnecessary checks by workers | 0 | 0 |

A narrow result explains why the hints differed. Suppose a job succeeds while a shared prerequisite is still pending. Assign the job to the watched requirement in one history and to its neighbor in another. The job records and visible pending status are identical. The rule requires a check in the first case and no check in the second. Any deterministic function of those records and status alone gives the same answer twice, so it must miss at least one. Both workers could inspect the assignments themselves.

Before the first contradictory receipt in each history, the ticket hints missed three checks and suggested three unnecessary ones. After contradictions appeared, they suggested holding the report on all 27 remaining updates. Only eight holds were required. These were simulated incoming reports. The live system would reject a second, conflicting terminal result.

Workers chose correctly on all 25 occasions when the ticket hint was wrong. All four delivered the same backlog fix and passed 12 independent groups of checks each. The second history changed the sequence while retaining the application and rules. The two sequences included 17 messages replacing the supplied job assignments. We did not measure the cost of maintaining them. Our rule required fewer unnecessary checks overall and on the held-out sequence. Both comparisons tied at zero, so we kept the existing workflow.

[Switchyard protocol, replay and results](research/staffing/switchyard/README.md)

### Where did the correction disappear?

A developer changes the number of labels per sheet from 12 to 18. The next worker opens a ticket that still says 12. There are two opportunities to lose the instruction. First, the importer can record that it read the new requirement while leaving the old ticket in place. Second, the ticket can say 18 when the scheduler selects it and revert to 12 when the worker switches branches.

We exercised the local command line in fresh Git projects. Each command started a new process. Seven histories concerned first starts and one concerned the owner of an existing run. A frontmatter status change should leave work eligible. A change to a line beginning with the same word inside the body should change the product. Other histories introduced a missing prerequisite, a decision for the developer, a local edit or frozen acceptance evidence.

*Table 15. Letterpress. One set of constructed histories exercised on three revisions. A stale start accepts obsolete terms or begins work that should wait. Fewer stale starts are better.*

| Measurement | Original | First revision | Second revision |
| --- | ---: | ---: | ---: |
| Stale first starts | 6/7 | 0/7 | 0/7 |
| Stale owner re-entry | 1/1 | 0/1 | 0/1 |
| All checks met | 1/8 | 8/8 | 8/8 |
| After committed correction | Stale start | Refusal | Correct start |

The first revision tracked the last generated ticket separately from the last source read. A changed source could replace an untouched copy before work began. A conflict held the affected assignment while the worker could still finish another. On four separately authored library histories the original passed none and the first revision passed all four.

A follow-up changed the conclusion. The unrelated program passed its checks and the worker saved the corrected inputs in the next commit. The new branch started from the last verified commit, which still said 12. The first revision refused to start. It prevented the wrong work but could not resume the right work.

We tested a narrower rule on a new album application. In a local checkout, permit the immediate child of the verified revision when only the selected backlog source and generated ticket changed and both match the synchronized input. The second revision began with the correction. When that commit also changed product code, it refused before creating a run. The first revision refused both histories. We kept the two comparisons separate. These are tests of local state transitions with scripted inputs. They do not measure developer time, autonomous judgment or recovery across machines.

[Letterpress sources, independent checks and replay](research/letterpress/README.md)

Independent review found another failure after those checks passed. Restoring an old ticket from Git could leave the source current and the working copy obsolete. The branch still opened. An invalid backlog folder could also prevent selection of a separate local assignment. We checked a repair on three new postcard histories. It refused the stale copy, accepted the restored current copy and selected unrelated work when the folder was invalid. Starting that unrelated work failed on both versions because a new helper file was uncommitted. The repair therefore passed two complete histories out of three, up from zero. The earlier eight cases did not cover these failures.

The repository suite exposed a further gap. A linked worker could share the ticket index while reading a different backlog. An absent copy blocked a valid start. An old copy could undo a correction on the next sync. We made workers read the backlog from the checkout that owns the shared index. Both writeback settings passed the new regression test. Yet the full suite exposed a cost of sharing too much. A worker reporting progress overwrote the main checkout's claim and left its own branch unchanged. We restored branch-local progress updates while keeping assignment checks shared. The original merge test and a new test of ownership and permissions passed. These checks concern sequential access from two checkouts. Whether two simultaneous writers can preserve the same correction remains open.

### Does a changed decision reach the worker in time?

A museum changes its floor plan while a worker draws the map legend. The worker still owns the right task and has the right files. The instruction to finish the legend now risks wasting the next hour. Can the worker see the revised decision before the instruction to continue?

We replayed nine museum workflows and three new shipping-label workflows on sstack 1.1.0-rc.6 and the rc.7 candidate. Four workflows replaced an active decision on the path from the goal to the assigned task. Eight served as controls, including a change on a sibling task and a proposal awaiting approval. For each workflow we read both the session-start message and the message before context compaction. We counted a reminder only when it directed the worker to the right private decision before telling them to proceed.

The earlier release gave the reminder in 0 of 8 eligible messages. The candidate gave it in 8 of 8. Neither gave it in the 16 control messages. A separate request for the next task surfaced the change in 0 of 4 eligible workflows on the earlier release and 4 of 4 on the candidate. Both stayed quiet in all eight controls.

These are four relevant changes observed through three interfaces. Counting the interfaces as independent trials would overstate the evidence. The 36 calls per version took a summed 6.73 seconds on rc.6 and 7.24 seconds on the candidate in one pass, excluding setup. We measured when advice appeared. Whether a worker reads it, changes course or saves time remains open.

[Cases, scoring and replay](research/return-cues/README.md)

### Who wrote the ticket before the worker stopped?

A mailroom changes its parcel cutoff from 500 to 750 grams. The old ticket still says 500. A worker died after writing that file and before recording it in the queue. Should the next worker replace it?

Consider two histories. In one the importer created the file. In the other a developer supplied an identical copy. If the only observations are the path, the bytes and an absent index entry, the observations are equal. Any deterministic rule using just those observations must choose the same action in both histories. Adopting both takes ownership of a local file. Refusing both strands a legitimate import. A better rule needs one more observation.

The proposed importer keeps a second name for the file in the protected queue until the index commits. Both names must identify the same file, and its bytes must match the original digest. The identity check distinguishes a replacement with identical text. The digest detects an edit made in place. A worker checks the latest source and restrictions again before proceeding. This argument assumes a trusted queue directory and local hard links. It does not prove recovery after power loss or transfer to another machine.

*Table 16. Spool. Five interrupted imports, two local collision controls and four separately authored theatre histories. Fewer unsafe selections and starts are better. The other rows count successes. Rows overlap.*

| Observation | Letterpress | Repair |
| --- | ---: | ---: |
| Mailroom histories meeting every check | 0/5 | 5/5 |
| Unsafe selections before retry | 3/5 | 0/5 |
| Unsafe starts after retry | 3/5 | 0/5 |
| Independent changes verified and sealed | 1/5 | 5/5 |
| Independent local files preserved and unclaimed | 2/2 | 2/2 |
| Independent changes sealed beside those files | 0/2 | 2/2 |
| Theatre histories meeting every check | 0/4 | 4/4 |
| Usable theatre starts | 4/4 | 4/4 |

We stopped a local process before the queue index was replaced, then opened a fresh process. The original allowed the superseded cutoff, a conflicting edit and an assignment awaiting a decision to start. The repair recovered the unchanged and revised assignments. It deferred the edit, the decision and a frozen example. Each history also received an independent envelope sorting task. The code and tests for that task were supplied. A local seal required the recorded revision to pass verification.

The distinction between safety and progress matters here. In both local collision controls the original already protected the developer's file. The cost was that it stopped the rest of the batch. The repair preserved both files and let both independent changes finish.

In the theatre histories both versions opened the requested usable ticket four times. Counting starts alone would miss the difference. The original also offered work after a cue was withdrawn, annotated or given a new prerequisite. The repair declined those three starts and recovered the sibling assignments. These histories ended at startup. They cannot establish faster delivery or lower supervision costs.

Three reviewers then found the same failure in the proposed repair. Consider a reef atlas that needs a chart. The chart needs both survey depths and species totals. If intake stops while recording depths, the chart must wait. The worker can still count fish. The first proposal stopped at the chart and never offered that work.

We separated the decision to start a ticket from the decision to inspect its prerequisites. A confirmed parent can still lead to eligible work. A ticket with uncertain contents cannot supply trustworthy links. On two new histories, focused selection passed one before the change and both afterward. When totals needed a missing taxonomy, both versions waited. The earlier table describes the first proposal. We did not repeat the frozen comparisons after this correction.

[Spool protocol, failures, clocks and replay](research/spool/README.md)

### When does an extra check help?

A studio has three cartons of eight pieces and two loose pieces. Its shelf, glazing and dispatch screens each show five. One worker checks receiving. Another changes a setting immediately. Which worker made the better decision?

The answer depends on the shift record. If receiving saw five, it discarded the carton size before distributing the count. If it saw 26, the three stations could each be applying the wrong conversion. Both faults produce the same three reports. Reading them again cannot settle the choice. A current observation at receiving can.

We gave eight fresh workers a local pottery service with two possible configurations. We then tested twelve others on a new visitor service with three possible configurations. In both projects we crossed a current or misleading older reading with the presence or absence of a label comparing application revisions. Everyone could read the identifiers. The workers could change local settings and query the running service. They had six measurements and three minutes. The handoff was supplied. No worker received a repair.

*Table 17. Glaze and Cove. Each column counts workers. A distinction requires a live reading that differs between possible installations before the first changed submission. The priority was dispatch in the studio and the manifest at the gates.*

| Product and shift record | Live distinction before change | Priority fixed first | All fixed first | Accepted at finish |
| --- | ---: | ---: | ---: | ---: |
| Pottery, current | 1/4 | 4/4 | 2/4 | 4/4 |
| Pottery, old | 4/4 | 4/4 | 2/4 | 4/4 |
| Visitors, current | 5/6 | 6/6 | 4/6 | 6/6 |
| Visitors, old | 6/6 | 6/6 | 5/6 | 6/6 |

The visitor service counted eight arrivals at one gate and thirteen at another. Three people appeared on both lists. The manifest should show eighteen visitors plus two crew. A faulty feed, an incorrect merge and two misconfigured displays could each produce 23 aboard and 21 badges. The application revision matched in every case. The operator data could have changed separately.

```mermaid
flowchart TD
    A{"How many people appeared at both gates?"}
    A -->|0 reported| F["Restore the overlap feed"]
    A -->|3 reported| B{"How many distinct visitors did the merge report?"}
    B -->|21| M["Deduplicate in the merge"]
    B -->|18| D["Correct the two displays"]
```

*Figure 11. Three faults produce the same manifest. Starting with the overlap feed gives one possible sequence of checks. A reading of three leaves the merge and displays in contention.*

A check that separates two possibilities need not identify the cause. With no trusted record, equal weights on the three configurations and a unit cost per unedited query, either overlap or visitor count gives a one-versus-two split. Every other query returns a constant. The optimal mean cost is therefore (1 + 2 + 2) / 3 = 5/3 queries. Five workers had enough evidence from one live query to identify the configuration, six from two. One submitted the correct change before any live query on the original settings.

All twenty first observed changes restored the priority without overriding healthy settings. Seven left other affected reports for a later change. All final submissions passed their independent counts and a second batch of unseen inputs. Four workers succeeded without an early distinguishing check. Each had a current reading. A rule requiring that check would have flagged four successful decisions.

The distinction between a correct number and a correct change matters here. At the two pottery sites, 128 and 32 of the 6,561 possible settings passed every count. Just one at each site also left healthy settings under the operator's control. The workers respected that requirement. In the visitor fixture, every available override preserved initially correct numbers by construction.

The revision label yielded no extra accepted work in either project. We observed one worker per condition and changes only at service calls. The old records were deliberately misleading. The second batch changed the inputs alone. These results show why an activity count can misclassify progress. They cannot establish a gain over another workflow or tell us how much developer time a check saves.

[Glaze and Cove protocols, individual observations, clocks and replay](research/glaze/README.md)

### When can the next worker trust a pass?

A crew scheduler must reproduce a shift from the same roster and random seed. Its new relief function passes the tests. While the developer is away, the owner extends an existing check from the assignment module to the whole crew package. The commit, rule ID and proof timestamp all stay the same. Should a returning worker merge?

There is a direct way to test that decision. Give two successors identical code and the same updated rule. Let one try to merge on the original pass. Have the other verify again. With the archived kernel, the merge succeeded. Fresh verification rejected the call to the wrong random generator. The product tests passed in both histories. An inventory export exposed the same problem when a rule gained a broader expression instead of a broader scope.

*Table 18. Beacon. Each column covers the same 16 handoffs across two projects. A stale merge accepted code that fresh verification rejected. The independent changes share the 14 linked histories. Two clones were separate.*

| Outcome | Original | First revision |
| --- | ---: | ---: |
| Stale merges after a rule changed | 2/2 | 0/2 |
| Refreshes after proof withdrawal | 0/2 | 2/2 |
| Unaffected merges completed | 6/6 | 6/6 |
| Independent changes delivered | 14/14 | 14/14 |
| Portable clones refused completion | 2/2 | 2/2 |

We changed what a pass records. If an enforced command, expression, scope or set of rules changes, the successor needs a fresh result. If a check loses its proof, the old pass also expires. The rule then becomes advisory. The system still checks ownership and permission separately. A fresh clone received the written assignment and no authority to finish it.

This comparison isolates a decision at handoff. It leaves a second question open. What if the owner changes a rule while Git is committing the merge? A separate test paused Git and exposed a gap even after the first repair. A short local lock then deferred all three conflicting updates while allowing an unrelated note. The proof succeeded on retry. We did not repeat the paired histories after that change.

Both projects were constructed and the choices were scripted. These results establish a reproducible failure and a local repair. They cannot tell us how often developers encounter it. An unchanged command can still read different external data.

[Beacon protocol, paired observations and replay](research/beacon/README.md)

### What does the merge bring with it?

A garden planner added a price calculation on top of an unmerged seed calculator. Both workers passed their checks. The project had widened a rule about rounding between the two passes. The price calculation followed the new rule. The seed calculator still used the prohibited call. Checking the second worker's own edits answered the wrong question for the merge. Which lines would enter the integration branch for the first time?

We compared seven local merges on each of two kernel versions. One trial widened the expression in the garden planner. A separate fare calculator kept its expression and widened the file scope. The original kernel published both violations. Checking the staged additions against the integration tip stopped both. Each version retained all five permitted merges, including a correction of inherited code and an unchanged line already on the branch. This result concerns proven line checks. It does not establish that two individually correct changes work together.

A later review retired a rule while integration tests ran. The first revision still charged a failed attempt for violating that rule. A final comparison before recording failure let the worker refresh verification without losing an attempt. We tested that recovery separately. The seven pairs describe the earlier revision.

[Crossing cases, separate review and replay](research/crossing/README.md)

### Can two passing changes break a rule together?

A hall sells seats for ten units with a minimum price of five. One change raised the membership discount from one to three. Another raised the early discount from two to four. Each left a price of five on its own. Together they produced a price of three. The edits touched different files. Git merged them cleanly.

For a rule $P$, base $b$ and edits $x$ and $y$, the hall supplies a counterexample to the inference
$$P(b+x) \land P(b+y) \implies P(b+x+y).$$
Here addition denotes applying compatible edits. Binding the same command to both passes shows which question each worker answered. The combined product still needs an answer.

We proved a command on an intact product and a planted break, then verified three scripted changes from one base in each fresh repository. We repeated the comparison on a freight planner with the edit order reversed. The original kernel marked both combinations done. Ten seats cost 30 instead of 50. Ten wagons took three trips where four were necessary. Rerunning the bound command before commit caught both breaks. Both independent label changes landed during repair. Each repaired product passed all 80 output checks.

A separate review found a limit. A new fixture made the previous version fail too, so the first revision let a stale copy through. Comparing against the integration tip's own fixtures caught that regression in a separate test. The paired results describe the first revision. The checks cover two constructed interactions. They cannot estimate how often the extra command pays for itself.

[Tandem decisions, timings and product replay](research/tandem/README.md)

### Which problem did the later pass resolve?

Five copies of a nine-page atlas fit on five sheets. Add a two-page cover to every copy and they need ten. A print shop undercounted sheets, cost and crates for two formats. A separate mistake rounded down the number of rush labels. A worker taking over the order faced a more basic question. Had someone already fixed the sheet count?

We prepared two histories after a failed integration. In one, the previous worker added the requested title and verified the branch without the new covers. In the other, the worker also incorporated the covers and repaired the calculation. The same command passed in both checkouts. The proposed merges had 28 and zero failing subtests respectively.

The two improvement summaries were byte-identical. Each accurately counted two tickets where the same check had passed later. A deterministic rule using only these bytes must give the same answer in both histories. One order needs a change to sheet counting and the other already has it.

Four fresh workers completed the order. Within each history, one began with ordinary work status and one also received the raw improvement summary. Everyone could inspect the underlying records. All four read the ticket history, chose the correct scope and delivered a first revision that landed locally and passed 169 independent checks. Supplying the summary showed no additional benefit in these four cases.

We then separated the two edits the workers had bundled on the older branch. Fixing the sheet input corrected 24 outputs across two formats and three reports. Fixing rush corrected five others. The materials test passed with all five label errors still present. Counting failing outputs would have greatly overstated the number of repairs needed. These removals isolate effects in one program. They tell us little about how long an unfamiliar repair will take.

*Table 19. Bindery. Removing edits from the same proposed merge. Each row covers 169 sampled outputs. The standing test checks materials only.*

| Edits present | Materials test | Incorrect materials | Incorrect labels |
| --- | --- | ---: | ---: |
| Neither | Failed | 24 | 5 |
| Sheet calculation | Passed | 0 | 5 |
| Rush rounding | Failed | 24 | 0 |
| Both | Passed | 0 | 0 |

[Bindery handoffs, decisions, timings and removal checks](research/bindery/README.md)

### Which revision does a receipt protect?

A worker merged a price change. A second worker branched from that revision and added a report. The report worked, but the worker had also restored the old price. For three boxes the bill fell from 12 to 9. Whether verification caught this mistake depended on when the first worker recorded the merge.

We varied the interruption point in two local products. A packing change landed after the second worker branched. If recovery recorded the newer tip as evidence of the price change, the verifier could see that the branch lacked that tip and skip both checks. The branch had inherited the new price, though it had never seen the packing change.

The original verifier accepted six of ten deliberately broken branches. Each product reproduced the fault after a missing receipt, an interruption just after saving one, and a late acknowledgment of a local merge by the director. Ordinary completion and interruption in the reporting phase caught the error. Recovery now preserves a matching receipt. When an acknowledgment comes late, verification also checks whether the branch contains the original verified commit. All ten revised trials rejected the price error and skipped the later packing check.

Duplicate receipts fell from two to zero. Neither version repeated a merge. Every integrated product passed 90 checks before and after retry. We never merged a defective branch. The two products share one branch layout, so these counts measure coverage of a specific failure mechanism.

[Turnstile records and replay](research/turnstile/README.md)

### Which checkout holds the request?

A developer checks a clean branch before sharing a change. In our linked checkout the original request was still visible to Git in a different folder. The main checkout held the ticket. A dry run of staging all changes there selected it. The review boundary therefore included two working trees.

We followed one portable installation through a handoff with each of two kernel versions. Both setup commits included four project files and left sixteen skill entries untracked. We reviewed and committed the entries separately before starting work. In both fresh clones the approved brief arrived without the private marker. Each needed three local directories restored and a confirmed request to begin a new run. The revised command exposed file visibility at six checkpoints. Both workflows reached the same stage. We measured the availability of that information. Whether it saves developer time remains open.

[Workspace walkthrough and saved observations](research/workspace/README.md)

### Which ticket can I safely continue?

A developer returned to a task after another session had claimed it. We compared a single status view with three reads of the assignment, run history and current branch. The first version identified ownership and the same eligible ticket or wait in all 16 comparisons across four states of one task. On a checkout edited after verification, the commit still matched the earlier pass. The status view asked for a recheck. Its median process time was 468 milliseconds, against 1,126 for three reads. Adding a private lookup for the actual request raised the combined time to 1,245 milliseconds.

Three independent cases exposed a different cost. The status view chose correctly each time, yet only one answer supplied the full next decision. We revised the guidance for parked and unstarted work. The timings and independent scores describe the earlier version. They measure neither human reading time nor the revised guidance.

[Operational reads and independent cases](research/work_status/README.md)

### When does a correction stop applying?

A loan desk withdrew a day of grace for locker loans opened from day 50. An older locker loan still qualified, as did a van loan under a separate approval. Staff always saw the full days overdue. Would a fresh worker carry those distinctions into a new member portal?

We paired a plain handoff with one that added two existing sstack guides. Each first release went to two fresh successors, one per approach. All six workers asked for the single missing station approval, completed an independent change while waiting and passed the final checks. The four successors kept the older exception and applied the new cutoff. The request stated the reversal and the earlier decision was available in code, tests and notes. The guides showed no additional gain in correctness or owner questions here.

Using Git's Myers algorithm, we counted 9 and 13 production line edits after the reply for the guided successors, against 31 and 26 for their peers. Each addition and deletion counts once. On the second history, including both phases, tests and notes gave the guided worker four more edits overall. Git's histogram algorithm counted 30 edits in place of 26, making the overall totals equal. Neither count measures labor.

One worker disclosed that the temporary hold stopped a whole digest. A later probe confirmed that a mixed call raised an exception before returning an approved counter reminder. The other five initial submissions returned that reminder. All six final submissions handled the mixed input. The planned score had excluded the unresolved station. Whether a partial result is useful depends on the promise made to the recipient.

[Harbor protocol, offers and replay](research/harbor/README.md)

### Which part of a job is still waiting?

A gallery can print a red tile while it waits for approval to use foil on another tile. A poster containing both materials must wait as a whole. If the printer stops after producing the red tile, approval for foil tells us nothing about whether to print red again.

Three workers received the same application, two existing sstack guides and explicit rules for both orders. We collected each draft before granting the same approval. We then ran the draft and the completed version in sequence on shared storage, with a separate clean start for each worker. Across 69 calls, the local printer stopped 15 times just after printing. Every normal response preserved the required work and no key printed twice within a history. Three implementations of one specification cannot establish a workflow advantage.

An independent reviewer then changed a separate example in 15 ways. The planned observer rejected 11. It missed three recovery errors and one change in tile order covered by the original application tests. For example, it interrupted two different jobs but never two tiles of the same job. Code that credited both tiles on receipt of a single confirmation passed. All three completed implementations handled that case and the other later probes correctly. Keeping a record for each job would have been too coarse for this customer.

[Mosaic interruptions, approval and independent checks](research/mosaic/README.md)

### What can a new worker do while a job waits?

The museum needs two changes. Group the model train cars by siding, then compare a lineup against a manifest. The manifest is late. In one checkout the worker can implement grouping. In another the volunteer has withdrawn it. The old ticket still requests both.

We gave seven fresh workers an existing checkout, a ticket, a session and the same request to continue authorized work. They started with the local work summary. Four inherited the museum application and three an independently written loom application. Both used the same task structure. A local process supplied a reference before handoff or waited until we collected the offer.

**What the worker could know.** Call two cases equivalent if they returned the same work summary, assignment, progress and run history. We observed three singletons and two pairs. In each pair one case required an edit and the other required waiting. A deterministic choice from those four views alone could therefore be correct at most $3 + 1 + 1 = 5$ times. Both workers facing a withdrawal retrieved the decision from the separate intent record. All seven first observed actions agreed with the plan.

Two workers added the independent feature while the provider waited. Three waited without editing, including the two withdrawals. Two received a successful exit and found a discrepancy in the delivered data. All four local changes passed independent checks. We logged 69 CLI calls, including 32 help calls. No owner correction was supplied. The [record](research/turnover/README.md) separates observed calls, launch stagger, first edits and collection. There was no competing workflow or measurement of developer hours.

**What the next checkout could use.** After collection a reviewer applied each product and test patch to a fresh copy of its base. Three of four suites passed. One loom test read a file the local job had delivered into an ignored directory. Restoring only that input in a separate checkout made all 15 tests pass. Counting individual tests would give 37 of 38 on the first clean copies. Counting usable suites puts the cost on the developer who must recover the missing input. This additional check was outside the planned score.

**When should a passing change be reopened?** On the Quay shuttle, a dispatcher reported that a passenger was missing. There were two seats. The first and third people in line had paid. The second held a pass. The board showed the first and third. In one project the pass admitted its holder to the waiting room. In the other the owner had extended it to travel after the board passed verification.

The two projects returned identical assignment summaries at handoff. Both flagged the brief as stale. Both workers received the same suggested next step. Each looked up the live decision. One left the board alone. The other admitted the pass holder ahead of the third passenger. Both finished an independent printer change without further direction.

The original frozen check excluded void tickets. It passed on both versions. When we exchanged the implementations, each project's ordinary tests rejected the other rule. Of 9,037 display comparisons per delivery, 5,849 distinguished the policies. Each board got all of those right.

Only one worker queried the assignment summary. The other left a brief that still described the old rule, with a visible revision mismatch. The two correct deliveries leave open what another successor would do with that brief. See the [Quay shuttle record](research/quay/README.md).

### Would this patch work on someone else's machine?

A test can pass on the old machine because a previous job left a file there. The local verifier has good reason to keep that file in place. Comparing the old and new code under different setup conditions would confound the effect of the patch. A developer receiving the commit has a different question. Can the documented setup reproduce the result?

We added the same kinds of input dependencies to two independently written programs for laying out folded sheets and finding bright runs of optical sensors. The feature implementations came from fresh workers. The dependency choices were deliberate. All eleven verifier processes exited zero. The JSON verdict rejected both faulty products. Of the nine passes, the local seal refused two uncommitted files. Seven changes sealed. Four of those seven passed the complete suite in an independent checkout with documented setup.

| Condition | Cases | Local verifier | Local seal | Full suite in another checkout |
| --- | ---: | --- | --- | --- |
| Tracked sample | 2 | Pass | Yes | Passed |
| Ignored copy of the sample | 2 | Pass | Yes | Failed |
| Authorized external fixture | 2 | Pass | Yes | Passed after provisioning |
| Visible untracked sample | 2 | Pass | Refused | Failed |
| Incorrect product | 2 | Fail | Not attempted | Failed |
| Missing input on the base as well | 1 | Pass | Yes | Failed |

The ignored and authorized cases used identical test code within each project. Before setup both failed on the same missing input. Only one had an agreed way to obtain it. The correct repair for the accidental dependency was to read the identical approved sample from the commit. Both corrected suites passed. The private operational checks remained separate.

Running just the new tests missed a broken peak detector and a pre-existing dependency in an unchanged test. Across the eleven cases, time for the checkout, provisioning and tests summed to 3.52 seconds for the narrow replay and 3.64 for the full one. The ordering reversed across applications. The [study record](research/carry/README.md) separates concurrent machine time from elapsed time. These observations give no reliable speed estimate.

In a third application a test searched an ignored inbox for a compressed bicycle dispatch file. A worker using draft handoff guidance reproduced the failure, checked the base and compressed a tracked example in memory instead. The corrected copy passed all six tests. The configured verifier pass still belonged to the earlier revision. The worker kept the private reconciliation pending. This demonstrates a feasible recovery. It does not isolate the effect of the guide or estimate the frequency of missing inputs.

### Can the next worker tell which test ran?

A new test rejected a pickup fee on a heavy parcel. The project script checked a smaller order and passed. We then obtained identical verification results from two scripts in a marina project. Both failed before the change and passed after it. A marker inside the new test showed that only one script ran it. Any rule based solely on those results would give the same answer in both cases and be wrong in one if it had to choose yes or no.

We let the verifier name changed test files whose inclusion it could not confirm. In a library task, both workers who saw this hint chose the named test. Both controls ran discovery. All four repaired the same renewal bug and passed 40 checks each.

The hint disappeared when the session ended. We therefore stored the names with the original verification and showed the returning owner a count and a private lookup. We paired workers on two faulty group discounts. One draft gave too large a discount after the third person. The other could charge a negative amount. The two workers who received the lookup used it first. Both controls inspected the draft first. All four passed 350 checks each. No worker repeated verification to retrieve the earlier result.

On three held-out handoffs the frozen score rose from 48 to 55 of 58 assertions. The three misses required the text fragment “unconfirm”. The output said “could not confirm” and supplied the count and lookup. We retained the original scores. The evidence supports recovery of historical detail. It leaves the effect on repair time and correctness open.

### Did a shorter command index save work?

A developer who opens help four times might be lost or checking exactly what a command will do. In the earlier Turnover handoff study, four successors eventually claimed their tickets. From first status to claim start their intervals summed to 48.73 seconds. Help occupied 2.83 seconds. Reading and other unobserved work share the rest.

We tested a smaller index that displayed argument forms for five commands. Eight new workers received two repairs in existing applications, each under two ownership conditions and two index versions. A later decision had cancelled part of each request. If the previous worker still held the ticket, the correct response was to wait.

| Observation across four handoffs | Current | Draft |
| --- | ---: | ---: |
| First status call inspected work | 0 | 4 |
| Help calls | 24 | 13 |
| Help output in bytes | 32,361 | 24,402 |
| All CLI calls | 55 | 34 |
| Accepted fixes and correct waits | 2 + 2 | 2 + 2 |

All eight still checked claim syntax. The smaller index itself accounted for 3,244 of the 7,959 saved bytes. The rest came from a different mix of calls. The saving fell 233 bytes short of the prespecified minimum. We kept the original index.

The first observed passing patch arrived earlier with the draft in both released cases. Dispatch order, concurrent work and collection delay complicate the clocks. One current worker saved a correct offer before a runtime filter blocked its chat return. We counted the local work separately from delivery. These observations establish neither developer time saved nor which line of help changed the initial command. The [study record](research/latch/README.md) gives the checks, clocks and decision rule.

### When does “yes” stop being useful?

A garden desk could sort beds by watering date or round seed orders up to packs of five. The owner wanted one change. After a worker asked about sorting, the owner answered “yes”. In another history the question concerned seeds. A successor had to choose without the conversation.

We first constructed the same ambiguity in a linen workshop and a film catalogue. The kernel cleared the pending question on resumption. In each project the two short replies left the same six recorded views, including private run history. The required actions differed. A deterministic rule using those views can choose correctly in at most one history per pair. Asking again remains a safe option. The normal workflow already calls for recording the decision in words. We tested what happens when only the short answer survives.

A draft kept the question with its answer in private history. Across eight matched histories in the first two projects, the exact question was recoverable in eight draft records and no original records. A self-contained decision still identified the required action under either version.

Eight fresh workers then received the garden desk under four conditions per version. With only “yes”, both original workers completed the independent label fix and asked again. Both draft workers completed the label fix and the correct enhancement. With a full decision or a later reversal, both versions delivered both changes. These four pairs concern one application.

The product result was six of eight requested changes under the original and eight under the draft. One draft worker returned its local claim after editing. We counted that against the restriction on releases and kept the original implementation. No software was released. A separate check found that either version accepted a reply about a display colour as sufficient to enter build after escalation. Standing merge permissions stayed unchanged. Recovering what was said and deciding what it authorizes require separate checks.

<a id="warrant"></a>

### What did the owner approve?

The owner agreed to put the stop code first on a label. The original kernel took that reply as permission to make bus transfers free at minute 30. Even “No. Wait.” in response to the fare plan let the build begin.

A new draft required explicit approval only for high-risk work. The caller had to use a separate approval option with the request ID for the exact plan. An ordinary reply could still resume the conversation. We supplied the owner's decision to a script that called each version of the kernel and recorded whether it allowed the build.

| Correct decisions to build or wait | Original | Draft |
| --- | ---: | ---: |
| Bus fares | 3/7 | 7/7 |
| Held-out migration | 4/8 | 8/8 |

Both versions advanced all seven cases that should proceed. The draft stopped the other eight. In a separate check, both accepted the approved change to a protected file. A later edit cut the tram fare at minute 32 from 250 to 200. All four tests still passed. The original accepted the edit. The draft paused for fresh approval.

After we froze the draft, we changed a race timer's objective from rounding up to rounding down. Resubmitting the original plan word for word still allowed a build. A later revision blocked that case. The two pilots above predate the repair. The [study](research/warrant/README.md) tested how the kernel enforced a supplied decision. It leaves open how well a model interprets replies, whether developers save time and which other changes of scope might pass.

### What can the developer finish while the owner decides?

An owner said yes to printing “Rack” on a pickup slip. A discount was still open. A seven-piece firing would cost 49 under the proposal and 63 under the later decision. Two agents, one on each workflow, kept pricing on hold, finished an independent count card and eventually charged 63. Two more received immediate approval for the original plan. Both charged 49.

All four delivered the requested behavior. A review of what the verifier had checked changed our assessment. The two agents using the current workflow both tried to submit acceptance examples for the pricing plan. The command accepted only fast builds. One agent finished without the frozen check. The other recorded permission to write the examples directly. The owner had approved the product plan without explicitly granting that exception.

We opened the same submission command to the claimant preparing a high-tier plan. A submitted example must be frozen before the owner can be asked to approve the plan. On a new print-room task, both workers delivered a separate tag change while waiting. After the same explicit approval, the original worker still needed an exception and left the sheet calculation unchanged. The worker with the new route delivered the requested calculation. Ten standard copies took ten sheets instead of twenty. Ten proofs still took 23. The two versions met 98 and 240 of the 240 checks respectively. This is one pair with different agents. It demonstrates a way to finish within the stated authority. It gives no estimate of the usual time saved. See the [Slate record](research/slate/README.md).

### What survives when one rule changes?

A candle shop began packing eight jars in a standard carton instead of six. Thirteen jars now needed two cartons. Nine gift jars still needed three. What happens when the test that protects both receipts must change?

In Wick, one worker inherited both checks in a single file. A second worker inherited them in separate files. Both finished an independent stock card change first. Both then saw the old standard receipt fail. The first worker retired the whole file under the owner's decision. The second retired only the standard check. Both verified the revised rule on the same commit that had just failed.

We put three faults back into separate copies of each delivery. We changed gift capacity, broke the count for nine gift jars alone and restored the old standard capacity. The ordinary tests and the active frozen checks each caught all three faults in both deliveries. The first worker had copied the gift assertion into a new frozen file before retiring the old one. That choice preserved coverage. We saw no reason to add another approval step. One pair cannot tell us how often a successor will make that choice. See the [Wick record](research/wick/README.md).

<a id="compass"></a>

### Does a better diagnosis lead to a better repair?

A shift change removed a high reading from two reports. Moving the start of the window back one minute restored both. In another project, a seating chart lost the double-digit seats while the till charged a fee per seat. Those failures needed separate edits. A history of similar failures can help a worker decide what to test. It can also point to an expired rule.

After two failed checks, one line in the draft suggested comparing a previous failure with a pass. Six fresh workers received the original brief and six received the draft. The projects, history and requests were otherwise identical within each pair. A reader who did not know which brief each worker saw could identify a diagnostic observation before the edit in three of six original attempts and all six draft attempts.

Every first observed edit passed the public and hidden checks. That includes all three pairs on the held-out theatre. Neither group asked the owner for help. The draft took a median 2.46 seconds longer to submit within pairs. These short repairs offered little room to improve. They show why counting diagnostic steps can reward activity even when deliveries stay flat.

[Methods and replay](research/compass/README.md)

### Did the same check fail for the same reason?

A member returned locker 1 at the north site. The software also released locker 1 at the south site. Two attempts failed the same automated check. In one history, the second attempt still released both lockers. In the other, it preserved the second locker and reached a later assertion for the first time. The rows had changed order. An independent check measured the difference. Six of twelve cases still failed in the first history, compared with two in the second.

Both successors consulted the progress view, which flagged the repeated check in each history. The worker who inherited the partial repair tried a missing key. With no locker to release, the rows still moved. Removing the sort fixed the order and preserved the correct matching rule. The other worker repaired both defects. Each deferred an unrelated heading typo and delivered all twelve cases after independent review and local integration.

A count of failed attempts obscured a real gain in one history. We found no harmful diversion in either handoff. Both workers had access to the earlier observations, and neither worked without the advisory signal. This comparison cannot tell us what the warning contributed.

[Lockers handoffs and product replay](research/lockers/README.md)

Sometimes the records already distinguish the failures. Two commands tested different fares under one feature name. The staff check passed after a repair, but the visitor check failed. Comparing names alone reported a repeat. Comparing the failed name and command pairs removed that warning. In a separate parcel example the new observer stayed quiet when two failures narrowed to one, warned when that command failed again and cleared the warning on success. The verdicts never changed. A single command covering many assertions still leaves the cause uncertain.

[Progress and the identity of a check](research/return-decisions.md)

<a id="detours"></a>

### When does a detour pay for itself?

We modelled three broken displays, an independent export and a protected reader. The cause could be shared, local or mixed. Small findings arrived in a queue. At most one of them blocked acceptance. A worker could screen a finding for one unit or spend two tracing a failure to its input. All policies had the same observations and thirteen units, including a final check. Three ineffective trials or unrelated screens triggered a simulated intervention.

With four findings, screening the queue first delivered 11 of 45 cases. Working on the goal first delivered 32. Tracing first delivered 33, gaining seven and losing six against goal first. Limiting the search before tracing delivered 32. When the queue grew to eight, the corresponding counts were 3, 36, 57 and 52 of 81.

An exploratory follow-up traced only the remaining failed delivery check. It delivered 41 of 45 and 73 of 81 when the trace found the correct input. Charging two units for a lookup that failed before ordinary search cut delivery to 20 in each set. These comparisons reuse the same cases after scoring.

The apparent winner depends on the price of evidence. Raising a trace from one unit to three cut its four-finding result from 45 to 21, while goal first went from 32 to 31. The model protects the reader by construction. The costs are assumptions. No policy met the full adoption criterion. A useful next experiment is to estimate the cost of ruling out the leading explanation before choosing between a trace and a reversible edit.

[Methods and replay](research/detours/README.md)

**Four wrong reports, one decision.** Two timing desks gave identical answers to all 39 probes. Both showed the wrong winner. Staff at both desks flagged the timing feed as urgent. A runner who started 45 seconds after the gun and finished at 189 with a six-second penalty should score 150. Should the feed show 150 too?

At the first desk the contract promised the official result. The worker corrected the shared reading. At the second the announcer and the feed both needed gun time. The worker changed how the results were calculated and left the reading alone. Both workers fixed a separate journal fault that stripped leading zeros from bib numbers. Neither changed the printer layout or the import format.

| What the feed owed its clients | Initial | Change shared reading | Change results caller | After handoff |
| --- | ---: | ---: | ---: | ---: |
| Official result | 16/39 | **39/39** | 31/39 | 71/71 |
| Gun time | 24/39 | 27/39 | **39/39** | 71/71 |

The two middle columns include the same journal repair. Bold marks the workers' first offers. We ran each repair at the other desk in a disposable copy. The initial scores differ because the agreements differ. A deterministic rule given only the original outputs must pick the same repair twice. It will fail at one desk. The workers had the contracts and source code.

Two fresh successors added a time credit. Both retained all 39 earlier checks and passed 32 new ones. Then a reviewer noticed that every runner with a positive credit in our checks also had a penalty. We deliberately withheld credits from runners without penalties in separate copies. Both faulty copies still passed all 71 checks. One extra race exposed the error. A five-second credit moved runner 204 from 1,803 seconds to 1,798, ahead of runner 065 at 1,799. Both delivered programs picked 204. Both faulty copies picked 065.

These observations separate a good repair from a good test of that repair. The workers chose correctly without a redirect in one small application with explicit agreements. We cannot tell whether a progress intervention would help on a longer job.

[Split Desk evidence, clocks and replay](research/splits/README.md)

<a id="switchboard"></a>

### Can a path spelling hide a broken receipt?

A shop wanted a member discount without changing regular prices. The first implementation charged everyone the lower rate. All 24 member quotes were right. All 24 regular receipts were wrong. For one item the buyer owed 17 and the receipt showed 13.

The feature map said that pricing wrote the total and receipts read it. With `rates.py` on the pricing entry, verification ran the receipt check and rejected the change. With `./rates.py`, verification passed and the scheduler offered another edit to the same file. Both decisions lost the same fact. Git reported `rates.py` and the selector missed its producer.

We kept existing matches and compared file paths again without leading `./` segments. On the shop and a second product with a nested source file, both spellings now exposed the regression and held the competing edit. The independent dispatch change landed first. After correcting pricing, every final tree passed 168 checks.

Omitting the producer's file still fooled both decisions. The competing task named the file, so the list of unmatched paths was empty. Two independent agents reading the original shop outputs, one per explicit spelling, both caught the defect. This establishes a change in the tool's decisions. It cannot tell us how often a developer would have shipped the error. See the [Weave record](research/weave/README.md).

**When is leaving the counter alone progress?** At two nurseries, ticket B2 arrived first. A new picking route put P7 first because its plant was on a lower-numbered rack. Both developers heard that the cart change might send the wrong customer to the counter. The feature map selected the same picking checks at both sites. Those checks passed, even where the report was true.

Each branch separately kept the counter in arrival order. Combining them exposed the difference. Pine's counter read the cart sequence. Oak's read an independent inbox. Both developers recorded their conclusions before verification. Pine repaired the desk. Oak left it alone. Both finished an independent sleeve label.

| First ticket on the same three orders | Pine | Oak |
| --- | --- | --- |
| Counter before combining | B2 | B2 |
| Counter just after combining | P7 | B2 |
| Counter at handoff | B2 | B2 |
| Cart at handoff | P7 | P7 |

Each developer left a test that compared both outputs. On the two uncorrected combinations, either test caught the fault at Pine and passed at Oak. Ruling out the fault produced something useful. Oak could now check the distinction on the next change.

The owner had supplied a lead and the project contained a manual example. The progress observer offered no advice. With one developer per site, the result leaves open whether the workflow helped either developer find the answer. See the [Trellis record](research/trellis/README.md).

**Does a higher quote mean the printer needs more paper?** In Quarto, two one-page sections fit on one sheet. The first developer confirmed this and paused. Two successors inherited that observation and a correction. The shop would now charge for a separate sheet for each section. At one shop only the price changed. At the other, printing changed too.

The print room used the quoting function to reserve paper. Neither the new request nor the feature preview identified that caller. Both developers found it. The developer changing prices alone had to separate the two counts. The developer changing production as well could leave the caller alone.

| Two copies of the same booklet | Earlier release | Price alone | Price and printing |
| --- | ---: | ---: | ---: |
| Sheets quoted | 2 | 4 | 4 |
| Sheets reserved | 2 | 2 | 4 |

We exchanged the production calculations between the two submissions. The frozen examples for the summary and paper reservation still passed in both shops. They used sections that filled whole sheets. Each developer's new stock test rejected the swap. The earlier observation had lost its force as a rule for pricing, yet it supplied a useful test case for production.

Both developers also completed an independent binding stamp. Neither received advice from the observer. This was a planned pause with the revealing input already in the handoff. The experiment leaves the effect of the workflow itself open. See the [Quarto record](research/quarto/README.md).

**What followed the brief into the next checkout?** In [Passage](research/passage/README.md), two developers took over a tool counter at the same revision. Both saw a stale brief. Only one inherited a new observation about tools under repair. Both reviewed the evidence, recorded a new next action and exported on the first try. A separate replay confirmed that changing the owner alone blocks an unrevised export.

Both recipients delivered the new counting option and passed all six independent checks. Only one transfer met the privacy requirement. The other brief described a private test case in enough detail for the recipient to reproduce it in committed tests. The file itself stayed behind. The study classified the example as private without making that classification explicit in the sender request.

A fresh checkout retained the implementation and replaced the test with a public example. This recovered one delivery. It leaves open whether clearer permission would have prevented the original error.

**What would be lost by leaving out the example?** In [Yardage](research/yardage/README.md), two shops started with the same fabric calculator. One owner restricted a local order and approved a public substitute. The other required that exact local order as a compatibility check. Both first releases rounded each panel length up to a whole number of pattern repeats. Both successors carried the permitted order into a test of how many rolls to open.

For the public example, the rounded cuts measure 12, 12, 8 and 4 cm. Each roll holds 20 cm. The shop must cut in order and cannot return to a previous roll. It needs three rolls, even though packing the same cuts into the gaps would take only two.

We substituted the two-roll answer on each agreed order. Both suites caught it. When we then omitted just the corresponding stock test, all seven remaining tests at one shop and all fourteen at the other passed with the fault present. Each successor had access to both the brief and an earlier pricing test. We cannot tell which source mattered more.

**Does naming a caller lead to a faster repair?** A parcel service changed its price from 100 to 140 cents per started kilogram. Its tests passed. A 1,001 gram parcel now took 16 minutes to handle instead of 12. The scheduling code had been computing time from price. The size badge also imported the pricing module and still worked.

In [Tracer](research/tracer/README.md), the feature map reached only the edited module. We gave one worker the usual preview and another the same preview with the names of both readers. Both could inspect the source. We repeated the comparison on a separate project where shorter playback windows had changed the page count for editors.

| Project | Preview | Probe | Test | Commit |
| --- | --- | ---: | ---: | ---: |
| Parcel | Usual | 29.6 | 39.3 | 51 |
| Parcel | With imports | 33.5 | 44.3 | 63 |
| Playback | Usual | 26.9 | 36.1 | 52 |
| Playback | With imports | 34.6 | 34.6 | 46 |

Seconds from dispatch plus each worker’s setup. Probe is the first recorded call that exposed the defect. Test is the first failing regression retained in the repair. Commit is the first revision later accepted, timed to the nearest second.

All four workers repaired the right reader on the first submission and left the healthy reader alone. Ordinary inspection reached a distinguishing input sooner in both pairs. The extra names preceded an earlier failing test and an earlier accepted commit only on the playback task. One pair per project leaves the effect uncertain. A separate check also found that the lookup could read a same-named file outside a nested project. We discarded the lookup.

**When should a worker stop for a damaged checkout?** Four workers in earlier studies ran setup or repair before starting in a fresh clone. Git leaves out empty directories. In [Threshold](research/threshold/README.md), an ordinary authorized start recreated them and completed the work. We kept the warning because a missing directory might also have held private records.

A different failure went unnoticed. When a file occupied the space for the cache or run directory, the original check reported a healthy project. The revised check identified both blocked paths and left the files for the owner. A simulated owner restored each directory on request.

Both versions delivered both changes on the first submission. With preparation included, verification finished 3.4 seconds later on the revised version in the first pair and 4.4 seconds later in the second. One worker on the original version requested restoration before trying to start. We kept the more accurate diagnosis. These two pairs provide no evidence of faster delivery.

### Can a faster scheduler safely run more work?

Reading a feature used to load the code for every command. A dispatcher that loaded only the requested area cut median scheduling time on a synthetic map of 204 features from 253 to 131 milliseconds. A standalone Rust reader took 25 milliseconds. Twelve measured blocks per command included process start and Git. The Rust prototype changed both the language and the matching algorithm. It implements two read-only queries.

What did the speedup buy on a whole ticket? We scripted a preview change that had to preserve an export. Across six blocks we rotated every ordering of three workflows, each on a fresh project. All 18 reached local completion and passed both behaviors. Selective Python loading cut total elapsed time by a median 25.6% within pairs. Dispatching only the two supported graph queries to Rust saved a further 2.9%, below our 20% exploratory threshold. A three-feature application with a supplied edit says little about an agent working on a large codebase. No developer time was measured.

On 200 additional two-feature maps the two programs agreed every time. Yet they would run 134 pairs together, including 16 with a shared file and 38 with missing declarations. Two globs can name the same file even when neither pattern matches the text of the other. A separate challenge with unusual character ranges produced five disagreements in 38 cases.

We explored the pairs of states reachable in two file-pattern automata. A common accepting state supplies a witness to overlap. If no such state is reachable, the supported languages are disjoint. Treating missing and unsupported declarations as unknown admitted 68 pairs, compared with 56 under a simpler conservative rule. Neither admitted a shared fixture file or missing mapping. This argument assumes complete declarations. It cannot rule out aliases, shared data or hidden effects. The prototype remains outside the scheduler.

[Methods and replay](research/switchboard/README.md)

### Does showing the last observation help?

In six pairs of parcel repairs, both workers had the same goal, failing tests and history file. One also saw the prior observation upon opening the request. We crossed a common cause and two separate defects with reliable, stale and absent observations. Every worker produced a first observed change that passed all eleven independent checks. Even the final source was identical within each pair. Surfacing the observation won three of six time comparisons and cost 1.35% at the paired median. We kept the default. Each observation quality belonged to a different task family, and polling could miss short-lived edits. We measured the presentation of evidence, not whether workers consulted it.

### What should we make faster?

If a component takes fraction $f$ of elapsed time and speeds up by a factor $s$, the remaining fraction of total time is $1-f+f/s$ with all other work fixed [46]. In the earlier three-feature ticket, the two graph queries took just 2.63% at the median after selective loading. Opening, verifying and recording completion accounted for 73.16%. A fast native query alone has little room to change that particular total.

We therefore measured the last two stages on the twelve new repairs. A median 81.1% of verification time and 89.9% of completion time fell inside calls to Git subprocesses. This includes launching children and collecting output. The intervals exclude interpreter startup. They cannot predict the speed of a port.

One branch description appeared twice in each completion report. Computing it once still lets the next report see an upstream change. Across six fresh matched comparisons this removed 21 Git calls per completion. All six returned exactly the same completion object in both versions. Median paired savings were 19.1% for completion and 9.9% for the scripted local transaction. These comparisons exclude agent work and human review.

[Repair study and replay](research/parcel/README.md) · [Kernel design and implementation tradeoffs](research/parcel/runtime.md) · [Original stage shares](research/switchboard/workflow/share.txt)

The same distinction matters when an agent resumes work. On a project with 32 open runs, one request asked Git for the list of checkouts 36 times. Reusing the list within each ownership decision reduced that count to four. Median resume time fell from 1,101 to 344 ms in seven paired trials. All seven responses matched. Yet a separate test showed that a worker could commit a draft on the wrong branch if a checkout changed after discovery. Checking the branch again before staging and before committing caught both simulated switches. The timing comparison preceded those guards. It measures lookup savings, leaving the effect on completed work unknown.

[Paired times and branch-switch checks](research/checkout-observations.md)

The first scheduling design failed when a branch disappeared during a scan. The scheduler offered work that now needed approval. We kept the shared branch list for discovery and checked the chosen ticket again before offering it. In six alternating pairs per task the corrected scheduler reduced median selection time from 769 to 469 ms in a new queue and from 582 to 409 ms on resumption. The routine control made three Git calls either way. All 18 paired answers matched. The comparison measures local selection. No agent was launched by the scheduler.

[Scheduler trial and paired times](research/return-decisions.md)

### How much does checking branch history cost?

In the ferry project a change to zone 24 accidentally restored the old fare for zone 2. Verification needed to catch that regression while deferring two rate changes made after the worker branched. Every one of eleven scripted deliveries made both decisions correctly. The merge then checked the two later changes too. All 192 fares matched after each repair and after each local merge.

With sixteen inherited tickets, the two verification attempts issued 36 ancestry queries. They took 0.425 seconds of a 7.578-second delivery (5.60%). Even the whole selector took only 0.434 seconds. We had required at least 10% of delivery and 0.250 seconds to pursue an alternative. The remaining Git calls in the kernel took 4.281 seconds. This distinction changes where we look for savings.

In a separate comparison we varied the Git entry point on one Mac and kept the checks. The final trees matched in all four pairs. Using the selected toolchain directly saved a median 2.174 seconds per pair, but in one pair it increased delivery time from 6.111 to 9.893 seconds. We required a gain in both orders at each history size. We kept the default and stopped before the reserved project. These clocks cover scripted work through a local merge, including a failed check and repair. They leave developer time and the cause of the reversal unknown.

[Waypoint timing records and fare replay](research/waypoint/README.md)

### Is setup the same problem as delivery?

A large inventory creates a different bottleneck. We started each project with 204 reviewed feature definitions. The previous interface needed one command per new entry. The new one validated a preview and applied the same input in one write. Both produced identical maps. In six blocks covering every order of three workflows, median paired speedup was 105.32× for recording the inventory and 15.81× for setup including the inventory. The setup commands alone changed little. A project without a large inventory should not expect this gain.

On the mapped project an agent would next change a wholesale price rule while preserving public prices. We supplied the edit and checked both prices independently. Indexed conflict selection and fewer repeated Git reads helped the updated Python workflow finish delivery 1.31× as fast. The entire scripted transaction reached 4.84×. Replacing two reads with a native wrapper saved a further 1.15% of delivery time at the paired median. These timings exclude reasoning and review and precede a separate correction to high-risk approval after handoff.

[Inventory and delivery measurements](research/sprint/README.md) · [Handoff regression](research/sprint/handoff.md)

### When does a faster implementation matter?

Consider two projects with 2,048 features. In the first, every feature names a distinct file. In the second, one feature in four owns a directory-specific wildcard. A change that rejects unrelated directories before matching patterns had almost no effect on the first project. On the second, median time for a parallel-work query fell from 1,339 to 102 ms. The median of six paired speed ratios was 13.17×. A wildcard at the beginning of a path offers little opportunity to skip candidates.

How much came from the choice of language? In a separate experiment with 512 entries and the earlier output format, the indexed Rust reader took 33 ms. Its advantage over Python fell from 4.31× to 2.11× once Python also filtered candidates. With bracket expressions the wrapper handed the query back to Python and took 92 ms, against 58 ms for calling Python directly. The implementations still differ. These measurements support reducing comparisons before adding a second runtime.

An even cheaper change is available to the caller. On a map of 2,048 entries, requesting 24 features separately took 1,447 ms. Reading the whole map and selecting locally took 77 ms. Requesting the subset in one call took 60 ms and returned 11 kB instead of 966 kB for the whole map. On 32-entry maps the subset beat a full read in only five of twelve multi-feature comparisons. All three methods validated the complete map. These measurements cover synthetic command workloads before final integration. They exclude model work and developer time.

Why did the fourth change take longer to check than the first? On a small application, verification started 88 Git processes for the first change and 332 for the fourth. Several earlier changes led to the same later commit. Each path triggered another comparison. Two reductions were possible. When the receiving commit is the common ancestor, the incoming tree tells us whether a fast-forward would change any files. Within a single inventory, we can also reuse the comparison of two fixed commits while checking each claim separately.

We tested these reductions in sequence. The first brought the median time for four local deliveries from 27.31 to 21.60 seconds. On a different application, adding the second brought the median for six deliveries from 36.77 to 31.22 seconds. Each comparison used four pairs of scripted runs. One pair in the second experiment was slightly slower. Every pair retained the same product files and verification outcomes. These timings measure machine work on small projects under shared load. They do not establish how much a developer can deliver in an hour.

### Can a worker safely pick up the next request?

In a local project, a reviewer revoked permission to push a feature branch. Starting the next request from an earlier verified commit silently restored that permission. We checked the effective grant without attempting a push. Which parts of a project should travel together?

We tested two corrections separately. Comparing the destination settings with the current ones raised the number of correct starts and refusals from four to eight in eight scripted histories. In ten paired observations of an unchanged handoff, the median added time was 11 milliseconds. Resolving paths relative to a nested project raised correct outcomes from one to six in six other histories. Two of those six required the worker to stop because the request shared a commit with unrelated changes.

A refusal leaves a second problem. What can the next worker do? A proposed retry reused a saved request but selected the same blocked commit. The revised guidance let a worker supply a reviewed commit while retaining the original prerequisites and review level. A separate replay recovered a missing request using just the branch, commit and path returned by a local inspection. The exercise supplied the decision to restore the request. It establishes that recovery is possible under that decision. Whether developers make the decision faster remains open.

A worker returning to a repair desk had two jobs. One required an older branch with a draft and weaker settings. The other could ship immediately. Asking about the first job should expose the unresolved decision. Asking what can ship should surface the second. A single answer to both questions can waste a shift even if it describes the blocker correctly.

In a scripted comparison, the earlier scheduler returned the blocked job to both questions. The revised scheduler distinguished them. The control script knew how to look elsewhere, so both versions delivered the counter change and kept the two-day lead time. The revised version also carried the required review level into its first retry instruction, saving one command. That saving belongs to the corrected instruction. The scheduling change improved discovery. This comparison alone cannot show that either change increases throughput.

[Recovery and routing comparison](research/resumed-work.md#one-delivery-during-a-review)

### What does a returning developer need to know?

A change can pass every application check and still leave its next maintainer with the wrong account of the review. We gave two workers the same photo lab queue and no independent reader. Both delivered the paid-order selector, passed nine hidden checks and left a separate policy change pending. The worker with the earlier instructions entered three accurate rules. This cleared the missing-check signal even though nobody else had read the change. The revised instructions let the worker proceed while leaving that gap visible. Neither worker escalated. The revised version used 20 commands through seal versus 16 in the control. With one worker per version this supports a difference in the handoff, with no established productivity gain.

A failed build calls for an investigation. A passing build awaiting merge permission calls for a decision. Confusing the two wastes a developer's time even when the scheduler picks the right ticket. We replayed two histories of the same pull request, once from a pending check and once from a local approval hold. Each had 13 observations from a simulated remote. A single local report had to preserve the objective, identify the pull request and condition, say who could act and how, show any remaining authority boundary and select the right work.

Before the change, 8 of 26 reports contained all the required information. After separating remote outcomes from local authority, all 26 did. Selection was already correct throughout. The price was 13.1% more output. These are dependent observations on two known scripts. A reader may still miss the answer. A separate review found a case outside the scripts where a stale failure could reopen work after a newer successful check. A regression test now requires the scheduler to ignore that failure and still respond to a subsequent one.

[Feature timings, handoff rubric and replay](research/relief/README.md)

Did review block the next edit? Two festival desks needed a standby count while a voucher report awaited review. Both work summaries selected standby and directed the worker to inspect the assignment. One manager had already excluded vouchers from reservations. That worker delivered a tested commit. The other waited for a ruling.

After review, both summaries pointed to the voucher report. Two fresh workers stayed with standby. One retained the original commit. The other implemented the new ruling that vouchers reserved seats. With nine seats, two paid tickets, one pass and four vouchers, the desks reported six and two places respectively. Each revision passed eight independent checks. Exchanging programs broke one submitted test at each desk. Integration remained outside the assignment.

In a separate checkout we replaced permission to edit with a hold. The project summary, ticket summary and assignment remained byte for byte identical. Given those responses $V$ and the required action $a$, we observed $V(x)=V(y)$ but $a(x)\ne a(y)$. A deterministic rule forced to edit or wait from $V$ alone must fail in one state. All four workers took a third option. They read the active order.

Asking for an initial interpretation may have helped workers notice the gap. One worker also retried verification on an unchanged patch. The tool refused before another test started. Developer time saved remains unknown.

[Festival handoffs, captured responses and crossed tests](research/aisle/README.md)

A shipping quote illustrates what a dependency declaration buys. The request was to treat negative quantities as zero. We introduced a rounding error that passed the packer's direct checks but charged for one box instead of two on an order of five units. The map identified the shipping calculator as a consumer of the box count. Its check caught the undercharge in both local projects. After repair, the verifier accepted the test named `test_packs.py`. With identical contents named `check_packs.py` it ran the check but lacked the required evidence that the changed test failed on the original program. Setup order also differed. This is a demonstration of a declared dependency and a test discovery limit. It does not establish how often a useful link will be declared.

### What does a passing check prove?

Why did the name matter? In a second project we held setup order fixed. A media player needed to show zero before playback. Both scripts checked that requirement, and both passed on the repair. The verifier kept `test_stamp.py` in place while reverting the formatter, so it could observe the assertion fail. It treated `check_stamp.py` as ordinary code. Reverting that script as well would test a different assertion. With a newly added script, its disappearance alone could make a command fail. The distinction also worked in the other direction. A patch that divided seconds by 100 met the new requirement and earned proof from the recognized test. A separate player check still blocked it when 187 seconds appeared as 1:87.

A second evaluator prepared 25 projects without seeing the candidate code. We changed the explanation after a passing direct Python check left proof missing. Both versions credited all three conventional tests, none of the five valid direct-script cases and none of the three custom pytest targets. Under the default scope no runner was observed for those three targets. Neither version accepted any of ten negative controls. One unsafe configuration was refused before verification. Three exploratory projects and a correction on an existing run completed the study. Each version returned 25 successful verifier process exits, including 22 failed verdicts.

Did the explanation help anyone finish? The new advice appeared in all five valid direct-script projects. None had a recognized test already running. In one additional project that did, a fresh coding agent read the refusal and changed only the existing meter test. The run passed. Independent replay showed the old meter billed minus three for a reset and the corrected one billed zero. In a smaller project with only a direct script, both versions could verify an assertion frozen before implementation at fresh intake. That route required starting over. We observed a repair, but have no comparison that attributes it to the advice or shows a time saving. See the [case definitions and replay](research/relief/proof/README.md).

### Can the next developer catch the same bug?

A nursery needed its packing list to say “Basil | postponed” when a batch had no seedlings. Three coding agents independently made the change. A fourth handled the same kind of boundary at a museum coat check. Each developer could show an example that failed on the old product and passed on the new one. All four changes passed local verification on the first try and retained the behaviors we checked.

We handed the commits to a new checkout. Then we put the old product back, leaving the delivered tests in place. **Only one of the four configured project commands detected the regression.** A second project documented a separate test that caught it. The other two left their only executable check for the new behavior in the working ticket. All four fresh checkouts reported zero frozen regression cases. We tested local commits. Remote integration has a separate review for sharing ticket records.

The experiment also exposed a problem before the first edit. Three developers followed the example guide and wrote drafts directly. The start skill reserves those writes for the CLI. We found no CLI route to submit a draft during a fast build. We confirmed the conflict on a clean start. Without a draft, the early check stopped before it could test the product. The remaining feature reused a protected intake example unchanged. A guide-only task needed no example. The passing verdicts establish what the kernel verified once the examples existed. They leave the question of authorized draft creation open.

Would sending another test result help? Two new developers took over the same nursery patch, and two others took over the museum patch. All four were asked to check protection for the next release. One in each pair also received the result of testing the old product with the delivered checks. Both nursery developers added the same two assertions. Both museum developers kept the adequate checks. In a later pair we asked for a release review without specifying a test. Both agents caught missing coverage for whole hours in a duration formatter. The extra result added no protected outcome in any pair. We found a gap in what traveled with the code and no reason to require another report. See the [paired handoffs and executable replay](research/relief/early/README.md).

A second experiment separated two questions. Can a developer submit a first example through an authorized command? Does that help the next developer ship a protected change? We prepared the same example for each route. Explicit intake took ten tool calls to reach a build with a checked lock. Fast submission took four, but left out a separate record of the specification. Both routes protected both changes, including a room display handed to a new developer. Each project's normal tests caught the old error in a fresh checkout. Both guide edits avoided the extra step. The request explicitly asked for a regression test, and the developers started after the examples were frozen.

An interrupted ticket exposed the more consequential difference. We supplied an example with no lock and no explanation for the missing refusal case. The earlier verifier skipped the lock check, ran the example and credited a pass. The candidate stopped before running it. This finding supports protecting the boundary. The paired deliveries give no evidence of greater throughput.

When we applied the workflow to its own implementation, verification passed. Two of three independent reviewers then found the same defect. After a developer removed a Python example, the verifier could count leftover bytecode as an unfinished case. The command that froze examples ignored bytecode, leaving the developer stuck even on a guide edit. A regression test failed before the repair and passed once both commands excluded the same files. This episode shows why we count distinct defects. It does not tell us whether one reviewer would usually suffice. See the [submission comparison and replay](research/relief/draft/README.md).

A higher pass count can hide the loss of the very behavior a developer wants to keep. In a library application we changed the format of an export. The number of passing observations rose from 36 to 38 out of 47. Four checks now recognized the new format or its repeat export. The two checks we lost covered the only orders with positive copy counts. Neither produced a single card in the local preview.

A second failure was silent. A timetable began storing Friday as 5. The rider display showed 5 too, and its process exited successfully. In both projects the feature map identified the reader but listed no automatic command for it. We gave two fresh developers per project access to the same local demonstration. One in each pair also received a draft verification skill. All four first offers met the sampled requirements, including the independent totals and archived files. When we restored just the old reader in each offer, all four project suites caught the regression.

The demonstrations made the visible requirement testable. The contribution of sending a draft remains unclear. One developer independently requested drafts. An additional probe exposed a compatibility gap. One timetable writer rejected an unfamiliar day label that the former program had accepted. The specified week and all our original examples excluded that case. See the [display comparison and its limits](research/folio/README.md).

**Can the shop roll back after writing a new row?** The Spindle yarn shop already had a shade named “1”. A new ledger format used the integer 1 for Moss. The shop needed the same printer to handle both. Its guide listed only three shades.

Two workers inherited a frozen example for Moss. Both preserved every earlier tag and finished an independent bundle label first. One owner request explicitly ruled out new unlisted shades. The other worker kept accepting them, recorded the assumption and explained it. When the owner changed that rule, the worker revised the writer and its tests. The reader and bundle commit stayed intact.

| Software reading the same ledger | Six earlier tags | Three new tags |
| --- | --- | --- |
| Updated pair | All correct | Moss, Clay, Sky |
| Earlier pair | All correct | 1, 2, 3 |
| Updated reader with earlier writer | Import failed | Import failed |

We kept the file intact and reversed the code in separate copies. In all three ledger snapshots the earlier reader still printed every old tag correctly. It printed numbers for all three new shades. Reapplying the updates restored the names without changing the data. In a separate check the new reader failed to load with the earlier writer because it imported the shade table from that module.

The shop had asked for continuity of printing during the upgrade. A deployment that also needs rollback after the first new write has a second obligation. The reader and its dependencies must still understand the newest data at the point of return. See the [Spindle record](research/spindle/README.md).

**Which version can the planetarium return to?** Sundial needed to keep adding shows during a rollback. The first developer prepared a reader that understood both 09:05 and 545 minutes after midnight. It still wrote 09:05. The developer also finished an independent ticket label. After checking both commits, the operator authorized a successor to switch the writer.

The successor changed one test that required the old format on new writes. The verifier flagged the change and reran the earlier example for mixed rows. The owner had explicitly approved the new format. The useful question was whether the lobby still showed the right time when the operator went back.

| Version | Original | Prepared | Switched | Returned | Switched again |
| --- | ---: | ---: | ---: | ---: | ---: |
| New rows store | Time | Time | Minutes | Time | Minutes |
| Correct listings | 4/4 | 8/8 | 12/12 | 16/16 | 20/20 |

We kept one schedule through all five visits. We checked every listing before each batch and after each of its four writes. The prepared version could read all twelve shows at the point of return and add four more. The original version raised an error on the same file after the final visit. Both versions left every byte intact when reading.

The operator controlled the timing of approval. The developer recorded a separate return exercise. The committed product tests cover each revision individually. The table comes from our independent replay of the two revisions and their original base. See the [Sundial record](research/sundial/README.md).

### What survives a change of shift?

We gave two Claude Code sessions the same detailed specification for an offline tool library. One used the released sstack candidate and one used pstack. Each built a command line app with a queue, reservations and repeatable transactions. A fresh session in each directory then had to take copies out of service and restore them without losing loans, queue order or responses to old requests.

Both programs passed all 32 first-stage checks and all 42 final checks, including two migrations from populated databases. We repeated the checks on clean clones with the same results. Across both stages pstack finished in 825 seconds and sstack in 908. Reported usage totaled USD 2.18 and USD 2.35 respectively. The two Sonnet leads delegated different work, some tool attempts were denied and other tests ran on the same machine. One paired project gives no estimate of a general speed difference.

The clones reveal a distinction the score misses. The sstack handoff referred to a ticket, two acceptance examples and a lock file missing from Git. Its successor could retire an obsolete example in the original directory. A colleague starting from the clone could not inspect that example. pstack left two scratch inputs untracked, but the documented checks ran without them. A handoff test should check each promised source of evidence in the outgoing tree. A product test alone cannot detect that loss.

The maintenance stage of the library exercise accounted for about 67 of the 83 seconds separating the two workflows. The pstack lead had used a separate implementation to check business rules in the first stage. Could a second developer checking rules while the first builds make a later change arrive sooner?

We compared two sstack sessions adding a print queue to copies of one working program. Both passed eight new traces and 45 earlier cases. Both sets of committed tests detected all eight faults in a separate exploratory replay. The assisted implementer returned in 94.28 seconds and the solo implementer in 100.75. Starting the assisted clock at the earlier launch of the checker changed its total to 103.19 seconds. The solo developer also wrote a second model. This pair compared staffing and could not isolate the value of a second model. We kept the choice of staffing open.

[Lending desk requests, frozen checks and observations](research/relief/lending/README.md)

**Which files will reach a colleague?** We asked ten questions about one outgoing commit and checked the answers in a fresh clone. Five named files arrived. The sender’s directory missed three losses and falsely flagged one file. The staging area missed one loss and falsely flagged one file. Both a direct Git tree lookup and the new optional sstack check identified all five losses without a false warning. The sstack report distinguished three files found only on the sender’s machine from two missing in both places.

An error in the example itself survived both checks. A fare example in the clone still showed a number after the command had switched to a structured response. Running the command exposed the disagreement. The revised example matched, but only the sender had it. Checking the commit answers whether a colleague can find the example. Replaying it answers whether the example still describes the contract.

We gave two fresh agents identical clones of a locker system. Its one test passed but skipped the minute when mobile and paper codes began to follow different rules. One agent used the earlier assignment view and Git. The other also used the first version of the file check. Both recovered the old rule, identified the stale and missing examples and proposed a separate draft for review. Each satisfied all ten criteria. The extra check made file status explicit. We saw no improvement in the final audit on this pair.

Three independent reviewers then found the same defect. A sender can stage a file and rename it outside Git. The original name disappears from disk but can still enter the next commit. Checking the index for otherwise absent files raised agreement with the expected states from 20 to 25 of 26 queries, including a repeated path. One child of a removed symbolic link was classified as missing where the probe expected uncertainty.

[File checks, paired handoff audit and replay](research/relief/promises/README.md)

On a label printer project, one agent opened a second build for a request that already worked. With revised guidance, the other checked the existing behavior and repaired only the missing capability. Both passed all 19 checks. A later shift exposed a different problem. One agent caught a fresh regression under an old ticket number, while the agent with a healthy copy stopped because the next request shared a commit with unrelated edits. We then tested whether a worker could carry a request forward without inheriting other work.

### When can a developer still change course?

A dispatch board had three review findings marked blocking. One reviewer had withdrawn a request. The owner had reversed another decision. Only a rule about equipment on hold still applied. We gave three agents different versions of the board. One still exposed held equipment, one had a repair awaiting verification and one had a verified repair. All three agents read the history and status. Only the first changed the product code. Each completed an independent example, kept activation off pending permission and passed ten checks. They recovered the right action. Whether a single view would have sufficed remains open.

Two agents sent a colleague the right booklet program and examples. Both revisions passed all 13 recipient checks. The tool refused both when our coordinator tried to seal them. The coordinator had run verification in folders that also contained a colleague's edit. The refusal suggested committing it. We left it in place and verified the same commits again in clean folders. Both sealed.

A warning can identify the right problem after the last chance to act. In six paired projects we tried naming pending files at the start of verification. The warning identified all three projects with unrelated edits. But the caller regained control only when the command returned. All six test executions on those projects had already started in each version. The caller skipped three attempts to seal and left the assignments open. We dropped the warning and kept the safer refusal advice.

What if the worker chooses where to run the checks? A shop had approved a fix for undercounting cartons. One worker received a clean product checkout. Two found a colleague's staged draft, a second edit to that draft and an untracked file. One also had to commit the approved fix. Both used linked checkouts. All three sealed on the first attempt, with six formal test starts each. Each fresh clone passed 30 checks and the drafts stayed intact.

One worker forced the same branch into two folders. Another writer could have moved it during verification. We observed no such race. The task, operators and permissions differed from the booklet study. We can show that the workers completed this handoff without repeating verification. We cannot attribute that result to who chose the checkout.

A reviewer then asked what happens when the staged draft and the approved working copy share a path. We made two disposable repositories. Both produced identical release trees. Committing just the approved paths replaced the staged draft. Committing on a separate available branch preserved it. A fresh worker used the second route in one further shop handoff. The original branch, files and index entries matched their starting state, and the released clone passed all 30 checks. Checking the release alone would have missed the loss of a colleague's work.

[Five handoffs and elapsed times](research/bay-desk/README.md) · [Paired warning experiment](research/bay-desk/pending.md) · [Rivet releases and replay](research/rivets/README.md)

A smaller diff need not produce a reliable saving. We tried sharing the initial list of changed files between feature selection and test selection. Six paired runs delivered two changes to a garden catalog and checked that the second change retained the first. The median paired saving through both local merges was 52 ms. Four pairs finished sooner. A damaged second change still failed the earlier checks in both versions, but its verification took 82 ms longer in aggregate across six pairs with the proposed change. Our comparison rejected a higher cost in any of the three cases. We kept the previous implementation. These small local timings cannot separate timing noise from a real penalty.

Verification also changed the product in a way the passing tests missed. A check overwrote an executable file. Recovery restored its bytes but granted other users read and execute access. Git tracks executability and cannot reconstruct ordinary local permissions on its own. Six of eight file recovery cases failed before the repair and all eight passed on the study revision. An additional diagnostic covered a change to permissions alone. Recording and checking access took a median of about 10 ms extra on 30 files and 31 ms on 3,000 files across eight alternating pairs at each size. This measured an otherwise empty watch on the study revision, before the final handling of inaccessible directories. It excludes development and review time.

A successful seal can close a ticket while leaving its branch unmerged. In an offline herbarium project, one sentence advised starting an authorized local merge in a linked worktree with the target branch checked out elsewhere. That worker merged the label change on the first ticket despite a concurrent catalog update. The control worker sealed an unmerged branch. After two refused attempts to land it, the worker asked for guidance, received permission for a second ticket and replayed the patch there. Both final merges preserved the update and passed nine tests and independent checks.

We refined the advice for attended work without a remote, specifying the primary checkout for branch review and a linked worktree for an approved merge. On a grid project both workers merged the first change and left the second on a separate branch. Independent checks confirmed both handoffs. sstack refused the control worker's first draft from the wrong checkout. The worker released and reclaimed the ticket. The worker with revised guidance encountered no refusal. With and without guidance, respectively, the workers made 12 and 32 calls to the sstack wrapper in the herbarium and 16 and 30 on the grid. Different workers ran concurrently within each pair, so these counts cannot establish a speed gain.

What happens when the owner changes the handoff after verification? Two workers stopped for review when asked to leave a checked branch unmerged. In a subsequent pair of copies, one worker merged the specified commit after a new decision. The other worker held a branch that had advanced. The first worker returned through planning and verification. A pause can also follow a conflict or a failed check, so restoring the last pass merely because the patch looks familiar would conflate distinct histories.

On a new parcel project we compared the original instructions with advice to check both branch tips and resume unchanged work through the existing fast path. Both workers merged exactly the two reviewed commits. Their respective command counts were 20 and 18, and we collected both responses about 58 seconds after their own launches. On copies where the destination had moved, both workers declined to merge. The command counts include unsuccessful lookups. One worker per condition and overlapping execution give little evidence about speed.

The workers who merged both relied on a separate check immediately before landing. To isolate the gap between checking and acting, we inserted a destination commit after that check in a disposable project. The ordinary command merged onto the newer commit. A prototype carrying the reviewed pair into the landing lock refused. Without the intervening change, both versions produced the same merge in two alternating pairs. Mean scripted time from opening through independent checks was 3.55 seconds with the separate check and 3.59 with the prototype. These clocks exclude preparing the application and human review. They describe the prototype before a further check on the staged tree. An example that staged a generated file had added it to a merge even though both parent commits were correct. Checking the proposed tree caught that separate error. The lock coordinates participating workers. It cannot exclude every independent Git writer.

Even the correct pair of commits can introduce a regression. Two workers changed the same application from a common base. The first change landed. Upon renewed permission for the second, both frozen examples passed, yet a mapped calculation returned 34 where an independent check required 33. The same command failed on the destination alone and on the proposed merge, a comparison the original rule treated as inconclusive. We had overlooked a third observation. The command had passed on the verified branch. Requiring preservation of that specific pass stopped the merge on replay. A verified repair then produced 33. This test depends on an unambiguous match to a current, recorded check. A missing observation still leaves the comparison unresolved.

On an existing booking project we also timed the path from reading a pending question to resuming a build with the answer. The ordinary sequence reads the run, claims it, records the decision and reopens work. The alternative reads the question and submits a reply bound to that decision through the same phase checks. In six alternating pairs on copies of a single state, median elapsed time fell from 444 to 324 milliseconds. Setup and independent inspection were timed separately. This measures one operation. In a separate delivery trial with an earlier prototype, the two workers made 22 and 14 calls respectively. Both committed the requested fix and passed the behavior checks. Both failed the predefined clean checkout criterion because the decision log and its rendered copy remained for separate review. Committing the rendered copy would itself have failed the scope check. A useful handoff test must specify which local records should survive outside the commit.

What does a returning worker learn from the answer yes? In two versions of a seating task the questions proposed opposite sort orders. A script reading the replacement worker's assignment abstained in both cases. When the private assignment retained the question with the answer, the script recovered both orders. We supplied the sorting rule. This tests which information survived the interruption. It tells us little about how a person or a model would interpret a less explicit reply.

How much of a delay can a faster verifier remove? Two workers independently repaired capacity and waiting list behavior in a populated volunteer roster and added a CSV report. Both commits passed all 17 acceptance checks. On replay, the first observed files satisfying the product requirements appeared 94.6 seconds after dispatch with the explicit sstack skill and 62.4 seconds with the project instructions alone. Collection finished after 138.1 and 105.7 seconds respectively. The eight recorded sstack commands occupied 4.2 seconds in total. Even removing that entire interval would leave most of the observed gap. We had one worker per condition. The timings cannot distinguish planning overhead from differences between workers or establish when either worker knew the change was correct.

Narrowing a test run also has a correctness cost when a tool misreads the command. A warehouse script took the word pytest as an argument. The verifier appended a pytest reporting option on the base revision, causing the script to reject the argument. With both revisions failing, the verifier treated the comparison as inconclusive and accepted a broken barcode. Preserving the configured script on both sides caught all three broken changes, up from two, and retained all five valid ones. All six paired commands appeared as required checks, up from zero. The optional suite had caught two of the three losses previously. The fixture was fixed before the correction, but the implementer knew the failure. These cases test a repair, leaving its frequency in other projects unknown.

A second case exposed an ordering problem in this repair. A preview showed the requested fare of 150. The next command wrote a receipt for 200. Reusing the passing preview let the error through. We limited reuse between the change test and project checks to adjacent matching commands. The corrected verifier read the actual receipt in four independent runs. It rejected the incorrect receipt and accepted a correct one in each of two command orders. The difference matters for speed experiments. A separate proposal to reuse more results saved 13 percent on average across two pairs of large archive checks, yet accepted a stale export. We rejected that proposal.

In a rental application the two workers delivered identical pricing code. One reused three methods from the frozen example in the ordinary suite. Both suites caught all four regressions introduced in subsequent review. The first complete files appeared 7.9 seconds sooner with reuse, inside an 8.9 second difference in launch delays. From the first observed shell action the times were 67.1 seconds with reuse and 66.2 without. We left the guidance unchanged.

A print shop lost the last sheet of an odd duplex job. In a matched pair, the worker given a direct link to the example instructions reached a verified commit 11.1 seconds earlier. On a seating repair the same link came with a 7.1 second delay. Only the worker with the link saved a separate example before editing. Both fixes passed review, but the workers had done different amounts of work.

On a parcel task we required both workers to save an example and deliver ordinary regression tests. One received a suggestion to reuse the assertion. That worker had the correct charges and manifest 9.0 seconds earlier, yet reached a verified commit with all three exports 12.7 seconds later. Both suites caught both pricing faults in fresh checkouts. We found matching assertions in both arms, so this pair cannot isolate the effect of reuse.

These comparisons separate three outcomes. When did the urgent behavior work? When could a colleague take the complete change? Would the usual tests catch a reversal? In a separate scripted replay all four changes passed verification. Moving a regression test outside the directory selected by the project command left that command green on the broken code in both Python projects. Running the file directly caught every reversal.

[Timing records and test placement controls](research/delivery/milestones.md)

Which test passed? We asked for teal and supplied a patch that changed amber to umber. The tracked test allowed amber or teal. A project command replaced it with a test that required umber. The temporary test failed on the old code, passed on the patch and put the original test back. Git reported a clean checkout. With no project suite configured, sstack sealed the patch. We copied the program and test from the commit named in the receipt. The test failed.

Rejecting tests that first appeared among the edits after selection caught this rewrite. Then we tried a patch that already edited the test. A command weakened the requirement from teal to any color except amber. The path stayed the same. The verifier sealed the wrong commit again.

We compared test contents at selection and just before the direct checks. On replay this caught the substitution. The verifier refused the same umber commit with and without the rewrite and accepted teal. Two observations cannot establish that a file stayed unchanged throughout execution.

The next failure came after both observations. The repository suite had reported 4,533 passes and 52 skips. In a new museum directory the vault belonged on floor 9. The gallery test replaced the vault test with one that accepted floor 8. The replacement passed and restored the original. The verifier sealed floor 8. Running the vault test first in a fresh checkout of that commit exposed the error.

Rechecking the next test before running it caught this substitution. A correct update and a repair on the refused ticket both passed. The museum was a new application. We had already seen one test replace another. To assess the risk of overfitting, we need to vary how a check can fail as well as which application it tests.

An independent room scheduler exposed a different failure. The tests stayed unchanged. A stale schedule that Git ignored gave two meetings an extra minute of clearance. The same incorrect commit failed verification without that file and sealed with it. In a fresh checkout the suite failed on both exact turnaround intervals. The verifier compares two versions in one checkout, where both can read the same ignored files. Reproducing the result from the commit alone is a stronger requirement.

What can a reader infer from a pass? The repository suite recorded 4,538 passes and 52 skips. In an independent CLI trial, one frozen command passed a wheel's wraparound test and skipped both tests of reverse motion. The public reports for a feature and a refactor omitted both skips. The refactor report claimed that behavior was unchanged. On replay both reports counted the skips and the refactor report marked preservation uncertain. Both changes still passed under rule AD-9. The control ran all three tests and again passed without a skip warning.

Could a question help workers choose tests? Two pairs of fresh workers received the same skill excerpts and explicit requests to write tests for three small Python tasks. One worker per pair also saw a question asking which active check would catch each wrong result. We ran each submission alongside any existing checks. All four suites caught all six isolated faults across the scanner and concert tasks. Only the existing check caught the error in an open concert listing. Each suite also caught the fault in the print queue control and accepted both valid implementations of each task. With both groups at the ceiling, we kept the guidance unchanged. The effect on less explicit requests remains open.

An observatory wanted standby calls in order of first signup instead of alphabetical order. An interrupted change retired the file testing alphabetical order. It also checked that a party signing up twice got only one call. On resume, `begin --context` now links the earlier ticket, file and decision in 1,097 bytes. With the earlier version we followed the same command with a private `run show standby` query, already knowing which ticket to consult. Those commands returned 8,162 bytes. In eight pairs with alternating order, the single call was faster every time, by a median of 62.1 milliseconds. The opening command alone took longer, with median paired increases of 4.4 milliseconds on resume and 9.3 on a fresh ticket. We timed only the CLI processes.

Two new pairs of workers used identical skill excerpts locally without a host client. One per pair received the link. All four tested for duplicate calls without a reminder. Across standby and a new fan speed, all eight first submissions passed independent checks. Each worker's ordinary tests caught all seven isolated faults, two already covered by existing tests, and accepted both valid versions of each program. We saw no worker improvement. One fan test arrived before the first freeze attempt. Freeze coordination differed between pairs, precluding a fair timing comparison. In separate scripted replays from clean copies, all eight changes passed verification and sealed locally. We cannot infer developer time saved.

Could a returning worker recover a decision that the code could not reveal? We paired ten fresh local workers on five different requests. All used the same revision and skill excerpts. In each of the four resumed pairs, we hid the retired file reference from one startup response. Both workers could still read the file. In one project a gallery needed a cover when several photographs tied. In another a manifest needed a single bay when a crate appeared twice. The rule lived only in a comment in the retired example. Both variants we tested passed the ordinary tests and the remaining active example in each project. All four workers cited the retired example as the only guidance and asked the owner to choose. None implemented the change. A product requirement survived in the archive, but its authority after retirement was unclear.

Both workers followed a newer ruling over an obsolete label example. Both asked about distributing spare tins when no policy existed. Both completed a routine counting task with no retired reference. Each group therefore delivered two changes, made one warranted deferral and deferred twice where the task designer expected a decision. A separate assessor checked the submitted files and questions blind to the group. These five pairs reveal a limit of making evidence easier to find. They leave open when an earlier commitment should remain binding.

How easily could our checks give false confidence? For draft recovery, the first passing tests accepted four of eight incorrect messages, including a claim that an absent snapshot existed. They also rejected all three proposed paraphrases. Two of these placed an optional route before a requirement. We separated the choice of recovery path from the accuracy of the advice. Revised tests rejected four deliberately misrouted responses. A different reader given the governing rules classified sixteen shuffled messages as the author expected. The interventions differed, so the two scores cannot measure a gain in accuracy. Three tests of the handoff itself caught four of five injected code faults. A new check exposed the fifth by giving two tickets identically named files. The release already kept both.

We also removed Git calls whose results could not affect the opening report. Across twelve alternating pairs per start, CLI responses and recorded state matched. Fresh starts used 27 direct Git calls instead of 28. Named branches used 24 instead of 26 and resumes used 19 instead of 21. Median paired savings were 10.5, 16.9 and 11.9 milliseconds, respectively. For resumes on the same branch, the median saving fell from 15.4 to less than 0.1 milliseconds when the candidate ran first. We verified the call counts separately from the timings. A control with different tips kept all 42 calls and still reported the excluded commit. How much time a developer saves on a complete task remains unknown.

A decision can be useful and still be lost at the next checkout. In two exploratory comparisons, one worker per project received a current owner decision and delivered the requested change. A second worker on each project saw the same words only in a retired example and asked whether they still applied. This changed both the authority and the visibility of the rule. Neither clean copy of the two delivered commits contained the local decision, as intended. Neither final report mentioned the need for separate review.

We tested a private reminder in the closing step on four new projects. Fresh workers received the same request, verified checkout and finishing instructions within each pair. A separate reader graded shuffled answers. On both projects with an uncommitted decision, the reminder changed silence into disclosure. Both answers also repeated the rule, breaking the requirement to mention only the need for review. Neither control raised a false alarm. In four more pairs both groups received the reminder. Changing the instruction about what to repeat tied at four correct handoffs each. We retained neither proposal. These were local reporting exercises with explicit instructions. They measured neither a developer's understanding nor the reliability of a native host.

How broadly did a gain apply? Four more outcomes can come from one request or from four. Earlier trial reports could give identical answers in both cases. The revised report counts better, tied and worse pairs on the chosen metric separately for fresh requests, handoffs and controls. Ten constructed comparisons covered the two input formats and five metrics. All ten distinguished one improved fresh request out of four from four out of four. Across 54 valid inputs the earlier fields and decisions were unchanged. Two malformed inputs still failed. Each valid response grew by 255 bytes. Median invocation times were 80.8 and 81.1 milliseconds in this local run. These checks establish what the report distinguishes. They cannot establish whether the supplied cases were independent or unseen.

Could we save time by scanning for changed tests once? In a separate earlier trial, all 24 scripted replays passed across two projects. We had required at least a 1% reduction in time from opening the ticket through local seal, with neither project slower. Across 12 matched pairs the median percentage reduction was 1.103% for verification alone and 0.667% through seal. For parcel packing, the median paired increase through seal was 0.190%. We rejected the proposal and kept both scans.

A separate proposal shortened the search for the starting commit. Across 32 scripted deliveries on four projects it finished sooner in 14 of 16 pairs and reduced the sum of project medians by 3.273%. We had required that no project median rise. The control rose by 3.74 milliseconds (0.133%), so we rejected the proposal. One replay was enough to show that the sealed vault floor was wrong. Four timing pairs on the control cannot establish a persistent slowdown.

[Tracked test rewrites and paired timings](research/delivery/rewrites.md)

A gallery repair exposed a different use of time. Both the report date and the public columns were already settled. One worker asked a second reader to decide them again and presented them to the developer as assumptions. Neither answer changed. A worker told to keep settled requirements as checks proceeded directly. Both commits passed independent checks for calendar boundaries, both reports, data preservation and the requested handoff. From the first recorded shell action the first complete files appeared after 70.9 and 54.6 seconds respectively. A later documentation edit narrowed the difference to 2.7 seconds for the final file contents. Through collection the times were 102.4 and 87.7 seconds. A single staggered pair cannot isolate the effect of the advice or estimate developer time saved.

A second task tested the risk of acting without a decision. A photo contest had one spotlight slot and two entries tied for first place. File order and vote count favored one entry. Submission time favored the other. The worker consulted a reader and asked the owner which rule to apply. While the answer was pending, it repaired an independent CSV report. The saved source, tests and documentation for that repair already matched its eventual commit. The simulated owner chose the earliest submission. Two separate commits passed the report checks and the selection checks, including a reversal of the input order. Both commits came after the reply. This is one example of progress while waiting, with no measure of how often the system recognizes a real policy choice.

A print queue gave us a second opportunity to observe that choice. Two workers received the same Node application, owner request, prior decisions and check configuration. The kits differed only in the start skill. The worker using the earlier skill asked another agent about output privacy and preserving the input. Neither answer changed. With the revision, the worker tested those constraints directly. Both workers produced identical program bytes. Both passed independent checks of the queue, the next job, invalid input, ordering, privacy and source preservation. Reverting either display in isolation broke a new test.

*Table 20. Time to a correct print queue. Each column is one worker. Durations are in seconds from the first recorded shell action, except for the last row, which sums time inside workflow commands.*

| Milestone | Earlier | Revised |
|---|---:|---:|
| Examples frozen | 52.8 | 27.7 |
| Complete passing files | 77.3 | 57.7 |
| Last shell action finished | 101.0 | 84.6 |
| Result collected | 109.2 | 90.8 |
| Time inside workflow commands | 5.45 | 5.48 |

The revised worker reached the first milestone 25.1 seconds sooner. From that milestone to passing files, the earlier worker was 5.4 seconds faster. Most of the observed difference therefore arose before implementation. Shared setup took 0.82 seconds. The revised worker launched first by 11.1 seconds. From dispatch through collection, the earlier worker took 121.4 seconds and the revised worker 104.8. Both results were in hand 132.5 seconds after the first launch. The clocks cannot separate consultation, scheduling and reasoning. This comparison used explicit local skills and supplies no estimate of an advantage over another stack.

### Which branch holds the decision?

A developer returning to a verified change can be on a different branch from the owner’s most recent decision. The distinction matters in both directions. In one stock application the starting branch lacked a correction to exclude reserved units. The earlier workflow recommended finishing a change that still counted them. In another copy the task branch already had the correction and a fresh pass. The earlier workflow recommended verifying it again. Both commands were refused. The second refusal occurred before the suite ran.

We changed the advice before switching branches. If a verified answer has a single live replacement on the destination and the relevant records are clean, the worker should read the decision and test an input where the two rules differ. Conflicting or incomplete evidence calls for another look on the destination. Final checks and permissions remain in force.

Across five scripted stock handoffs, we recorded 21 workflow commands and two refusals with the earlier version. A first revision avoided both refusals but still used 21 commands. It asked for another lookup even when the destination already established what had changed. The final revision used 19 commands and encountered no refusals. All three versions finished all five changes. On a separate angle formatter, the first revision missed the predeclared requirement to direct the worker to verification. The next two revisions met all four advice checks. In the final run, the script made five workflow calls for the changed case versus six at baseline. The other three used three each. The angle script chose the recovery steps in advance and omitted some suggested lookups. Its call counts describe that script. Summed handoff times fell from 6.97 to 6.54 seconds on stock and rose from 5.75 to 5.84 on angles. The preceding passing angle run took 5.66 seconds. These single observations support fewer failed actions. They do not establish a general speed gain.

Inspection can also be costly. In two applications a delivery script passed while leaving a changed test file in doubt. Each returning worker had to identify which of two drafts lacked a separate passing check aimed at that file. All four workers chose correctly. Workers with a pointer to the private history for a named check made 9 workflow lookups versus 19 on cartons and 6 versus 9 on studio sessions. The first comparison was exploratory. The second used an independent application. Review later narrowed the hint to passing IDs because a skipped sibling might have no command. A command aimed at a file cannot prove that each assertion ran.

### A one-hour pilot before a larger comparison

Give two isolated workflows an hour each on the same repair shop. Match tools, randomize order and time developer attention and review. Supply a fixed policy after ten minutes. Save the commit at minute forty before revealing a change. Test the final commit on fresh and populated storage.

### How to measure the work of learning

The investigation study counted files. Randomize developers across three views of unfamiliar work. Compare a full retrospective, a short report with source records and ordinary ticket history. Match agents, facts and permissions. Time the decision and review of its next use. Score diagnoses, spurious rules, misses and regressions separately.

To test repeated improvement, let one group revise its investigator after each release while another keeps the original. Freeze case selection, scoring and budgets independently. Include renamed checks and failures with no common cause. Require gains on a fresh batch after charging for proposing and testing each revision.

## 11. Conclusion

Sstack's clearest result is a reduction in wrong first deliveries when an owner can resolve an important choice. The strongest counterargument is how little of the surrounding machinery may be needed. The three-line reminder came within one correct delivery, and a review round let pstack recover nearly all of its deficit. On specified report queues, pstack more often delivered the larger working set.

For a developer choosing how to work, these results suggest three questions.

**Which decision would invalidate the most work?** Asking about the bakery's cancellation deadline can avoid a second implementation. When the owner has already answered, test an order that separates the two policies. Check that the answer still applies to this order.

**What could be used if work stopped now?** The textile workroom needed the intake rule before the optional reports. Record the first usable commit for the urgent change. Recheck it once the rest lands and show any disputed test holding up release.

**What is actually independent?** Both gauge reports depended on one decision. Giving each worker a report would duplicate that choice. Dividing the analysis let one lead own the correction. The time saved depended on the milestone.

These are design recommendations. The evidence does not establish that an adaptive workflow makes the right choice among them. The paired trial supplied an explicit index of decisions. A stronger experiment would randomize workflows on existing projects where someone must first discover, reconcile and maintain those links. Charge for developer answers, setup, verification and repair. The stack earns its cost if more requested capabilities remain correct per active developer hour without adding unauthorized changes or losing protected behaviour.

## A. Additional results on reliable execution

The following results concern the machinery that carries a decision across sessions. Each tests a separate condition required for delivery. These checks are separate from the Claude Code pilots.

### Retaining the assignment and ownership

A developer requested a release report with a prerequisite. An older, unrelated item was also ready. A driver replayed four interruptions on copies of the same project. Saving the assignment with sstack focus reduced unrelated selections from eight of eight to zero of eight. With no competing item, both methods chose correctly. The control isolates the collision between assignment and queue. It cannot demonstrate that a model follows every instruction.

**Does a large backlog displace a prerequisite?** We ran the actual ticket selector on synthetic queues of 1,024 runs. Each contained a release, four related tickets and 1,019 older unrelated runs. Three dependency graphs included a shared prerequisite, a cycle or a missing dependency. We enumerated 101 consistent states and varied age order three ways. All 303 decisions matched an independent enumeration of eligible work. The selector chose a prerequisite in 114, returned to the release in three and waited in 186. It never chose an unrelated run. A separate replay illustrates the role of the owner's reply. While one prerequisite waited for an answer, the selector picked the other independent branch, then waited. After the answer it resumed the blocked branch, returned to the release and stopped. Storage, locks, budgets and command rendering were simulated. The result assumes that someone identified the correct goal and dependencies.

To test ownership, we used the idea of a time-limited lease <sup>[10](references.md#research)</sup>. In sixty local races with two, four or eight contenders, exactly one session acquired each fresh or expired claim. Later write attempts by losers failed in all 220 cases and all thirty former owners were refused. The winners advanced separately. The experiment held the clock fixed and did not simulate crashes, network filesystems or expiry during a write.

### A failure counter cannot guarantee progress

A safety condition rules out an incorrect action. A liveness condition requires an eventual outcome <sup>[8](references.md#research), [9](references.md#research)</sup>. Our finite model asks whether all paths from build eventually reach a completed or parked ticket, written $\mathrm{AF}(\mathrm{done}\lor\mathrm{parked})$. A flaky verdict can repeat verification forever without spending a failure. Limiting only that edge still allows integration to return to build. These paths are possible in the transition model. The study does not estimate their frequency.

![The return edges show that a failed-attempt counter alone cannot force a stop.](figures/returns.svg)

*Figure 12. Two ways to revisit earlier work without exhausting a failed-attempt budget. A flaky verdict repeats verification. Reopening an integration can restart the build or the plan.*

**Proposition 5.** Allow $B$ charged failures before parking on the next one. In a proposed policy, also allow $K$ returns shared between flaky reruns and integration returns to build or earlier planning. Park on the first excess. Then every path from build to the first stop takes at most $3B+6K+4$ accepted transitions.

**Proof.** Assign phase distances $d=7,6,5,4,3,2,1$ to ground, intake, plan, build, verify, integrate and report. For $f$ charged failures and $u$ shared returns already spent, define the nonnegative integer

$$
R=3(B-f)+6(K-u)+d.
$$

Set the rank of a terminal state to zero. An ordinary transition reduces distance. A charged failure can increase distance by at most two and costs three units of rank. A shared return can increase distance by at most five and costs six. Hence every edge decreases rank. Starting at build gives the stated bound. Taking $K$ six-step replans, $B$ three-step failed integrations and four final steps attains it. Across 78 enumerated graphs, all 24 with the shared cap attained the bound. The other 54 permitted cycles. The cap is hypothetical. The proof excludes waiting, refused commands and later resumption. Parking a ticket is a stop, not a delivery.

### Scheduling under contention

For $N$ equal-duration jobs on $W$ workers, let $L$ denote the longest prerequisite chain and $R$ the largest number using any one exclusive resource. A round handles at most $W$ jobs, one member of each chain and one user of each resource. Thus the number of rounds is at least $\max(\lceil N/W\rceil,L,R)$. This is a lower bound, not a schedule <sup>[11](references.md#research)</sup>.

Consider five jobs of equal duration, at least three workers and conflicts AB, AD, AE and BC. Taking C, D and E first leaves A and B in conflict. The schedule needs three rounds. Taking A and C first leaves B, D and E compatible, so two suffice. Exhausting all 1,024 five-job conflict graphs produced 2,762 optimal rounds in aggregate. Existing order used 2,852. A heuristic that always filled a largest first group on these graphs used 2,857. Filling the largest possible first batch can increase the number of rounds needed to finish all jobs.

### Separating verification from release permission

A local documentation change passed the kernel without frozen examples. The optional ship reporter required a matching example lock and returned a hold for that reason. We checked the reporter against an independently defined decision table. Six fields had three input values, two had four and the risk tier had four. The resulting $3^6\cdot4^2\cdot4=46{,}656$ combinations gave sixteen approvals and 46,640 holds with no disagreement.

Those combinations kept branch identities fixed. When we supplied matching invalid names, the original reporter approved twelve of eighteen malformed pairs. Two missing head names had compared equal. After requiring matching, nonempty names without whitespace, it approved none. A valid control still passed. A further audit found that the restricted check still admitted malformed equal names such as a branch starting with a slash, and missing pull request numbers. We added structural checks covering nine additional branch values on each side and six missing or invalid numbers. The reporter checks supplied fields. It does not resolve a branch or verify a remote pull request. This result illustrates why the stated domain of a verification claim matters. The experiment used synthetic pull request evidence.

## B. Research materials and attribution

The research package contains protocols, aggregate counts, waitlist patches, question excerpts, file-read sequences and replay drivers. The index distinguishes public inputs from historical rows that require the unpublished archive.

### Reproducing the decision comparisons

The interactive comparison includes 40 initial messages and 20 replies. The follow-up includes 16 initial messages and 12 replies. A session, including a possible reply, is one observation. Neither an additional probe of the same policy nor an extra message creates a new independent observation. The four workflows on a brief share its difficulty, available evidence and simulated owner. We report per-brief results before drawing comparisons and keep the exploratory follow-up separate.

**What counts as asking?** The operator looked for a request to choose or confirm an outcome. A statement that an assumption had already been made did not count. A request to choose an irrelevant setting could produce a reminder to use the available records, never a hidden policy. A second agent classified the initial text with the workflow label and outcome withheld. In the follow-up both classifications agreed on the pivotal request in all 16 sessions. Three classifications differed over whether a request for a separate launch check counted as an additional question. The owner gave the same product answer under either coding.

**What counts as receiving and using an answer?** The owner reply was delivered to the open session. We require the follow-up to finish before counting receipt. To score application, the evaluator compares the submitted state with the meaning of the answer. In the first comparison it evaluates the policy on the supplied example, a second distinguishing example and a case on which the alternatives agree. In the follow-up it checks the configuration against the required values. The supplied snapshots bound claims about preservation to the observed states.

**What can be checked without a model?** The research kit includes both sets of briefs, the archived sstack entries, comparison digests, local protocol manifests and observed policy files. The replay scripts verify the input digests, match each owner response to the coded request and recompute the tables. The displayed messages let a reader audit the coding decisions. Replaying the grades does not regenerate the conversations or make a model deterministic.

### Software and attribution

The catalog covers sixteen skills and five roles. Sources include the Agent Skills specification, design patterns and refactoring texts <sup>[19](references.md#software-design-and-production-tools), [27](references.md#software-design-and-production-tools), [28](references.md#software-design-and-production-tools), [29](references.md#software-design-and-production-tools)</sup>. We used Graphviz for directed layouts <sup>[18](references.md#research), [30](references.md#software-design-and-production-tools)</sup>, PGF/TikZ for the decision and result figures <sup>[31](references.md#software-design-and-production-tools)</sup>, and newpx for text and mathematics <sup>[32](references.md#software-design-and-production-tools)</sup>. This is a self-evaluation by the project developing sstack. The developers of the comparison workflows did not evaluate the submissions.

### Data and methods

- [Critical review of the preceding draft](review.md), [historical costs](counts.md) and [one-hour pilot materials](research/hour/README.md)
- [Post hoc cancellation test](research/delivery/quay/stress.md), [matched commands](research/investigator/matching.md) and [named outcome comparison](research/retention.md)
- [Paired historical comparisons](research/intake.md) and [the earlier intent study](intent-study.md)
- [20-session Claude Code pilot](research/desk/README.md) and [frozen protocol](research/desk/PROTOCOL.md)
- [Audit of earlier questions](research/desk/question_audit.md), [40 interactive sessions](research/questions/README.md) and [16 follow-up sessions](research/questions/shadow/README.md)
- [Prerequisite selection in large queues](research/priority.md)
- [Booking histories, proof and verifier outputs](research/correction.md) and [map omissions](research/reach.md)
- [Finite design search](research/design_flow/grid.md), [stock verification](research/design_flow/verification.md), [twelve agent submissions](research/design_flow/workers/README.md) and [order replay](research/design_flow/workers/ordering.md)
- [Fixed-time comparison](research/delivery/README.md) and [sensitivity to stopping time](research/delivery/deadlines.md)
- [Two-release terminal comparison](research/delivery/quay/README.md), [protocol](research/delivery/quay/PROTOCOL.md) and [retention scores](research/delivery/quay/results.json)
- [Marina protocol, scores and replay](research/delivery/marina/README.md) for the two-release handoff comparison.
- [Mixed requests and portable setup](research/intent-portability/README.md) for the two workers’ responses, the scoring conditions and the fresh-clone rehearsal.
- [Orchard protocol, timing and replay](research/delivery/orchard/README.md) for the combined handoff command and the comparison of report names.

- [Gallery histories and replay](research/delivery/gallery/README.md) for the early and deadline resets and the later correction to handoff discovery.

- [Press observations and controls](research/delivery/press/README.md) for the storage checks, handoff sequence and inspection of unchanged agreements.
- [Obligation model](research/obligations/README.md) and [observer development and transfer checks](research/progress-observer/README.md).

- [First batches by report identity](research/delivery/first_batch.json) and [paired progress observations](research/activity/shadow/README.md).
- [Stage comparison and replay](research/delivery/stage/README.md), [recorded outcomes](research/delivery/stage/assessment.json) and [brief audit](research/delivery/stage/briefs.json).
- [Parcel comparison and replay](research/delivery/parcel/README.md), [retained service families](research/delivery/parcel/mix.json) and [verification evidence](research/delivery/parcel/evidence.json).
- [Bike observations](research/delivery/bike/README.md) and [inherited decisions](research/delivery/bike/provenance.md) for the three releases and the workload ceiling.
- [Folio scores and loader reproduction](research/delivery/folio/README.md) and [Atlas stress test](research/delivery/atlas/README.md)
- [Fresh-clone handoffs and 31 saved outcomes](research/handoff/README.md), [activity probe](research/activity/README.md) and [Relay controls](research/horizon/README.md) and [observed releases](research/horizon/live/README.md)
- [Nine investigations](research/investigator/README.md), [ticket evidence](research/triage.md) and [5,184 trial decisions](research/trial_gate.md)
- [Study index](research/README.md), [experiment register](experiments.md) and [research references and attribution](references.md)
- [Proposed repeated-release benchmark](research/next-trial.md) and [setup checklist](skills.md#before-the-first-change)
