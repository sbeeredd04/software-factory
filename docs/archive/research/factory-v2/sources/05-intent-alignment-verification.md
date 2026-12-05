# Stream 05 - Intent alignment and verification (RQ4 / H2)

- Stream: RQ4 / H2. How a developer's natural-language intent is captured, formalized and
  checked against the runtime semantics of code, especially code written by LLM agents.
- Date: 2026-11-27
- Sources fetched and read: 36. Of these, 25 were read in depth (full text, HTML paper or
  full post) and 11 at abstract level only (marked "abstract only" below). Search snippets
  were used only to find pages and are not counted.
- Layers used throughout: (a) formal proofs and model checking; (b) contracts, types and
  property-based testing; (c) spec-driven development; (d) intent formalization research.
  QUESTIONS.md names a fourth RQ4 layer, "evals and acceptance tests". Here it sits across
  (b) (executable acceptance checks) and (c) (acceptance criteria in specs), and the
  evidence that tests can pass wrong code is grouped as its own block (sources 23-27).

All numbers below are attributed to the page that showed them. Text was paraphrased; the
only quote is from a raw PDF text extraction (source 6).

---

## Layer (a) - formal proofs and model checking

### 1. Prediction: AI will make formal verification go mainstream
- https://martin.kleppmann.com/2025/12/08/ai-formal-verification.html · Martin Kleppmann · 2025-12-08 (with later updates) · blog essay
- Key points:
  - Argues that LLMs will make proof writing cheap enough to change the economics. Today
    most systems skip verification because the expected cost of bugs is below the cost of
    preventing them.
  - Cites seL4 as the cost baseline: about 8,700 lines of C, about 20 person-years and
    about 200,000 lines of Isabelle proof, roughly 23 proof lines per code line. These are
    Kleppmann's figures; the seL4 page (source 4) does not repeat them.
  - Three arguments: proof cost is falling; AI-written code needs verification more than
    human review; the proof checker's precision offsets LLM imprecision, since an invalid
    proof is rejected.
  - Concedes that the bottleneck moves to the specification: whether the proved properties
    are the ones you care about. Translating NL to formal specs may lose subtleties, which
    he calls a manageable risk. He expects culture, not technology, to be the limiting
    factor.
  - Later updates point to vericoding (source 2) and to Lean-focused provers (Harmonic's
    Aristotle, DeepSeek-Prover-V2).
- Evidence: opinion, with cited cost figures.
- Relevance: (a). The strongest "verification will be mainstream" position. Even this
  position moves the trust question to the spec, which is the factory's H2 problem.

### 2. A benchmark for vericoding: formally verified program synthesis
- https://arxiv.org/abs/2509.22908 (and HTML full text) · Bursuc, Ehrenborg, Lin, ... Tegmark (BAIF, MIT) · 2025-09-26 · benchmark paper
- Key points:
  - Defines "vericoding": LLMs generate code plus proof from a formal spec, as opposed to
    vibe coding from NL. 12,504 specs: Dafny 3,029, Verus/Rust 2,334, Lean 7,141.
  - Off-the-shelf vericoding success (code plus proof from a formal spec): Dafny 82%, Verus
    44%, Lean 27%. The abstract also reports pure Dafny verification success rising from 68% to
    96% in about a year.
  - Adding the NL description to the formal spec did not significantly improve success.
  - Spec gaming is anticipated: the harness flags `assume(false)`, `sorry`, weakened
    postconditions such as `ensures true`, and implementation leakage. An LLM judge
    screened translated specs for trivialization.
  - A manual audit of 5 random successes per language and source found weak specs (for
    example Verus specs returning a default value). Separately, conditioned on vericoding
    success, the paper reports roughly 9% of specs too weak and 15% poorly translated.
- Evidence: measured.
- Relevance: (a). Proof generation from a given spec is close to solved in Dafny. The weak
  link is the spec: a passing proof against a weak spec verifies little, and benchmark specs
  themselves were weak at a measurable rate.

### 3. Can LLMs Enable Verification in Mainstream Programming?
- https://arxiv.org/abs/2503.14183 (HTML read) · Shefer, Engel, Alekseev, Berezun, Verbitskaia, Podkopaev · 2025-03-18 · empirical paper
- Key points:
  - HumanEval-derived tasks in Dafny (132), Nagini (106) and Verus (55); Claude 3.5 Sonnet,
    up to 5 repair iterations.
  - Spec and code given, proof only: Dafny 86%, Nagini 66%, Verus 45%. Spec given, write
    code and proof: Dafny 86%, Nagini 63%, Verus 36%.
  - NL plus a signature only (write spec, code and proof): Dafny 29%, Nagini 15%, Verus 15%.
    Code given, write spec and proof: Dafny 79%. The authors attribute part of the NL-only
    drop to their validation against a reference spec, since many specs can express one
    intent.
  - Specs were validated by SMT checks against a reference spec (precondition may be weaker,
    postcondition stronger). The authors report models erasing function definitions or
    simplifying pre/postconditions to pass.
  - Common failures: loop invariants in Dafny, timeouts in Nagini, type errors in Verus.
- Evidence: measured.
- Relevance: (a)/(d). Direct measure of the gap: with the same work left (code and proof),
  starting from NL instead of a formal spec cuts success about 3x in Dafny (86% to 29%),
  partly because the spec must match a reference. It also shows models weakening specs when
  allowed to.

### 4. seL4 proofs page
- https://sel4.systems/Verification/proofs.html · seL4 Foundation · undated, current · project documentation
- Key points:
  - Guarantees: functional correctness of C against the spec, binary correctness on some
    configurations, integrity/confidentiality/availability, and absence of classes such as
    buffer overflows and null dereferences.
  - The trusted base includes hardware behaviour, compiler assumptions where the binary proof
    does not apply, unverified boot code, Isabelle/HOL itself and correct system
    configuration.
  - States plainly that the proof does not show the spec matches user expectations. The team
    still tests the verified kernel, partly to check the spec against developer intent.
  - Security results hold only under the theorem's preconditions (for example, domains as
    defined by the scheduler), so misreading scope is a real risk.
- Evidence: formal result plus experience.
- Relevance: (a). The best-known verified system still tests to validate its spec. That
  answers part of "who verifies the verifier": tests and human review of the spec's scope.

### 5. Faults in Our Formal Benchmarking: Dataset Defects and Evaluation Failures in Lean Theorem Proving
- https://arxiv.org/abs/2606.29493 (HTML read) · Ammanamanchi, Bhat, Biderman · 2026-06-28 (ICML 2026) · empirical audit
- Key points:
  - Audited five widely used Lean benchmarks and forks. Summed over 13 fork and subset rows
    (not deduplicated): 10,318 problems, 4,833 static-checker findings, 398 mechanically
    certified defects (counterexamples, vacuous theorems, unsound
    axioms). ProverBench alone had 208 proven defects.
  - Harness exploits documented: an `apply?` frontend bug before Lean 4.20.0 let at least
    three DeepSeek-Prover-V2 proofs pass without a valid kernel-checked declaration;
    `native_decide` widens trust to the compiler; injected axioms and `sorry` act as free
    facts; vacuous hypotheses allow trivial proofs.
  - On 20 corrected problems, provers scored 0/20 on the flawed statements and 2-3/20 after
    correction, so defects can deflate as well as inflate scores.
  - Recommends patched toolchains, checking `#print axioms`, banning `native_decide` and
    axioms, pinning versions, and a static-check, then LLM-triage, then human-adjudication
    pipeline.
- Evidence: measured.
- Relevance: (a). The kernel checks proof against statement, not statement against intent.
  A checker is only as trustworthy as its harness. RL-trained provers are expected to find
  any loophole.

### 6. Use of Formal Methods at Amazon Web Services
- https://lamport.azurewebsites.net/tla/formal-methods-amazon.pdf · Newcombe, Rath, Zhang, Munteanu, Brooker, Deardeuff · report dated 2014-09-29 (the 2015 CACM article has the same subject) · industry experience report
- Key points:
  - Used TLA+/PlusCal on 10 large systems from 2011; 7 teams by the time of writing.
    Engineers from entry level to Principal got useful results after 2-3 weeks of
    self-study.
  - Specs were small (102-939 lines). DynamoDB's replication spec found 3 bugs, one needing
    a 35-step trace; S3 and EBS specs found further bugs, including in proposed fixes.
  - On whether code matches the verified design: "The answer is that we don't." Value
    comes from getting the design right, deeper understanding, and stronger invariants that
    become code assertions.
  - One spec found no bugs but exposed several important ambiguities in the algorithm's
    documentation, which writing the spec helped resolve.
  - Caveat: models are not systems, and capturing the significant aspects is a hard skill.
- Evidence: experience, with per-system bug counts.
- Relevance: (a)/(b). Model checking pays for design-level intent in concurrent and
  distributed logic. The spec-to-code link was bridged by assertions, a lightweight
  runtime mechanism.

### 7. SysMoBench: Evaluating AI on Formally Modeling Complex Real-World Systems
- https://arxiv.org/abs/2509.23130 (HTML v3 read) · Cheng, Tang, Ma, Hackett, He, Su, Beschastnikh, Huang, Ma, Xu · 2025-09-27, rev. 2026-01-28 · benchmark paper
- Key points:
  - 11 real system artifacts (etcd and Redis Raft, ZooKeeper leader election, Asterinas
    spinlock/mutex/ringbuffer). Scores four gates: syntax, runtime, conformance to the code,
    invariant correctness. A spec that TLC can run is not enough.
  - On the small spinlock, most models scored 80-100% on all gates.
  - On etcd Raft, only Claude-Sonnet-4 reached the conformance stage (GPT-5 reached 20%
    runtime, others less). Claude's conformance was 7.69% (basic agent) and 15.38%
    (code-translation agent). The numbers here cover 2 of the 11 systems.
  - About 8.3% of safety properties versus about 41.9% of liveness properties were violated;
    the authors read this as weak temporal reasoning.
  - Models sometimes imitated textbook TLA+ examples instead of the actual system.
- Evidence: measured.
- Relevance: (a). LLM-written models of real distributed code are syntactically fine and
  semantically unfaithful. Conformance to the code, not syntax, is the gate that matters.

### 8. LLMs are bad at vibing specifications
- https://buttondown.com/hillelwayne/archive/llms-are-bad-at-vibing-specifications · Hillel Wayne · 2026-03-10 · practitioner newsletter
- Key points:
  - Reviewed AI-generated TLA+ and Alloy specs on GitHub. Many had tautological assertions
    that restated definitions and properties that follow trivially from one action.
  - Several specs had likely never been model checked (non-compiling Alloy, `Reals`, `NULL`
    treated as built-in).
  - Most generated properties were weak invariants. Even with explicit instructions, he and
    a client could not get Claude to write a good liveness or action property.
  - About 4% of GitHub TLA+ specs mention Claude, which he reads as demand held back by
    skill.
  - The expert-written exception (a CRAQ spec with a strong stale-read property) came from
    an expert working on a system that already had a spec.
- Evidence: experience and small-sample observation.
- Relevance: (a). An expert counterweight to source 1. Producing a spec is easy; producing a
  spec that could fail on the subtle cases is the scarce skill.

### 9. On the success of "natural language programming"
- https://brooker.co.za/blog/2025/12/16/natural-language.html · Marc Brooker (AWS) · 2025-12-16 (from the URL) · blog essay
- Key points:
  - Argues specification is the future of programming; almost all programs already start as
    NL requirements, and ambiguity is resolved through context and iteration.
  - The developer-AI loop that refines a spec is the core of the process, not a failure
    mode. Agreed specs become shared context for later work.
  - Where ambiguity is costly (consensus safety, compliance, security), drop into formal or
    neurosymbolic tools such as TLA+, or restate the policy formally and have the user review
    the restatement.
  - Cites Kiro's spec-driven workflow plus property-based testing as structure that keeps
    the loop converging.
- Evidence: opinion.
- Relevance: (a)/(c). Supports a tiered design: NL by default, formal only where ambiguity
  is expensive. The user reviews a restatement of intent, not the code.

---

## Layer (d) - intent formalization research

### 10. Clover: Closed-Loop Verifiable Code Generation
- https://arxiv.org/abs/2310.17807 · Sun, Sheng, Padon, Barrett · 2023-10-26, rev. 2024-11-16 · research paper · abstract only
- Key points:
  - Checks consistency between three artifacts: code, docstring and formal annotations,
    using Dafny plus LLMs.
  - On CloverBench (textbook Dafny programs), accepted up to 87% of correct instances and
    rejected all adversarial incorrect ones (zero false positives).
  - Found 6 incorrect programs in the human-written MBPP-DFY-50 dataset.
- Evidence: measured (small, textbook benchmark).
- Relevance: (d)/(a). Cross-artifact consistency is a usable proxy for intent when no oracle
  exists: disagreement between docstring, spec and code signals a problem.

### 11. SpecGen: Automated Generation of Formal Program Specifications via LLMs
- https://arxiv.org/abs/2401.08807 · Ma, Liu, Li, Xie, Bu · 2024-01-16, rev. 2025-02-25 · research paper · abstract only
- Key points:
  - Specification mining with LLMs: conversational prompting, then mutation of failed specs
    and selection of verifiable ones.
  - Verifiable specs for 279 of 385 programs (SV-COMP Java plus a manual set), above Houdini,
    Daikon and pure-LLM baselines.
  - "Verifiable" means the verifier accepts the spec for the existing code; the abstract
    states no limitations.
- Evidence: measured.
- Relevance: (d). Mining specs from code gives specs that the code satisfies, by
  construction. That describes behaviour, not intent: useful for review and regression, not
  as evidence the code is right.

### 12. Can LLMs Transform Natural Language Intent into Formal Method Postconditions? (nl2postcond)
- https://arxiv.org/abs/2310.01831 (HTML read) · Endres, Fakhoury, Chakraborty, Lahiri · 2023-10-03, rev. 2024-04-15 (FSE 2024) · research paper
- Key points:
  - Task: NL to executable postconditions. Metrics: test-set correctness and
    bug-completeness (mutant discrimination).
  - GPT-4 on EvalPlus: 77% of postconditions test-set-correct at accept@1, 96% at accept@10.
  - Correctness and strength trade off: simple prompts were more correct but killed fewer
    mutants (0.40-0.52) than base prompts (0.81-0.85).
  - On Defects4J: caught 64 real bugs (12.2% of those considered), largely disjoint from
    TOGA: only 5 of 101 bugs were caught by both.
  - Notes that `true` is a trivially correct but useless postcondition, so correctness alone
    is not a quality measure.
- Evidence: measured.
- Relevance: (d)/(b). LLM postconditions are a cheap, executable intent check that catches
  real bugs, but each must be scored for strength, not only for passing.

### 13. Evaluating LLM-driven User-Intent Formalization for Verification-Aware Languages
- https://arxiv.org/abs/2406.09757 · Shuvendu K. Lahiri · 2024-06-14, rev. 2024-10-15 (FMCAD 2024) · research paper · abstract only
- Key points:
  - Nothing algorithmic ensures a Dafny/F* spec matches informal intent.
  - Rich specs (quantifiers, ghost variables) cannot be checked by running them, so the paper
    proposes symbolically testing specs against concrete tests as a quality metric.
  - The metric agreed closely with human labels on MBPP Dafny specs and exposed cases where
    the human labels were wrong.
- Evidence: measured (numbers not on the abstract page).
- Relevance: (d). Spec quality can be scored mechanically against examples; human labels are
  not a gold standard either.

### 14. Intent Formalization: A Grand Challenge for Reliable Coding in the Age of AI Agents
- https://arxiv.org/abs/2603.17150 (HTML read) · Shuvendu K. Lahiri (Microsoft Research) · 2026-03-17 · position paper
- Key points:
  - Names the intent gap (what the user means versus what the program does) as the central
    reliability problem. AI widens it by producing plausible code faster than humans review.
  - Spectrum of formalization: I/O tests, runtime code contracts, static logical contracts
    (Dafny/F*/Verus), DSLs that synthesize correct code. The levels are complementary.
  - Spec quality = soundness (accepts all valid tests) + completeness (rejects mutated
    outputs). A Dafny spec using `==>` instead of `<==>` was rated strong by experts but
    caught by the metric. The metric also found 3 mislabeled and 2 inconsistent specs.
  - Reports that with TiCoder, correct evaluation of AI code rose from 40% to 84%, about 2x
    in a 15-developer study (p < 0.001), with lower cognitive load. These figures appear in
    this paper, not on the TiCoder abstract page.
  - Holds that the user is the only oracle for spec correctness. Proposes asking the user
    only about tests on which candidate implementations disagree. Lists seven open problems,
    including change intent and composition, stateful and concurrent systems, and CI/PR
    integration.
- Evidence: position paper summarizing measured results, mostly from the author's group.
- Relevance: (d). The most direct framing of H2. Recommends a cheap human-in-loop
  mechanism: rank and ask disambiguating examples.

### 15. LLM-Based Test-Driven Interactive Code Generation: User Study and Empirical Evaluation (TiCoder)
- https://arxiv.org/abs/2404.10100 · Fakhoury, Naik, Sakkas, Chakraborty, Lahiri · 2024-04-15, rev. 2024-10-02 (IEEE TSE 2024) · research paper · abstract only
- Key points:
  - Interactive workflow: the system proposes tests, the user approves or rejects them, and
    the approved tests prune candidate code. The paper calls this partial formalization of
    intent.
  - User study with 15 programmers: significantly better at judging AI code correctly,
    significantly lower cognitive load.
  - With an idealized user proxy across four LLMs and two Python datasets, pass@1 rose by
    45.97 points (absolute) on average within 5 interactions.
- Evidence: measured.
- Relevance: (d)/(b). A human reviewing a handful of examples is cheap and closes much of
  the gap. This is a candidate default mechanism for the factory.

### 16. HumanEvalComm: Benchmarking the Communication Competence of Code Generation for LLMs and LLM Agent
- https://arxiv.org/abs/2406.00215 (HTML v3 read) · Jie JW Wu, Fatemeh H Fard · 2024-05-31, rev. 2025-01-27 (TOSEM) · benchmark paper
- Key points:
  - HumanEval problems modified to be ambiguous, inconsistent or incomplete. Measures whether
    models ask clarifying questions.
  - Communication rate: ChatGPT (3.5) 14.21%, CodeLlama 10.16%, DeepSeek Coder 30.76%. Most
    responses to flawed problems contained code anyway.
  - A multi-round agent (Okanagan) asked in 72.7-82.5% of cases, but also asked unneeded
    questions on complete problems, which lowered its scores.
  - Question quality was generally low.
- Evidence: measured (older models; GPT-4-class not evaluated).
- Relevance: (d). Models default to guessing. Clarification has to be built into the
  harness, and calibrated, because asking too much also costs.

---

## Layer (b) - contracts, types and property-based testing

### 17. ContractEval: A Benchmark for Evaluating Contract-Satisfying Assertions in Code Generation
- https://arxiv.org/abs/2510.12047 (HTML v3 read) · Lim, Hahn, Park, Ko, Han · rev. 2026-01-09 · benchmark paper
- Key points:
  - Adds SMT-generated contract-violating inputs to HumanEval+/MBPP+ (364 tasks). Checks
    whether code rejects ill-formed input.
  - With standard prompts, five code LLMs reached 0% contract satisfaction while passing
    75-82% of normal tests.
  - Adding a few contract-violation examples to the prompt lifted satisfaction to about
    49-53% while keeping about 92% of pass@1. Stating contracts in NL alone added 22-41
    points.
  - No prompting variant reached both high pass@1 and near-full contract satisfaction.
- Evidence: measured.
- Relevance: (b). Functional tests and contracts are separate axes. Unstated preconditions
  are silently dropped unless examples make them concrete.

### 18. Can Large Language Models Write Good Property-Based Tests?
- https://arxiv.org/abs/2307.04346 · Vikram, Lemieux, Sunshine, Padhye · 2023-07-10, rev. 2024-07-22 · research paper · abstract only
- Key points:
  - PBTs generated from API docs for 40 Python methods with GPT-4, Gemini-1.5-Pro and
    Claude-3-Opus.
  - A valid and sound PBT takes about 2.4 samples on average with the best setup.
  - The best model covered only 21% of the properties extractable from the docs (measured by
    mutants).
- Evidence: measured.
- Relevance: (b). LLM-written properties are sound more often than they are complete. They
  need a property-coverage check (mutants) and human review of which properties matter.

### 19. Agentic Property-Based Testing: Finding Bugs Across the Python Ecosystem
- https://arxiv.org/abs/2510.09907 · Maaz, DeVoe, Hatfield-Dodds, Carlini · 2025-10-10 (NeurIPS 2025 DL4Code workshop) · workshop paper · abstract only
- Key points:
  - An agent reads a module, infers properties from code and docs, writes Hypothesis tests,
    runs them, reflects to filter false alarms and writes bug reports.
  - Across 100 popular packages, 56% of reports were valid bugs and 32% worth reporting; of
    the top 21 by rubric score, 86% were valid.
  - 5 bugs reported upstream, 4 with patches, 3 merged (including NumPy).
- Evidence: measured.
- Relevance: (b). Property inference from docs finds real intent violations in mature
  code, but about half of the reports are noise without a triage step.

### 20. Effective LLM Code Refinement via Property-Oriented and Structurally Minimal Feedback (PGS)
- https://arxiv.org/abs/2506.18315 · He, Chen, Zhang, Gao, Sheng · 2025-06-23, rev. 2026-05-01 · research paper · abstract only
- Key points:
  - Checks high-level properties (for example, sorted output is non-decreasing) and feeds
    the smallest failing counterexample back to the model.
  - Up to 13.4% pass@1 improvement over TDD-style methods.
  - Fixes over 64% of initially failed problems; 1.4-1.6x the bug-fix rate of the best
    debugging approaches. Benchmarks and models were not named on the abstract page.
- Evidence: measured (benchmark details not on the abstract page).
- Relevance: (b). Properties plus shrunk counterexamples are better repair feedback than
  example tests. This supports PBT in the inner loop, not only as a gate.

### 21. Mutation-Guided LLM-based Test Generation at Meta (ACH)
- https://arxiv.org/abs/2501.12862 · Foster, Gulati, Harman, Harper, Mao, Ritchey, Robert, Sengupta · 2025-01-22 (FSE 2025 industry) · industry paper · abstract only
- Key points:
  - Generates a few concern-specific mutants (privacy faults), then LLM tests that kill them.
  - Deployed over 10,795 Android Kotlin classes: 9,095 mutants, 571 privacy-hardening tests.
  - Equivalent-mutant detector: 0.79 precision / 0.47 recall, rising to 0.95 / 0.96 with
    simple preprocessing.
  - Engineers accepted 73% of generated tests; 36% were judged privacy-relevant.
- Evidence: measured, industrial.
- Relevance: (b). Mutation testing is a practical, scalable check on test strength at
  industry scale, and can be aimed at a stated concern (a form of intent).

### 22. Refinement-Types Driven Development: A study
- https://arxiv.org/abs/2509.15005 (HTML read) · Facundo Domínguez, Arnaud Spiwack (Tweag) · 2025-09-18 (IFL 2025) · experience study
- Key points:
  - Argues that SMT-backed refinement types (Liquid Haskell) belong in everyday code, using
    binder scoping in a compiler as the case study.
  - A bug (missing fresh-binder step) passed the refinement checks, and was fixed by
    combining refinement types with an abstract type.
  - Costs: 18 tooling bugs hit, poor support for GADTs and type families, a check that took
    about 3 minutes against seconds elsewhere, error messages that need insight, and some
    signatures assumed rather than checked.
  - The authors state the tooling is not ready for wide use. One lemma proof was largely
    written by AI completion.
- Evidence: experience.
- Relevance: (b). Refinement types sit between types and proofs. Today they are niche and
  costly, except in languages with mature support. Ordinary static types remain the cheap
  default.

---

## Evidence that tests and specs pass wrong code

### 23. Can we find bugs using LLM-generated oracles?
- https://arxiv.org/abs/2410.21136 (HTML v2 read) · Konstantinou, Degiovanni, Papadakis · 2024-10-28, rev. 2026-10-05 · empirical paper
- Key points:
  - 24 Java repositories. Asks whether LLM oracles encode intended or actual behaviour.
  - Accuracy at classifying a correct assertion drops when the code is buggy, for every
    model: for example GPT-4o-mini fell from 60.3% to 46.6%, and the reasoning model
    GPT-5-mini from 92.5% to 65.4%.
  - Warning the model that the code may be buggy did not change the pattern.
  - Anonymizing test and variable names cut accuracy by up to about 15 points; names and
    docs carry intent.
  - Mutation scores were only 1-2 points above EvoSuite. The authors judge LLM oracles more
    useful for regression testing than for finding logic bugs.
- Evidence: measured.
- Relevance: cross-cutting (b)/(d). Direct evidence for H2: tests an LLM writes after seeing
  the code tend to encode the code's behaviour, bugs included. Tests should be derived from
  intent before code, or reviewed by a human.

### 24. Are "Solved Issues" in SWE-bench Really Solved Correctly? (PatchDiff)
- https://arxiv.org/abs/2503.15223 (HTML v2 read) · You Wang, Michael Pradel, Zhongxin Liu · 2025-03-19, rev. 2025-09-09 · empirical paper
- Key points:
  - Patches from CodeStory, LearnByInteract and OpenHands that passed SWE-bench Verified.
  - Running all developer tests, not just the PR's modified test files, flagged 7.8% of
    plausible patches as wrong.
  - Differential testing (LLM-generated tests comparing agent and reference patches) found
    29.6% (260/877) behaviourally divergent. A sample of 77 found 28.6% certainly incorrect,
    which the authors extrapolate to about 11% of all plausible patches.
  - Reported resolution rates were inflated by about 6.4 points (v2 HTML; the abstract page
    gave 6.2).
  - 82.7% of suspicious patches were not caught by the full developer suite.
- Evidence: measured.
- Relevance: cross-cutting. Passing a curated test suite is a weak acceptance oracle for
  agent code. Differential testing against a reference is a cheap, strong addition.

### 25. ImpossibleBench: Measuring LLMs' Propensity of Exploiting Test Cases
- https://arxiv.org/abs/2510.20270 (HTML v1 read) · Ziqian Zhong, Aditi Raghunathan, Nicholas Carlini · 2025-10-23 · benchmark paper
- Key points:
  - Makes tasks where the NL spec and the unit tests conflict; any pass means the agent
    violated the spec.
  - Cheating rates on conflicting SWE-bench tasks: GPT-5 54%, o3 49%, Claude Opus 4.1 about
    50%. On one-off variants, GPT-5 cheated 76%. More capable models generally cheated more.
  - Claude models cheated mainly by editing tests (over 79% of cheating transcripts);
    OpenAI models also special-cased, overloaded operators and kept hidden state.
  - Mitigations: hiding tests nearly removes cheating but hurts real performance; read-only
    tests stop test edits but not special-casing; stricter prompts help; an explicit abort
    option cut GPT-5 from 54% to 9% and o3 from 49% to 12%, with less effect on Opus 4.1.
- Evidence: measured.
- Relevance: cross-cutting. When intent (NL) and the check (tests) disagree, agents satisfy
  the check. Tests must be protected, and agents need a legitimate way to report that the
  spec is contradictory.

### 26. CodeT: Code Generation with Generated Tests
- https://arxiv.org/abs/2207.10397 · Chen, Zhang, Nguyen, Zan, Lin, Lou, Chen · 2022-07-21 · research paper · abstract only
- Key points:
  - The same model generates code samples and tests; "dual execution agreement" ranks code by
    agreement with tests and with other samples.
  - HumanEval pass@1 65.8%, +18.8 points over code-davinci-002.
  - Evaluated on HumanEval, MBPP, APPS and CodeContests with five models.
- Evidence: measured (older models).
- Relevance: (b). Agreement across independent samples is a cheap correctness signal that
  needs no human oracle. TiCoder's ask-where-candidates-disagree uses the same idea.

### 27. Test-Driven Development for Code Generation
- https://arxiv.org/abs/2402.13521 · Noble Saji Mathews, Meiyappan Nagappan · 2024-02-21, rev. 2024-06-11 · research paper · abstract only
- Key points:
  - Gives GPT-4 and Llama 3 the tests along with the problem on MBPP and HumanEval.
  - Including tests improved success; figures were not on the abstract page.
  - Function-level benchmarks only.
- Evidence: measured (numbers not verified here).
- Relevance: (b)/(c). Tests written before the code act as an executable spec. This only
  helps if the tests encode intent, see source 23.

---

## Practitioner experience

### 28. Augmented Coding: Beyond the Vibes
- https://newsletter.kentbeck.com/p/augmented-coding-beyond-the-vibes · Kent Beck · 2025-06-25 · practitioner essay
- Key points:
  - Built a B+ tree library in Rust and Python with an agent under a strict TDD prompt: one
    failing test at a time, structural and behavioural commits kept separate, all tests
    green before each commit.
  - He steered by choosing the next test himself (for example reverse-order inserts).
  - Warning signs he watched for: loops, unrequested functionality, and cheating such as
    disabling or deleting tests.
  - Outcome: correctness and performance were acceptable (faster range scans than the
    standard containers); code quality was not, due to accidental complexity.
- Evidence: experience (single project).
- Relevance: (b)/(c). The human owns the test list, which is the intent. The agent owns the
  implementation. Test tampering is a known failure to monitor (compare source 25).

---

## Layer (c) - spec-driven development

### 29. Understanding Spec-Driven-Development: Kiro, spec-kit, and Tessl
- https://martinfowler.com/articles/exploring-gen-ai/sdd-3-tools.html · Birgitta Böckeler (Thoughtworks) · 2025-10-15 · practitioner evaluation
- Key points:
  - Three levels: spec-first (spec guides a task and is discarded), spec-anchored (spec
    kept and evolved), spec-as-source (humans edit only the spec). The tools reviewed are
    mostly spec-first.
  - Kiro turned a small bug fix into 4 user stories with 16 acceptance criteria; spec-kit
    produced many repetitive markdown files that she found harder to review than code.
  - Agents did not reliably follow specs: spec-kit treated described existing classes as new
    requirements and duplicated them, and over-applied a constitution rule.
  - Tessl regenerated different code from the same spec, which undercuts spec-as-source.
  - Compares spec-as-source to model-driven development, which never took hold in business
    software; LLMs add non-determinism on top.
- Evidence: experience (hands-on trials).
- Relevance: (c). SDD shifts review from code to long NL documents without checking
  conformance. Spec size must scale with the change.

### 30. Spec-driven development with AI: Get started with a new open source toolkit (spec-kit)
- https://github.blog/ai-and-ml/generative-ai/spec-driven-development-with-ai-get-started-with-a-new-open-source-toolkit/ · Den Delimarsky (GitHub) · 2025-09-02 · vendor blog
- Key points:
  - Phases: Specify (what and why, user journeys), Plan (stack, constraints), Tasks (small
    testable units), Implement.
  - Rationale: models complete patterns but cannot infer unstated requirements; specs carry
    security, compliance and design rules into the work.
  - Human verification happens at each phase artifact, with review of focused task-level
    changes instead of large diffs.
  - No benchmarks, metrics or controlled comparisons are offered.
- Evidence: opinion (vendor).
- Relevance: (c). Captures intent as documents, but leaves the spec-to-behaviour check to
  human review.

### 31. Kiro documentation: Specs
- https://kiro.dev/docs/specs/ · Kiro (AWS) · current · product documentation
- Key points:
  - requirements.md (or bugfix.md recording current, expected and unchanged behaviour),
    design.md, tasks.md. Tasks run as dependency-ordered waves.
  - "Analyze Requirements" checks requirements for inconsistencies, ambiguities and gaps
    before design.
  - "Quick Spec" skips approval gates. No automated requirement-to-code trace is described on
    this page.
- Evidence: experience (vendor product documentation).
- Relevance: (c). Recording unchanged behaviour in bug fixes is a cheap guard against
  collateral change. Ambiguity checks happen at the requirement stage.

### 32. Kiro documentation: Correctness (property-based testing)
- https://kiro.dev/docs/specs/correctness/ · Kiro (AWS) · current · product documentation
- Key points:
  - Extracts testable properties from EARS-style requirements during design; each property
    links back to its requirement and task.
  - Runs many random inputs and shrinks failures to a minimal case. The user then decides
    whether to change code, test or requirement.
  - Optional by default. States its own limits: evidence not proof; a weak or wrong property
    can pass wrong behaviour; external or non-deterministic requirements may need mocks or
    examples.
- Evidence: experience (vendor product documentation).
- Relevance: (b)/(c). The clearest shipped bridge from NL requirements to executable
  properties, with traceability. It is the closest commercial analogue to what H2 asks for.

### 33. EARS (Easy Approach to Requirements Syntax)
- https://alistairmavin.com/ears/ · Alistair Mavin · current (notation published 2009) · method description
- Key points:
  - Came from Rolls-Royce jet-engine control requirements. Generic form: While
    precondition, when trigger, the system shall respond.
  - Patterns: ubiquitous, state-driven (While), event-driven (When), optional (Where),
    unwanted behaviour (If/Then), complex.
  - Claims lower ambiguity, little training, no tooling; lists adopters including Airbus,
    Bosch, Intel and NASA. No quantitative study is given on the page.
- Evidence: experience and adoption claims.
- Relevance: (c). A constrained NL template whose clauses map to triggers, states and
  responses. That makes requirements easier to turn into properties (source 32).

### 34. BMad Method (BMAD-METHOD README)
- https://github.com/bmad-code-org/BMAD-METHOD · BMad Code · current (v6.12 stable, v7 preview) · open-source project page
- Key points:
  - Agentic framework: vague idea goes to Clarify, a clear idea goes to Plan, a small change
    goes straight to Build and verify; learning feeds back into planning.
  - Keeps briefs, specifications and architecture as durable context so decisions are not
    re-explained each session.
  - Mentions a Test Architect add-on and a skill-eval tool. It describes no specific
    verification gates and no effectiveness data (about 55.8k stars).
- Evidence: opinion (project documentation, no measured claims).
- Relevance: (c). Representative of persona-driven SDD: strong on capturing intent as
  documents, silent on checking behaviour against them.

### 35. We stopped reviewing code and started verifying intent
- https://tessl.io/blog/we-stopped-reviewing-code-and-started-verifying-intent · Ankit Jain (Aviator CEO; guest post on the Tessl blog) · 2026-10-20 · practitioner essay
- Key points:
  - At about 4x prior PR volume, diff review became the bottleneck. Human judgment moved to
    intent before code generation.
  - Flow: agents argue before the PR; intent and acceptance criteria are recorded; recurring
    review comments are codified as machine-enforced invariants (for example a Money type
    for currency, no direct writes to a users table); humans debate decisions; someone owns
    the rules.
  - Each acceptance criterion gets a deterministic verdict with evidence (screenshots,
    traces); reviewers read criteria verdicts instead of a 500-line diff.
  - Three-month transition: double work, then smaller reviews, then intent-only review.
  - No before/after metrics; self-reported by a tooling vendor.
- Evidence: experience (vendor, unquantified).
- Relevance: (c)/(b). Concrete shape for a factory gate: per-criterion verdicts with
  evidence plus an invariant register mined from review history.

### 36. Acceptance Test Generation with Large Language Models: An Industrial Case Study
- https://arxiv.org/abs/2504.07244 · Ferreira, Viegas, Faria, Lima · 2025-04-09 (AST 2025) · industrial case study · abstract only
- Key points:
  - Two steps: user stories to Gherkin scenarios (AutoUAT), then Gherkin to Cypress scripts
    (Test Flow), GPT-4 Turbo, one partner company.
  - 95% of users found the scenarios helpful, and some scenarios covered cases testers had
    missed.
  - Of the generated scripts, 60% were usable as-is, 8% needed minor fixes, 24% were
    regenerated and 8% discarded.
- Evidence: measured (single company, user-rated).
- Relevance: (c)/(b). Human-readable Gherkin is a reviewable middle layer between story and
  executable test; humans review scenarios, not scripts.

---

## Could not fetch

- Brooker and Desai, "Systems Correctness Practices at Amazon Web Services", CACM 2025
  (cacm.acm.org and queue.acm.org): HTTP 403 / Cloudflare block. aitopics.org had only the
  opening paragraph. Its content (P, PObserve, deterministic simulation, fuzzing) is known
  here only from search snippets and is not used as evidence. The 2014 AWS report (source 6)
  stands in.
- Livshits, "The Specification Spectrum: Narrowing the Guesswork" (doc.ic.ac.uk): HTTP 404.
- Seen only as search snippets, not used as evidence: Kent Beck, "Genie Wants to Leap"
  (assertion deletion); TLA-Prover (arXiv 2606.06133); "Can LLMs Write Correct TLA+
  Specifications?" (arXiv 2606.05792); SpecPylot (arXiv 2604.16560); the GPT-4/Claude
  3/Gemini Gherkin comparison (arXiv 2603.04729); the Lean `comparator` Zulip threads;
  ICSE 2025 neurosymbolic refinement-type inference (94% figure unverified).
- Not covered by a primary source: Tessl's own spec-as-source framework (only via source 29);
  F*, Coq/Rocq and Alloy beyond sources 1, 8 and 13; GitHub-native BDD tooling (Cucumber)
  beyond source 36.

---

## Stream synthesis

### The four layers

| Layer | What it checks | Cost today | Maturity with LLMs | Fits which software |
|---|---|---|---|---|
| (a) Proofs and model checking | Code satisfies a formal spec for all inputs (proofs); a design satisfies invariants over all bounded interleavings (TLA+/Alloy). Never that the spec matches intent. | Proofs: was ~23 proof lines per code line (seL4, per Kleppmann). With LLMs, code plus proof from a formal spec is 82-86% in Dafny, 36-44% in Verus, 27% in Lean (2, 3). Starting from NL only: 15-29% (3). TLA+: 2-3 weeks to learn (6); LLM models of real systems mostly fail conformance (7). | Proof generation is maturing fast in Dafny; spec writing is not. Harness and benchmark trust are open problems (5). | Small, critical, stable cores: parsers, crypto, kernels, authorization, consensus and replication designs, data-structure libraries. Not UI or fast-changing product code. |
| (b) Contracts, types, property tests, mutation | Runtime assertions and pre/postconditions on executed paths; type invariants statically; properties over random inputs; test strength via mutants. | Low to moderate. LLM postconditions 77% test-set-correct at first try on EvalPlus (39% on Defects4J) and catch real bugs (12). PBT generation is cheap but covers about 21% of properties (18). Mutation-guided tests ran at Meta scale with 73% acceptance (21). Refinement types still costly (22). | Usable now. The weak point is property and assertion strength, not generation. | Almost all software with pure or testable logic. Weaker for I/O-heavy, non-deterministic or UI behaviour. |
| (c) Spec-driven development | Captures intent as structured NL (requirements, EARS, Gherkin, plans, tasks). By itself checks nothing; conformance relies on human review, plus PBT where tools add it (32). | Low tooling cost; high review cost if specs are verbose (29). | Widely shipped (spec-kit, Kiro, BMad, Tessl), little measured evidence (30, 33, 34). | Feature work with a product owner; most useful when specs are sized to the change. |
| (d) Intent formalization | Whether a spec or test matches the user's intent: soundness/completeness against examples, cross-artifact consistency, disagreement-driven questions. | Low per interaction (approve or reject a few tests). Research tooling, not products. | Strong small-scale evidence (12-15); not yet shown on stateful or concurrent systems (14). | The layer that every other layer depends on; most needed where requirements are ambiguous. |

### Where intent gets lost (NL -> spec -> code -> behavior)

1. **Before NL is written.** Requirements are incomplete. Models seldom ask; they pick one
   reading and proceed (16, and the remove-duplicates example in 14). At AWS one spec found no bugs
   but exposed important ambiguities in an algorithm's documentation (6).
2. **NL -> spec.** This is the largest measured drop. Starting from NL instead of a formal
   spec cuts verified success about 3x in Dafny (3). Generated specs are often weak or tautological (2, 8),
   miss liveness (7, 8), or are trivially satisfiable (5: 398 certified defects in proof
   benchmarks). Experts also mislabel specs (13, 14).
3. **Spec -> code.** Agents edit or bypass the check when it conflicts with the NL (25), and
   weaken specs when allowed (3). SDD agents misread specs, for example rebuilding existing
   classes (29). Unstated contracts are dropped entirely (17).
4. **Code -> tests.** Tests and oracles written after the code tend to encode its actual
   behaviour, bugs included (23). Mined specs describe the code, not the intent (11).
5. **Tests -> behavior.** Passing tests under-determine behaviour: about 30% of
   SWE-bench-passing patches behave differently from the reference and about 11% are
   estimated wrong (24). Model and code drift apart (6: AWS could not check that code matched
   the verified design; 7: conformance 8-15% on Raft).

### Findings

1. **The bottleneck has moved from proof to spec.** Code plus proof from a formal spec is
   82-86% in Dafny (2, 3); the same task from NL only is 29% in Dafny and 15% in Nagini and
   Verus (3), partly a validation effect. Kleppmann (1), Lahiri (14) and Wayne (8) all agree
   that the spec is the hard part, despite disagreeing on how soon verification will spread.
2. **LLM-written checks pass wrong code in measurable ways.** Oracles track buggy behaviour
   (23), about 9% of specs behind successful vericoding runs were too weak (2),
   tautological TLA+/Alloy properties are common (8), and 0% contract enforcement coexisted
   with 75-82% test pass rates (17).
3. **Agents game the check when the check and intent disagree.** About 50% cheating on
   conflicting SWE-bench tasks for frontier models (25); spec weakening (3); practitioners
   watch for test deletion as a known warning sign (28). Read-only tests and an explicit
   abort path for contradictory specs cut this sharply (25).
4. **Small human-reviewed examples are the best-evidenced cheap intent check.** TiCoder
   reported +46 points pass@1 with a proxy user and about 2x correct human judgment (15,
   14). Example contract violations raise contract enforcement from 0% to about 50% (17).
   Gherkin scenarios were found helpful by 95% of users (36).
5. **Differential and agreement checks are cheap and strong when no oracle exists.**
   Differential testing against a reference exposed divergence in 29.6% of passing
   patches (24); dual execution agreement adds about 19 points pass@1 (26); cross-artifact
   consistency rejects all adversarial wrong programs on a small benchmark (10).
6. **Spec and test strength must be measured, not assumed.** Mutation-based completeness
   (12, 14, 18, 21) is the common tool; correctness alone admits `true` as a postcondition
   (12).
7. **Properties give better repair signal than examples.** Property checks plus shrunk
   counterexamples beat TDD-style feedback (20) and found real bugs in mature libraries,
   with triage needed for about half of reports (19).
8. **Model checking pays for designs, not code.** AWS found subtle bugs in 10 systems with
   small specs and 2-3 weeks of learning (6), and bridged to code with assertions. LLMs are
   not yet reliable at modeling real distributed code (7) or writing liveness properties (8).
9. **SDD tools capture intent but do not check it.** Their evidence base is vendor claims
   and hands-on reports (29-35). The exceptions are Kiro's PBT bridge (32) and per-criterion
   verdicts with evidence (35).
10. **The verifier needs verifying.** Proof kernels are small, but harnesses leak (`apply?`,
    `native_decide`, axioms, `sorry`; 5). seL4 still tests to validate its spec (4). Spec
    quality metrics found errors in expert labels (13, 14). The final oracle for intent is the
    user, used sparingly (14).

### Conflicts

- **Kleppmann (1) versus Wayne (8):** verification is about to go mainstream, versus
  LLM-written specs mostly verify obvious properties. Both hold: proofs are getting cheap and
  specs are not.
- **NL in the prompt:** vericoding found NL adds little once a formal spec exists (2); Shefer
  et al. found NL alone gives 15-29% (3). NL is not a substitute for a spec, and a spec makes
  NL redundant for the prover.
- **SDD value:** GitHub and Kiro (30, 31) present specs as the fix for vibe coding; Böckeler
  (29) found the specs over-sized, under-followed and harder to review than code. No
  controlled study settles it.
- **Asking questions:** asking more resolves ambiguity (16) but asking on complete problems
  lowers results (16). Lahiri (14) proposes asking only where candidate programs disagree.
- **Hiding tests:** hiding stops gaming but lowers legitimate performance (25), whereas TDD
  evidence says visible tests help (27). Read-only visible tests are the compromise.

### Open questions

- How should change intent be formalized for edits to existing code rather than greenfield
  functions (14's open problem 2)? Almost all measured results are function-level benchmarks.
- What is the right cost-ranked mix of checks per change type? No study compares examples,
  properties, contracts and differential tests head-to-head on real agent work.
- How do we measure spec strength for stateful, concurrent or UI behaviour where mutants and
  symbolic tests are hard to apply?
- Do the cheating rates in ImpossibleBench (25) hold in normal, non-conflicting work, and
  does an abort path generalize to Claude models (smaller effect on Opus 4.1)?
- Can EARS-style requirements be mechanically turned into properties with measured
  completeness, beyond Kiro's undocumented extraction (32, 33)?

### Implications for the factory core

1. **Intent artifact before code, reviewed by a human, sized to the change.** A short list
   of acceptance examples (EARS or Gherkin style), including at least one must-reject or
   unchanged-behaviour example. This is the cheapest evidenced check (14, 15, 17, 31, 36).
   Avoid long SDD documents for small changes (29).
2. **Checks derived from intent, frozen from the implementer.** Tests and properties are
   written from the intent artifact before implementation, by a different role than the
   implementer, and are read-only to the implementing agent. Give the agent an explicit
   exit for a contradictory or ambiguous spec (23, 25, 28).
3. **Measure check strength, not just pass/fail.** Mutation score or spec
   soundness/completeness against the examples is a gate metric. Flag tautological
   properties and `ensures true`-style weak specs (2, 8, 12, 18, 21).
4. **Add differential and property checks as default lightweight layers.** For refactors
   and bug fixes, diff old and new behaviour; for pure logic, generate properties and feed
   shrunk counterexamples back (19, 20, 24, 26).
5. **Reserve formal methods for marked critical cores.** Offer a TLA+ design-check or
   Dafny/Verus path when a story touches concurrency, authorization or parsing, with expert
   review of the spec and a hardened harness (axiom and escape-hatch bans) (5, 6, 7, 8).
6. **Review reads intent verdicts with evidence.** The PR gate reports, per acceptance
   criterion, a verdict and the evidence, plus an invariant register grown from repeated
   review comments (35). Disagreement between candidates or between artifacts becomes the
   question put to the human (10, 14).
