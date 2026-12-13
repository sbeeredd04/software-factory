# Durable memory made of files and evidence: design for Factory v2

Scratch research note, 2026-12-04. Not committed. Scope: the files a factory keeps so that agents working on one repo for months recall approved criteria, implicit requirements, principles, decisions and evidence precisely, without vector recall.

**Conventions.**
- A citation follows each fact: a repo `path:line` (prefixed with `<branch-or-sha>:` when not the current checkout, `feat/factory-v2` at c730c15), a URL, or "unverified".
- Sections 4 to 12 are design, and design is inference unless a sentence carries a citation.
- "abstract" means only the abstract was read.
- Paper cites such as `01-model.md:45` are relative to `docs/research/factory-v2/paper/`.
- Base for "today": c441f3d (plugin sources unchanged at c730c15; verified: `git diff --stat c441f3d HEAD -- plugins/factory` is empty). Three other branches are cited by name: `origin/feat/factory-gate` (291ed0a), `origin/cursor/phase1-lean-factory-8c8c` (90a9ad7, "lean") and `origin/chore/phase0-cleanup` (be5025c).

## 0. The answer on one screen

1. **Rate separation decides the layout.**
   - Human-authority intent (criteria, implicit requirements, principles, authority decisions) arrives at human speed: hundreds of events a month. It lives in the main tree as **one immutable file per event**.
   - Agent run records (assumptions, choices, lessons) arrive at PR speed. They live **in the ticket's own directory**, which only that ticket's branch writes.
   - Evidence arrives at check speed (10,000 PRs a month times several checks). It lives **off the tree**, content-addressed and keyed by the tree hash it attests.
2. **PRs only add files under `.factory/`; they never modify a shared file, and derived files are not tracked.** Rendered views and coverage edges go to the evidence branch keyed by tree. Generated `.claude/rules/factory-*.md` files are rendered locally at SessionStart into gitignored paths. This makes 10,000 PRs a month conflict-free in `.factory/`, and main changes only through the merge queue, so main's tree is always a tested tree (§9).
   - Today's single `log.jsonl` conflicts on every pair of concurrent appends. I reproduced this with git 2.54.0 in a throwaway repo (two branches each appended one line; the second merge conflicted; repo deleted).
   - GitHub's server-side merge does not apply `.gitattributes` `merge=union`. Sources: https://github.com/orgs/community/discussions/9288 and https://github.com/kubernetes/kubernetes/pull/70576 (search-result summaries). Union merge is therefore not a fix.
3. **Ids.**
   - Each event file is named by the sha256 of its canonical JSON.
   - Each intent object has a typed slug and a revision, `crit:refund-idempotent@2`, following OpenFastTrace's `type~name~revision`.
   - CI checks uniqueness on the merge-queue's combined state.
   - The fold digest (sha256 over the sorted event digests) replaces "version = line count".
4. **Staleness is detected the OpenFastTrace and Doorstop way.**
   - Tests carry coverage tags such as `factory-covers: crit:refund-idempotent@1`.
   - A revision bump makes every tag on the old revision **suspect** until the tag is updated.
   - Orphan tags, uncovered criteria and dead paths fail CI.
5. **Evidence binds to the tree that merges.**
   - The binding tuple is: tree hash of the merge-group commit, base, examples.lock digest, env-manifest digest, out-of-tree inputs (image digest, tool versions), command, base exit, head exit, output digest.
   - Evidence is valid for commit X if and only if its tree equals `tree(X)` and its out-of-tree inputs match.
   - Evidence is never stored in the tree it attests, because a file cannot contain the hash of the tree that contains it.
6. **Recall costs zero tool calls on the common path.**
   - One status line at SessionStart.
   - One small always-loaded standing-rules file.
   - Per-feature `.claude/rules/factory-<feature>.md` files with `paths:` globs taken from the feature map, which load when a matching file is touched.
   - The claimed ticket's frontmatter lists its criterion ids.
   - Exact lookup is one call (`factory show <id>`, `factory feature <path>`, or `rg` on the id).
   - Nothing ever loads the whole ledger.
7. **Authority is mechanical, not a self-declared field.**
   - Events that loosen or redefine intent (criterion, implicit requirement, principle, supersede, retire, waiver) are valid only in a PR approved by a code owner, or only in a commit signed by a key in `.factory/authority/allowed_signers`.
   - Agents never hold those keys or that role.
   - Tightening (adding a check that is witnessed failing and passes on main) needs no authority.

## 1. Requirements this design must meet

| Id | Requirement | Source |
|---|---|---|
| R-a | Approved criteria, implicit requirements and standing principles are recalled precisely from files and evidence, not vector recall | CONTEXT.md G1 |
| R-b | The human sets criteria up front, including implicit requirements; then no mid-build stops | CONTEXT.md G10, :64 |
| R-c | Runs 24/7; webhook signals wake the harness; 10,000 PRs a month without bottlenecks | CONTEXT.md G6, G8, G12, :65 |
| R-d | The ledger is an append-only event log; removing an obligation needs a logged supersede with authority | docs/research/factory-v2/paper/01-model.md:56, 67, 78 |
| R-e | The ledger merges across parallel branches as a semilattice | docs/research/factory-v2/paper/02-kernel.md:42-45, 89 |
| R-f | Every obligation is admitted with a witness | 01-model.md:68 |
| R-g | The environment is reproducible and has a doctor | 01-model.md:77; 03-verification.md:48-64 |
| R-h | Loading is budgeted, and cost is dominated by turns, not bytes | 02-kernel.md:76; 05-judgment-and-shipping.md:109-117 |
| R-i | Drift detection is complete only on identifiers, not on free prose | 02-kernel.md:80 |
| R-j | The feature map is an output of verification, with its own invariants | 05-judgment-and-shipping.md:60-81 |

## 2. Survey: what each system teaches

| System | Unit and format | Ids | Mutability and supersession | Staleness or recall mechanism | Take | Source |
|---|---|---|---|---|---|---|
| Nygard ADR | One markdown file per decision: Title, Context, Decision, Status, Consequences; one or two pages | Sequential, never reused, `doc/arch/adr-NNN.md` | Statuses proposed, accepted, deprecated, superseded; "keep the old one around, but mark it as superseded" | None mechanical | Supersede, never edit. Sequential numbers collide on parallel branches (inference) | https://cognitect.com/blog/2011/11/15/documenting-architecture-decisions |
| MADR | Markdown, optional frontmatter: status (… "superseded by ADR-0123"), date, decision-makers, consulted, informed; has a Confirmation section | `docs/decisions/NNNN-title-with-dashes.md` | Status field | Confirmation states how compliance is checked | A decision names its check, which becomes our `enforced_by` | https://adr.github.io/madr/ |
| pstack decisions.tsv | TSV `ts phase decision why evidence result`; a start row per run | Row order | Append-only; a wrong call gets a superseding row | Evidence is a pointer (SHA, PR, file:line, artifact path), never prose. Audited against the transcript by a reviewer on another model | Per-ticket run log format. `log.sh` strips tabs and newlines and prefixes `= + - @` cells with `'` | github.com/cursor/plugins pstack/skills/show-me-your-work/SKILL.md, scripts/log.sh (read via gh) |
| pstack feature map | `features/README.md` index plus one file per feature with exactly 4 H2s: Sub-features, How to get to it, Driving it, Gotchas. Artifacts in `artifacts/<feature>/` | Short sub-feature ids (`create-save`) | Maintained daily by maintain-verification-skill: clean, changed or blocked; never edits product code | "Record the feature ID and entry point used with every artifact" | Feature file body format; a daily gardening audit | pstack feature-map-example/README.md, create-note.md, maintain-verification-skill/SKILL.md |
| spec-kit | `.specify/memory/constitution.md`; `specs/NNN-feature/{spec,plan,tasks}.md` | FR-001, SC-001 per spec | Rewritten in place; converge appends unbuilt work to tasks.md | `[NEEDS CLARIFICATION: …]` markers; analyze is a read-only consistency check that rates constitution conflicts CRITICAL | Greppable ambiguity markers; external specs stay views linked by `refs` | https://github.com/github/spec-kit/blob/main/spec-driven.md, templates/spec-template.md |
| BMad v7 | Ticket tree under `_bmad-output/` with `tickets.toml`; note lines `Assumption:`, `Open question:`, dated `Decision:` and `Dropped:`; `.memlog.md` per container | CAP-N, `E0X-REQ-xx`, INV-N, RULE-N, OKR-N | `refined: true` status | `tickets.py trace` checks end-to-end coverage of requirements, invariants, OKRs and story `context:` paths; `status` flags drift | A trace command over ids and paths is the core CI check | github.com/bmad-code-org/BMAD-METHOD docs/reference/ticket-tree.md |
| BMad project context | Small AGENTS.md block | none | n/a | "Coding agents read live source code more accurately than prose summaries"; file maps rot fastest; always-loaded short rules beat optional retrieval; a pointer must name an observable trigger | Generate maps; never hand-write them | BMAD-METHOD docs/existing-codebases/theory-of-project-context.md |
| Kiro | `.kiro/steering/*.md` with `inclusion: always, fileMatch (fileMatchPattern), manual, auto`; specs requirements.md, design.md, tasks.md | none | Edited in place | fileMatch inclusion; `#[[file:path]]` references | fileMatch is the same idea as Claude `paths:` | https://kiro.dev/docs/steering/, https://kiro.dev/docs/specs/ |
| OpenAI harness engineering | AGENTS.md about 100 lines as "the table of contents"; `docs/` is the system of record; exec plans with decision logs checked in | n/a | A recurring doc-gardening agent opens fix-up PRs | Linters and CI validate that the knowledge base is current and cross-linked | Map plus mechanical freshness plus a gardener. Scale: about 1,500 PRs by 3 engineers in 5 months | https://openai.com/index/harness-engineering/ |
| Claude Code memory | CLAUDE.md (target under 200 lines); `.claude/rules/*.md`, where `paths:` is the only frontmatter field read; auto memory MEMORY.md (first 200 lines or 25KB) plus topic files | n/a | Edited in place; auto memory is machine-local | A rule without `paths` loads at launch. A rule with `paths` loads when Read, Write or Edit touches a match (or a Bash read such as cat or head). On-demand files are capped at 40,000 chars on 200K windows. Root CLAUDE.md survives compaction; path rules reload on demand. CLAUDE.md is context, not enforcement | Path rules are the zero-call delivery channel. Auto memory is machine-local, so unfit for a shared factory | https://code.claude.com/docs/en/memory |
| Cortex | Rules and skills kept only if repeated runs with and without them show a net gain | n/a | Pruning is measurement-gated; it "neither adds nor deletes text the agent never used" | "Rules, which load automatically, did most of the work". Skills helped only when offered with the files a task touches. Under a stronger model, one run's harness added little, and on a real OSS project it found nothing to learn | Auto-loaded, file-scoped rules are the right channel, but expect small gains on strong models. Measure them | https://arxiv.org/abs/2610.14216 (abstract) |
| Context files study | n/a | n/a | n/a | Context files "did not generally improve task success" and cost +20%, but helped for non-standard practices | Inject only what is non-standard: criteria and implicit requirements, not general advice | docs/research/factory-v2/paper/01-model.md:45 (2602.11988, abstract) |
| RTM | Many-to-many table between baselined documents | Requirement ids | n/a | Bidirectional links show what to update when an item changes | The trace must run both ways: criterion to tests and test to criterion | https://en.wikipedia.org/wiki/Traceability_matrix |
| Doorstop | One YAML or markdown file per item with a `reviewed:` fingerprint; a link stores parent UID plus parent fingerprint | UIDs | Items are edited; fingerprints change | A changed parent fingerprint gives a "suspect link" until `doorstop clear`. Also warns on unreviewed changes, cycles and unlinked normative items | Suspect-link semantics | github.com/doorstop-dev/doorstop docs/cli/validation.md, docs/reference/item.md |
| OpenFastTrace | Specification items in markdown; coverage tags in code and tests: `[utest -> dsn~hash-sum-calculation~1]` | `type~name~revision` | "Incrementing the revision breaks all incoming links … forces covering items to be updated and re-verified" | `oft trace` exits 0 or 1 | Revisioned slug ids plus coverage tags plus a binary trace | github.com/itsallcode/openfasttrace-ai-skills skills/openfasttrace/SKILL.md |
| Event sourcing | Event log | Event ids | Append-only; reversal instead of edit | Complete rebuild by replay, temporal query, snapshots | Fold, snapshot, digest | https://martinfowler.com/eaaDev/EventSourcing.html |
| CRDT G-Set and 2P-Set | Set of uniquely identified events plus tombstones | Unique | Grow-only plus tombstones | Merge is a semilattice join | Holds only if the file layout is conflict-free too (see §0.2) | 02-kernel.md:42-45; Shapiro et al. 2011 (paper ref 07-evidence-and-roadmap.md:73) |
| git notes | Notes attached to objects; default ref `refs/notes/commits`, namespaces via `--ref` | Object id | `notes.rewriteRef` has no default, so notes are not copied on amend or rebase unless configured; merge strategies include union and cat_sort_uniq | Not fetched by the default refspec (inference: this repo's fetch refspec is `+refs/heads/*:refs/remotes/origin/*` only) | Usable as a secondary index; fragile as primary storage | https://git-scm.com/docs/git-notes |
| in-toto Statement v1 | `_type`, `subject[{name, digest}]`, `predicateType`, `predicate` | Digest | Subjects are matched purely by digest and assumed immutable | n/a | Evidence-record shape | https://github.com/in-toto/attestation/blob/main/spec/v1/statement.md |
| GitHub merge queue | Required checks run on a temporary `merge_group` branch "with the latest version of the base_branch" plus the queued PRs ahead | n/a | n/a | Checks see the combined result | Bind evidence and run uniqueness checks on the merge-group tree | https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/configuring-pull-request-merges/managing-a-merge-queue |
| GitHub CODEOWNERS | `CODEOWNERS` in `.github/`, root or `docs/` | n/a | Enabled by the branch rule "Require review from Code Owners" | n/a | The authority mechanism for intent paths | https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/about-code-owners |
| git SSH signing | `gpg.ssh.allowedSignersFile`: "A file containing ssh public keys which you are willing to trust" | n/a | n/a | Signature verification | The authority mechanism off GitHub | `man git-config` (git 2.54.0, local) |
| GitHub webhooks | `X-GitHub-Delivery`: "A globally unique identifier (GUID) to identify the event"; `X-Hub-Signature-256`: HMAC-SHA256 of the body, sent only when a secret is set | GUID | n/a | n/a | Signal id and dedupe; verify the HMAC at the boundary | https://docs.github.com/en/webhooks/webhook-events-and-payloads |
| GitHub Actions artifacts | Logs and artifacts stored "for 90 days" by default; configurable | n/a | Expire | n/a | Large evidence blobs expire; records must outlive them | https://docs.github.com/en/actions/how-tos/manage-workflow-runs/remove-workflow-artifacts |

**What no surveyed system does** (inference from the rows above):
- None combines revisioned ids, suspect links, tree-bound evidence and path-scoped delivery into an agent's context.
- The paper already notes that "No study measures traceability maps used inside an agent loop" (05-judgment-and-shipping.md:94). This design is therefore a hypothesis to measure, not a proven win.

## 3. What exists today

| Item | State | Citation |
|---|---|---|
| Layout | `.factory/` holds overrides.toml, installed.json, intent/log.jsonl, intent/INTENT.md, tickets/<id>/, runs/<id>.json, runs/<id>.lock (ignored), cache/ (ignored) | docs/factory-v2/SPINE.md:111-127 |
| Memory scope | "the intent log … and the run records … There is no other memory store." | SPINE.md:320 |
| Intent entry | Paraphrased (SPINE separates values with a pipe): `{"id": "I<n>", "at", "type": "spec, principle, decision, preference, note or lesson", "text", "source": "prompt, intake, developer or event", "supersedes": [], "status": "active or pending"}` | SPINE.md:147; c441f3d:plugins/factory/factory_cli/intent.py:22-23 |
| Ids | max+1 | c441f3d:plugins/factory/factory_cli/intent.py:82-84 |
| Append | fcntl lock, append mode, sort_keys JSON | c441f3d:plugins/factory/factory_cli/intent.py:105-126 |
| Supersede | `current()` drops superseded ids | c441f3d:plugins/factory/factory_cli/intent.py:73-79 |
| Version | "the version is the line count", stored in every run record | SPINE.md:152 |
| Render | INTENT.md grouped by type; doctor flags drift from the render | SPINE.md:156; c441f3d:plugins/factory/factory_cli/intent.py:138-153 |
| Authority | `source: developer` is a CLI flag any caller can pass; the principles skill records nothing unattended (prose rule) | c441f3d:plugins/factory/skills/principles/SKILL.md:20, 24-28; c441f3d:plugins/factory/skills/principles/references/recording.md:11, 21, 31 |
| Lessons | The loop appends `type: lesson` to the global log after a hard run; improve promotes repeats with developer approval | SPINE.md:151, 321; c441f3d:plugins/factory/skills/loop/references/report.md:28-39 |
| Grounding | Compares the run's intent_version with the current one; a newer contradicting entry escalates (judgment) | c441f3d:plugins/factory/skills/loop/references/ground.md:63-67 |
| Ticket | Frontmatter id, title, source, risk, kind, after. Cites intent in prose: "Serves I3, I7" | c441f3d:plugins/factory/skills/intake/references/ticket-shape.md:11-16, 24 |
| Examples lock | `{"schema":1,"files":{relpath: sha256}}`; verify-lock reports missing, extra, changed | SPINE.md:164; c441f3d:plugins/factory/factory_cli/tickets.py:65-77, 157-189 |
| Red-first | Freeze runs pytest accept cases and requires them to fail | origin/feat/factory-gate:docs/factory-v2/SPINE.md:165 |
| Base/head pairing | `factory verify` runs each frozen example on base and change; "passes on the base; does not discriminate" fails | origin/cursor/phase1-lean-factory-8c8c:plugins/factory/factory_cli/verify_run.py:160-175 |
| Evidence storage | The evidence list goes to a temp file, is inlined into run-record history by `runs.verdict`, then the temp file is deleted. No head tree, no output digests | origin/cursor/phase1-lean-factory-8c8c:plugins/factory/factory_cli/verify_run.py:417-427; origin/cursor/phase1-lean-factory-8c8c:plugins/factory/factory_cli/runs.py:261-269 |
| Run record | Stores base_sha and intent_version; history of events | SPINE.md:180; c441f3d:plugins/factory/factory_cli/runs.py:123-136 |
| Hooks | At c441f3d: PreToolUse guard and SessionStart status only. The gate branch adds a Stop hook, `factory gate --hook`. The lean branch adds Stop `factory stop` | c441f3d:plugins/factory/hooks/hooks.json:3-23; origin/feat/factory-gate:docs/factory-v2/SPINE.md:230; origin/cursor/phase1-lean-factory-8c8c:plugins/factory/hooks/hooks.json:24-32 |
| SessionStart | One line: "Factory {version}: set up; intent v{n}; runs: …; parked questions: N." plus "Read .factory/intent/INTENT.md before changing behaviour." | c441f3d:plugins/factory/factory_cli/project.py:21, 94-111; SPINE.md:267 |
| Gaps the paper confirmed | No assumption or feature type; no feature map, harness or certificate; no escalation records or inbox | docs/research/factory-v2/paper/07-evidence-and-roadmap.md:20-29 |
| Ceremony | HARD-51: kernel CLI calls included intent 166, run 326 and config 144; 43% of factory tool calls were ceremony | docs/handoff/2026-12-03-swe-pro-postmortem/evidence.md:19 |
| Paper's claim to correct | "Parallel agents on separate branches can then merge intent without conflicts." This holds for the semilattice, not for one file: the local test in §0.2 conflicts | 02-kernel.md:44 |

## 4. Design invariants

| Id | Invariant | Checked by |
|---|---|---|
| D1 | Under `.factory/`, a PR adds files. It modifies only its own `tickets/<id>/` and `runs/<id>.json` | CI C1 (diff filter on paths) |
| D2 | Ledger event files are immutable: never modified or deleted after merge | CI C1 (`git diff --diff-filter=MD` on `.factory/ledger/` is empty) |
| D3 | Derived files (views, generated rules, edges) are never committed to main. Views and edges live on the evidence branch keyed by tree; rules are rendered locally. Main changes only through the merge queue, which keeps main's tree equal to a tested tree | CI C1 (derived paths absent from main); C4 |
| D4 | Authority events are valid only with a server-verifiable approval or signature | CI C3 |
| D5 | Evidence is valid only for the tree it names; it is never stored in that tree | CI C9 |
| D6 | The common recall path costs zero tool calls; exact lookup costs one | Measured (E5 in the paper's plan) |
| D7 | Prose is never the only record of an obligation that can be checked: each checkable criterion has a coverage tag | CI C5 |
| D8 | Untrusted input (webhook payloads, issue text) is stored as data and never injected as instructions | Guard plus review of injection points |

## 5. The file set

### 5.0 Layout

```text
.factory/
  ledger/                       # human-rate intent; one immutable JSON file per event
    criterion/<sha256>.json
    implicit/<sha256>.json
    principle/<sha256>.json
    decision/<sha256>.json      # authority decisions (ADR-like)
    control/<sha256>.json       # supersede, retire, waiver, authority grants
  features/
    <feature-id>.md             # hand-approved: frontmatter + pstack's 4 H2s
                                # edges: GENERATED from coverage, stored on the evidence branch as edges/by-tree/<tree>.json
  env.toml                      # environment manifest (A7); authority to loosen
  authority/allowed_signers     # off-GitHub authority; CODEOWNERS covers GitHub
  tickets/<id>/                 # one ticket's branch is its only writer
    ticket.md                   # frontmatter gains serves/features/implicit lists
    examples/  examples.lock    # unchanged (AD-7)
    decisions.tsv               # agent run log: assumptions, choices, lessons
  runs/<id>.json                # unchanged shape, plus ledger_digest; reaches its terminal state on the PR branch;
                                # evidence is looked up by tree, never stored here (§9, point 4)
  overrides.toml  installed.json  # unchanged
  cache/                        # ignored: local evidence, signal spool, fold snapshot
.claude/rules/                  # gitignored factory-* files, rendered at SessionStart
  factory-standing.md           # GENERATED, no paths: project-wide principles + implicit reqs
  factory-<feature-id>.md       # GENERATED, paths: from features/<id>.md
factory-evidence branch: by-tree/<tree>.json records, edges/by-tree/<tree>.json, views/by-tree/<tree>/*.md, triage/<signal-id>.json
blobs: CAS bucket or CI artifacts
```

### 5.1 Criteria ledger (`ledger/criterion/`)

- **Purpose:** the approved acceptance criteria that persist beyond one ticket, as stated by the human up front.
- **Format:** one JSON object per file, canonical serialization (sorted keys, UTF-8, no trailing newline variance). The file name is `sha256(canonical bytes)`.

```json
{"schema":1,"id":"crit:refund-idempotent","rev":1,"type":"criterion","at":"2026-12-04T10:00:00Z",
 "text":"Submitting the same refund request twice creates exactly one refund and returns the first refund's id.",
 "features":["billing.refund"],"implicit":["imp:idempotent"],"check":"required",
 "refs":["PRD FR-012"],"supersedes":[]}
```

- **No author field.** Authority comes from the approval or signature on the commit that added the file (§10), never from a field in the file, which anyone could write.
- **Mutability:** append-only. A change is a new file with `rev: n+1` and `supersedes: ["crit:refund-idempotent@1"]`. Retirement is a `control` event.
- **Fold:** the active set is the highest rev per id that has not been retired.
- **Checkable fields:** id, rev, features, implicit, check, supersedes, refs. **Prose:** text, which T9 cannot check (02-kernel.md:80).
- `check: required` means a coverage tag must exist. `check: judgment` means the criterion is listed as unverified in every certificate that touches its feature (03-verification.md:91).
- `refs` links external planning ids (spec-kit FR-001, BMad REQ-NN), which keeps them as checked views (05-judgment-and-shipping.md:127).

### 5.2 Implicit-requirement profile (`ledger/implicit/`)

- **Purpose:** the project's standing "unstated but always meant" requirements. They are elicited at setup, when the human is present (R-b).
- Each entry compiles to a check kind, so it can be enforced and not merely recalled.

```json
{"schema":1,"id":"imp:idempotent","rev":1,"type":"implicit","at":"…",
 "text":"Any write endpoint can be retried: the same request twice has one effect.",
 "applies":{"features":["billing.*","orders.*"],"paths":["src/api/**"]},
 "check":{"kind":"tag","recipe":"send the request twice; assert one row and the same response id"},
 "supersedes":[]}
```

Proposed compilation of the 12 words in CONTEXT.md:59-60. Only 4 of these mappings come from CONTEXT.md (idempotent, golden, blast radius, seam); the rest are inference.

| Word | check.kind | Mechanical check | Mechanical? |
|---|---|---|---|
| Idempotent | tag | Each in-scope write feature has a test tagged `imp:idempotent` (run twice, one effect) | yes (presence); strength by mutation |
| Invariant | tag | Property or assertion test tagged per invariant | yes (presence) |
| Property-based test | tag | Property test tagged on features marked for it | yes (presence) |
| Golden test | snapshot | Refactor tickets carry a snapshot or differential oracle that passes on base and head | yes |
| Blast radius | diff-scope | Changed paths ⊆ ticket Scope/Touches ∪ the paths of its features | yes |
| Seam | network-off | Unit tier passes with network disabled | yes |
| Feature flag | registry | New user-facing behaviour references a flag id in the flag registry | yes (presence) |
| Backoff with jitter | lint/test | Rule or test on retry call sites | partly |
| Single source of truth | lint | Duplicate-constant or schema detector | partly |
| Guard clause | lint | Nesting-depth limit | proxy only |
| Deep module | judgment | Advisory reviewer; optional fitness function (public symbols per module) | no (T9) |
| Tracer bullet | judgment | The first ticket of a new feature must ship one end-to-end example | partly (ticket-shape rule) |

### 5.3 Principles (`ledger/principle/`)

- Same envelope as criteria, with two extra fields:
  - `applies` (features or paths, or `all`);
  - `enforced_by: [check ids]`, or `[]` for prose. This is the enforcement ladder, prose → test → lint → type → architecture (04-capture-and-human.md:45).
- CI reports the share of principles still at prose level. Fewer is better, following pstack's "encode lessons in structure" (CONTEXT.md:56).
- Factory principles stay in the plugin and are cited, not copied (SPINE.md:155).

### 5.4 Feature map (`features/`)

`features/<feature-id>.md` is hand-approved once at bootstrap (05-judgment-and-shipping.md:62-66) and maintained by a gardening job:

```markdown
---
id: billing.refund
paths: ["src/billing/refund/**", "tests/billing/test_refund*.py"]
entry: ["POST /api/refunds", "cli: shop refund"]
implicit: [imp:idempotent, imp:backoff-jitter]
status: active          # active or retired (renames use replaces: <old-id>)
---
## Sub-features
## How to get to it
## Driving it
## Gotchas
```

- The body is pstack's 4-H2 format (pstack feature-map-example/create-note.md).
- The edges file is generated by the full gate run with coverage, which is the paper's rule (05-judgment-and-shipping.md:68). Shape: `{at_tree, generated_by, features: {id: {files[], tests[], covers[crit ids]}}, unmapped[]}`.
- It is stored on the evidence branch, keyed by the tree it was computed on. Lookups use the newest ancestor tree that has edges, so a stale map is visible, never silent.
- Invariants are the paper's four (05-judgment-and-shipping.md:70-74).

### 5.5 Decision log: two kinds, two places

- **Authority decisions** (human, ADR-like) are ledger events, type `decision`, with Nygard and MADR fields compressed: `context`, `decision`, `consequences`, `confirmation` (the check, if any). Status is derived by the fold, never stored.
- **Agent run decisions** go to `tickets/<id>/decisions.tsv`. The columns are pstack's plus `kind`:
  `ts  phase  kind  decision  why  evidence  result`
  - `kind` is one of start, assume, choose, drop, escalate, lesson or verify.
  - `evidence` is a pointer: a sha, a path:line, `sha256:` or a URL.
  - Cells get the `log.sh` sanitization.
  - An `assume` row is a recorded assumption (04-capture-and-human.md:9-24). Its `why` states blast radius and falsifier, and its id is `<ticket>#a<n>`. A per-ticket counter is safe because the run claim gives one writer per ticket (SPINE.md:171-208).
- Lessons leave the global ledger and become `kind=lesson` rows. Promotion follows improve's rule: 2 or more occurrences become a check (tightening, no authority needed) or a principle (authority). The source is `rg -n '\tlesson\t' .factory/tickets` plus the archive (c441f3d:plugins/factory/skills/improve/references/promote.md:18-19).

### 5.6 Evidence store

- **Record** (in-toto-like; a measured sample with 4 checks is 1,358 bytes):

```json
{"schema":1,"ticket":"refund-twice","runner":"ci",
 "subject":{"tree":"<40-hex tree of merge_group commit>","base":"<base commit>",
            "lock":"sha256:…(examples.lock)","env":"sha256:…(env.toml)","ledger":"sha256:…(fold digest)",
            "outside":{"image":"sha256:…","tools":{"python":"3.13.1"}}},
 "checks":[{"id":"accept-refund-twice","kind":"specified","covers":["crit:refund-idempotent@1"],
            "cmd":"pytest tests/billing/test_refund.py::test_refund_twice",
            "base_exit":1,"head_exit":0,"out":"sha256:…","ms":2300}, …],
 "verdict":"pass","at":"…"}
```

- **Where records go:**
  - Records go to branch `factory-evidence` as `by-tree/<tree>.json`. It is a normal branch, so the default refspec fetches it. It holds one file per tree, so concurrent pushes never conflict textually; a push race retries.
  - Blobs (logs, junit, coverage, screenshots) go to a content-addressed bucket keyed `sha256/<ab>/<rest>`, or to CI artifacts, which have a 90-day default retention (GitHub docs). Expiry degrades only the blob. The record keeps the digest of what was claimed.
  - `refs/notes/factory` may mirror records on the merged commit for local `git log --notes`. It is secondary only, because notes are not copied on rewrite without `notes.rewriteRef` (git-notes docs).
- **Local runs** write to `.factory/cache/evidence/`. They are fast feedback, never the gate. The authoritative record comes from the merge-group runner, which matches pstack's rule that no owner merges on its own verdict (CONTEXT.md:54).

### 5.7 Environment manifest (`env.toml`)

```toml
schema = 1
[launch]   cmd = "make up"        ready = "curl -fsS localhost:$PORT/health"
[doctor]   cmd = "factory-doctor"   # read-only; must pass before any verify
[drive]    kinds = ["http", "cli", "browser"]
[observe]  logs = "var/log/*.log"
[isolate]  port_env = "PORT"  data_dir_env = "DATA_DIR"
[teardown] cmd = "make down"
[pins]     lockfiles = ["uv.lock", "package-lock.json"]  image = "ghcr.io/org/dev@sha256:…"
[secrets]  names = ["STRIPE_TEST_KEY"]                    # names only, never values
[tiers]    fast = ["unit", "lint"]  full = ["unit", "e2e", "visual"]  nightly = ["mutation", "perf"]
[budget]   fast_s = 300  full_s = 1800
```

- The parts are those of 03-verification.md:50-62. The digest of the manifest goes into each evidence record.
- An agent PR may edit it only if the set of check commands is a superset of the old set (tightening). Otherwise the change needs authority, or the ticket escalates under X6 (04-capture-and-human.md:90).

### 5.8 Signal inbox (inbound events; distinct from the question inbox)

- **Spool:** `.factory/cache/inbox/<sha256(source:delivery_id)>.json` on the harness host. It is untracked, because signals arrive at machine rate and are inputs, not intent.
- **Fields:** `id, source (github, ci, sentry, cron), kind (issues.opened, check_run.failed, …), ref (URL, sha), received_at, hmac_ok, status (new, ticket:<id>, dropped:<reason>, dup), payload_digest`.
- The payload is stored by digest and is never injected into context. Dedupe uses `X-GitHub-Delivery`; `X-Hub-Signature-256` is verified at the boundary (GitHub webhook docs).
- **Durable trace:**
  - A signal that becomes work leaves `source: signal:<id>` plus its URL in `ticket.md` frontmatter.
  - A dropped signal leaves `triage/<signal-id>.json` on the `factory-evidence` branch: one file per signal, so concurrent writers never conflict, and main never churns.
  - Agents see only counts ("inbox 2 new") and normalized fields via `factory signal show <id>`.
- **Question inbox** (escalations X1-X8, 04-capture-and-human.md:79-106):
  - It stays in the run record (park question) as today; c441f3d:plugins/factory/factory_cli/project.py:103-104 already counts parked questions.
  - The answer is an **intent PR** that adds the authority event. The code owner's approval is the answer and the authority at once. The ticket is parked, never the pipeline (04-capture-and-human.md:102).

### 5.9 Generated views and rules

- Views (by type and by feature) and `.claude/rules/factory-*.md` are `render(fold(ledger), features)`. Each carries a `source_digest` line.
- Views go to `views/by-tree/<tree>/` on the evidence branch, written by CI after each queue merge. Rules are rendered locally by the SessionStart hook into gitignored files (D3). This replaces the tracked INTENT.md and its drift check (SPINE.md:156).
- If open question 4 shows that rules created at SessionStart are not loaded, the fallback is to track them and refresh them by a bot PR through the queue. CI then restricts that PR's diff to derived paths, and the attested tree (§9) excludes derived paths: `git mktree` over `git ls-tree -r` minus those paths.
- **Per-feature rule:**
  - Capped at 2,000 chars. A measured sample with 3 criteria, 2 implicit requirements and 2 principles is 694 chars.
  - Selection under the cap is greedy by priority (authority over agent, required over judgment, newest rev): the paper's T7 (02-kernel.md:76).
  - Overflow prints "and N more: factory show feature:<id>".

## 6. Ids

| Object | Form | Example | Uniqueness | Revisions |
|---|---|---|---|---|
| Event file | sha256 of canonical JSON | `ledger/criterion/3f9a…json` | Content-addressed | n/a (immutable) |
| Criterion, implicit, principle | `<type>:<slug>`, slug `[a-z0-9][a-z0-9-]{1,63}` | `crit:refund-idempotent` | CI on the merge-group state: one creating event per id | `@rev`, +1 per supersede; two supersedes of the same rev fail CI (a contradiction, X3) |
| Decision (authority) | `dec:<yyyymmdd>-<slug>` | `dec:20261204-refund-currency` | As above | Superseded, not revised |
| Control event | sha256 only | n/a | Content | n/a |
| Feature | dotted slug | `billing.refund` | File name | Rename = new id with `replaces` |
| Ticket | Existing slug regex | `refund-twice` | SPINE.md:136 | n/a |
| Assumption | `<ticket>#a<n>` | `refund-twice#a2` | Run claim gives one writer | n/a |
| Evidence record | tree sha | `by-tree/<tree>.json` | Content | Re-run appends `attempts[]` in the same file (single writer per tree) |
| Signal | sha256(source:delivery GUID) | n/a | GUID | n/a |
| Ledger version | sha256 over sorted event digests | `sha256:3f9a2b1c…` | Order-independent, so merge-commutative | n/a |

Why slugs rather than hashes for human-facing ids:
- Slugs are greppable and readable in tests and tickets.
- Slug collisions are rare, detected by CI and fixed by renaming before merge.
- Hash prefixes would need git-style lengthening. This is inference; OpenFastTrace uses readable names with revisions.

## 7. Recall under a token budget

| Layer | When | What | Calls | Bytes (measured samples) |
|---|---|---|---|---|
| L0 | SessionStart | Status line: setup, active counts, fold digest prefix, runs, parked, inbox, and "criteria load with the files you touch; factory show <id>". Drop today's "Read INTENT.md" instruction (c441f3d:plugins/factory/factory_cli/project.py:21) | 0 | 204 chars (sample) |
| L1 | Launch | `factory-standing.md` (no `paths`): `applies: all` principles and implicit requirements | 0 | Cap 2,000 chars |
| L2 | First touch of a matching file | `factory-<feature>.md` via `paths:` | 0 | ≤2,000 chars each; 694 sample |
| L3 | Claiming a ticket | `ticket.md` frontmatter `serves: [crit ids@rev]`, `features`, `implicit` (replacing prose "Serves I3, I7", c441f3d:plugins/factory/skills/intake/references/ticket-shape.md:24) | 0 extra (the ticket is read anyway) | Ticket size |
| L4 | Need exact text | `factory show crit:x`, `factory feature <path>`, `rg -n 'crit:x' .factory tests` | 1 | ≈350 bytes per event |
| Never | n/a | Whole ledger or whole views | n/a | A 300-criterion view is about 45KB, over the 40,000-char on-demand cap (Claude memory docs) |

Two caveats:
- **Rules may not fire on the paths agents actually use.**
  - Path rules load on Read, Write or Edit, and on Bash reads such as cat or head (Claude memory docs).
  - The HARD-51 baseline worked almost entirely through dense Bash calls (docs/handoff/2026-12-03-swe-pro-postmortem/evidence.md:18). Whether `rg`, `sed -n` or `python` heredocs trigger path rules is **unverified**.
  - Fallback: a PostToolUse hook on Bash maps touched paths to features and injects that feature's rule once per session through `additionalContext` (capped at 10,000 chars, CONTEXT.md:48).
- **Whether unpathed rules survive compaction is unverified.** Root CLAUDE.md does; path rules reload on touch (Claude memory docs). Fallback: keep L1 tiny and repeat its counts in L0.

**Cost model** (inference, using the paper's numbers):
- Turns dominate: factory 53.7 vs baseline 9.5 mean turns; per-turn median input +25% (05-judgment-and-shipping.md:113-115).
- HARD-51 factory trials made 166 intent CLI calls in total (appends, shows and renders together; docs/handoff/2026-12-03-swe-pro-postmortem/evidence.md:19). Recall must not add to that call count.
- With L0-L3 at zero calls, a ticket touching 3 features loads about 2.1KB, which is about 520 tokens (at an assumed 4 chars per token), once per session. That is noise against the per-turn context.
- The budget to enforce is **calls per ticket for recall ≤ 1 on average**, measured from transcripts, not bytes.

## 8. Supersession and staleness: mechanical detection

| Id | Detects | Rule | Where |
|---|---|---|---|
| S1 | Superseded intent | Fold: the active entry is the highest rev not retired. A `supersedes` target must exist. Two events superseding the same `id@rev` fail (contradiction, X3) | CI C2 on the merge group |
| S2 | Suspect tests | A coverage tag `factory-covers: crit:x@1` while crit:x is at rev 2 is suspect. The superseding PR must update or retire every tag, which is the OpenFastTrace rule | CI C5 |
| S3 | Orphans | A tag citing an unknown or retired id fails | CI C5 |
| S4 | Uncovered | An active `check: required` criterion with no tag fails; a `judgment` criterion is listed as unverified in certificates | CI C5 |
| S5 | Path rot | Feature `paths`, rule `paths:` and ticket Scope/Touches globs each match at least one file | CI C8 |
| S6 | Generated drift | Rendered views and rules carry the fold digest they came from; a mismatch with the current fold re-renders them | SessionStart hook; CI C4 |
| S7 | Stale evidence | The record's `subject.tree` is not `tree(X)`, or the out-of-tree inputs differ | CI C9; merge queue |
| S8 | Ungrounded run | The run stores `ledger_digest`. At verify, if the digest moved, the kernel lists new events whose `features` intersect the ticket's features; a non-empty list re-grounds. This replaces the judgment-only check in c441f3d:plugins/factory/skills/loop/references/ground.md:63-67 for the structured part | kernel `factory verify` |
| S9 | Stale map | The newest edges ancestor is more than N merges behind, or changed files are missing from the edges, which triggers regeneration (05-judgment-and-shipping.md:68) | CI after queue merge |
| S10 | Assumption overdue | An `assume` row with `review_by` passed, or contradicted by a later authority event on the same feature, is listed in the inbox and the certificate | nightly job |
| S11 | Principle unenforced | An `enforced_by` check id no longer exists in config | CI C6 |

**T9 limit, stated plainly** (02-kernel.md:80):
- Checkable: every id, rev, path, glob, digest and tag, the presence of check kinds, and diff scope.
- Not checkable: whether `text` still describes the code, whether a feature doc's "How to get to it" is still true, and judgment implicit requirements (deep module, tracer bullet).
- Those go to the daily gardening audit, which is pstack's maintain-verification-skill shape (clean, changed or blocked; never edits product code), and to the advisory reviewer. They never go to the gate.

## 9. Evidence bound to a commit

**Validity rule.** Evidence E is valid for commit X if and only if both hold:
- `E.subject.tree = git rev-parse X^{tree}`;
- `E.subject.outside` matches the runner's image and tool digests.

The `lock`, `env` and `ledger` digests are implied by the tree hash, because those files are in the tree. They are stored anyway for diagnosis (which input moved) and for partial reuse.

1. **Bind to the tree, not the commit.**
   - Squash and rebase rewrite commit ids. The tree is identical when the content is (inference from git's object model).
   - A rebase onto a moved main changes the tree, so evidence correctly goes stale (S7). That is the pstack rule "re-verify after rebase" (CONTEXT.md:54), made mechanical.
2. **Bind to the merge-group tree.**
   - GitHub runs required checks on a temporary `merge_group` branch that combines the latest base with the queued PRs (GitHub merge-queue docs). That tree is the combined state the queue intends to land, so the gate's evidence is produced there.
   - Whether main's resulting commit has exactly that tree is **unverified**. Check it once per repo with `git rev-parse main^{tree}` after a queue merge.
   - **Precondition:** turn on "Only merge non-failing pull requests". With it off, a group can land a failed PR as long as the last PR in the group passes (GitHub merge-queue docs).
   - **Cumulative groups:** for the second queued PR, the group tree includes the first PR, so the witness `subject.base` is the preceding group commit, not main.
3. **Witness in the record.** Each specified check stores `base_exit` and `head_exit`. A pass requires base ≠ 0 and head = 0. That is A4 (01-model.md:68) as implemented by the lean branch's pairing (origin/cursor/phase1-lean-factory-8c8c:plugins/factory/factory_cli/verify_run.py:160-175), now persisted instead of deleted (same file:417-427).
4. **Self-reference.** A record cannot live in the tree it attests: adding it changes the tree. So records live on the `factory-evidence` branch, and the PR body or check summary carries the record digest.
5. **Reuse (T8).** If only out-of-scope files changed between two trees, the safe-selection theorem (02-kernel.md:78) allows re-running only affected tests. The record says `reused_from: <tree>` with the selection proof (edges digest). Without that, a stale record means a full re-run.

## 10. Authority: who may write what

| Event | Agent may add | Needs authority | Mechanism |
|---|---|---|---|
| New criterion, implicit requirement, principle | No (proposes in ticket `decisions.tsv` or an intent PR) | Yes | CODEOWNERS on `.factory/ledger/{criterion,implicit,principle,decision,control}/` with "Require review from Code Owners"; off GitHub, signed commits verified against `authority/allowed_signers` |
| Supersede, retire, waiver | No | Yes | Same |
| New check (tightening) | Yes, if witnessed failing on a mutant or past bug and passing on main | No | CI verifies the witness |
| Assumption, choice, lesson | Yes (ticket TSV) | No | D1 |
| env.toml | Yes if checks ⊇ old checks | Otherwise yes | CI set comparison |
| Feature file | Yes for body text; `paths` and `id` changes are validated by S5 | Retire or rename needs authority | CODEOWNERS on frontmatter-changing diffs (inference: needs a CI check, since CODEOWNERS is per path, not per field) |

- **Precondition: agents run under their own identity.** That identity is a GitHub App or machine user that is not in CODEOWNERS and holds no key in `allowed_signers`.
  - If an agent uses the human's git and `gh` credentials, its commits and approvals carry the human's authority, and the mechanism is void.
  - GitHub: "Pull request authors cannot approve their own pull requests" (https://docs.github.com/en/pull-requests/collaborating-with-pull-requests/reviewing-changes-in-pull-requests/approving-a-pull-request-with-required-reviews). So the bot opens intent PRs and the human approves them; a human-authored intent PR on a solo repo cannot get that approval and must use a signed commit instead.
- Locally, the PreToolUse guard denies agent writes to the authority paths, extending AD-11's denial of direct kernel-state edits (SPINE.md:256).
- The server-side rule is what makes the guarantee hold. CLAUDE.md "is context, not enforced configuration" (Claude memory docs).
- This fits "no mid-build stops" because humans approve intent PRs at criteria-setting time or when answering a parked ticket. No build waits.

## 11. CI checks: one `factory ci` command, read-only, run in the merge group

| Id | Check | Fails when | Cost (inference) |
|---|---|---|---|
| C1 | Append-only and file discipline | A ledger file is modified or deleted; a PR modifies shared `.factory` files or adds derived files to main (D1-D3); a file name is not the digest of its content | git diff, ms |
| C2 | Ids and fold | Duplicate id creation; rev gap; missing supersede target; double supersede; cycle | Parse N small files, under 1 s at 10^4 events |
| C3 | Authority | An authority-type event was added without code-owner approval (GitHub API) or a valid signature | One API call |
| C4 | Render | After a queue merge, CI writes views and edges for the new tree to the evidence branch and fails if render is not deterministic (two renders differ) | ms |
| C5 | Trace | Suspect, orphan or uncovered-required links (S2-S4) | `rg` over tests, seconds |
| C6 | Implicit and principles | A touched feature's implicit requirement lacks its check kind or waiver; an `enforced_by` id is missing; blast radius exceeded | Diff plus map, ms |
| C7 | Lock | examples.lock mismatch (exists: c441f3d:plugins/factory/factory_cli/tickets.py:170-189) | ms |
| C8 | Map | Dead paths; unmapped changed non-infra file | ms |
| C9 | Evidence | The merge-group record is missing, or its tree or outside inputs differ, or a specified check lacks base ≠ 0 and head = 0 | Reads one record |
| C10 | Budgets | Rule file over 2,000 chars; status line over 300; standing rule over 2,000; ticket over its cap | ms |
| C11 | TSV hygiene | Column count; unsanitized formula prefixes | ms |

C1-C8, C10 and C11 are file checks that cost seconds. The test runs themselves are the gate (AD-9 or AD-17 on the respective branches), not this list.

## 12. Size and token costs

Measured bytes come from sample objects built in the REPL. Rates are assumptions, labelled.

| Item | Unit size (measured) | Rate (assumption) | Volume per month | Where |
|---|---|---|---|---|
| Ledger event | 297-369 B (principle 297, criterion 334, implicit 369) | Setup about 200 events; then about 40 human events per month. Agents add checks (tests, config), not ledger events | About 70KB at setup; about 14KB and 40 files per month | main tree |
| Evidence record | 1,358 B (4 checks) | 1 per PR, 10,000 PRs | About 13.6MB per month, 10,000 files | evidence branch |
| Evidence blobs | Not measured; assume about 200KB per PR | 10,000 | About 2GB per month | bucket or CI artifacts (90 days) |
| decisions.tsv row | 154 B | About 8 rows per ticket | About 12MB per month | ticket dirs |
| Ticket dir | Assume about 5KB with examples | 10,000 | About 50MB and 10,000 dirs per month | main tree. Archive: a monthly bot PR through the merge queue removes `done` ticket dirs older than 30 days from the tree; git history and evidence keep them |
| Per-feature rule | 694 chars, about 174 tokens (4 chars per token assumed) | Loaded per touched feature | 0 calls | `.claude/rules` |
| Status line | 204 chars, about 51 tokens | Per session | 0 calls | hook |

Implications (inference):
- Ledger growth is negligible. The fold is cheap enough that a snapshot (event-sourcing style, cached at `cache/fold.json` keyed by fold digest) is an optimization, not a requirement.
- Without archiving, ticket directories dominate tree growth: about 600MB and 120,000 directories a year.
- Blobs must never enter git.
- For comparison, Claude auto memory caps its index at 200 lines or 25KB (Claude memory docs). Our always-loaded layers (L0 plus L1) stay under 2.3KB.

## 13. Deltas from today

| # | Today | Proposed | Why | Roadmap step (07-evidence-and-roadmap.md:35-45) |
|---|---|---|---|---|
| 1 | Single `intent/log.jsonl` (SPINE.md:121; c441f3d:plugins/factory/factory_cli/intent.py:105-126) | `ledger/<type>/<sha256>.json`, one per event | Concurrent appends conflict (local git test); union is not honoured by GitHub | 1 |
| 2 | `I<n>` max+1 (c441f3d:plugins/factory/factory_cli/intent.py:82-84; unchanged on gate and lean branches: `git diff --stat` empty) | Typed slug plus rev plus content-hash file | M5 and T12 | 1 |
| 3 | Version = line count (SPINE.md:152) | Fold digest; runs store `ledger_digest` | Counts are not merge-invariant | 1 |
| 4 | Types spec, principle, decision, preference, note, lesson (c441f3d:plugins/factory/factory_cli/intent.py:22) | criterion, implicit, principle, decision, control. Lessons and assumptions move to ticket TSV; preference and note fold into principle or decision | Assumption and feature types are missing (07-evidence-and-roadmap.md:22) | 1 |
| 5 | `source: developer` is self-declared (SPINE.md:147) | CODEOWNERS or signature, checked in CI | A8 cannot rest on a flag | 1, 8 |
| 6 | SessionStart says read all of INTENT.md (c441f3d:plugins/factory/factory_cli/project.py:21, 111) | L0-L3 layered delivery; per-feature generated rules | Calls per ticket dominate cost | 5 |
| 7 | Prose "Serves I3, I7" (c441f3d:plugins/factory/skills/intake/references/ticket-shape.md:24) | Frontmatter `serves: [crit:x@1]` plus test coverage tags | Trace and suspect links need structure | 2 |
| 8 | No feature map (07-evidence-and-roadmap.md:28) | `features/*.md` plus edges generated per tree on the evidence branch | Partition, T8, rule paths | 7 |
| 9 | Evidence inlined in run history, temp file deleted, no head tree (origin/cursor/phase1-lean-factory-8c8c:plugins/factory/factory_cli/verify_run.py:417-427; c441f3d:plugins/factory/factory_cli/runs.py:261-269) | Tree-bound records on the evidence branch; digests of outputs | A4, T3; audit after months | 3 |
| 10 | No environment artifact (07-evidence-and-roadmap.md:28) | `env.toml` with digest in evidence | A7 | 6 |
| 11 | Hooks at c441f3d: guard plus SessionStart only (c441f3d:plugins/factory/hooks/hooks.json:3-23). The gate branch adds Stop `factory gate --hook` (origin/feat/factory-gate:docs/factory-v2/SPINE.md:230); the lean branch adds Stop `factory stop` (origin/cursor/phase1-lean-factory-8c8c:plugins/factory/hooks/hooks.json:24-32) | Keep one Stop hook (the gate branch's). Add a PostToolUse Bash path-to-rule injector if path rules miss Bash. SessionStart also renders the local rules files (§5.9) | Delivery and A5 | 4 |
| 12 | Lessons in the global log (SPINE.md:151) | Ticket TSV `kind=lesson`; promotion to check (no authority) or principle (authority) | Rate separation | 5 |
| 13 | No signal intake | Untracked spool plus ticket `source: signal:<id>` plus `triage/<signal-id>.json` on the evidence branch | R-c | new |
| 14 | Memory = intent log plus run records (SPINE.md:320) | Plus features, env, the evidence branch. Still no vector store | Precise recall at scale | 1-7 |
| 15 | phase0 adds doc checks (origin/chore/phase0-cleanup:scripts/doc_check.py) | `factory ci` C1-C11 in the merge group | Freshness must be mechanical (OpenAI harness) | 1-7 |
| 16 | Tickets accumulate forever (SPINE.md:123) | Monthly archive of `done` tickets, as a bot PR through the merge queue | Tree size at 10,000 per month | new |

Kept as is: the examples.lock format, AD-7's freeze guard, run claims, the AD-11 guard, and "factory principles cited, not copied". Not carried over: the paper's §9.5 per-region approval levels, which the requirement "criteria up front, then no stops" supersedes (CONTEXT.md G10, :39).

## 14. What could make this wrong

- **Auto-loading may not pay.**
  - For: Cortex says auto-loaded rules did most of the work (abstract).
  - Against: Cortex found little gain under a stronger model and nothing to learn on a real OSS project (abstract), and context files cost +20% for no general gain (01-model.md:45).
  - Mitigation: inject only non-standard, project-specific obligations, and keep a measurement-gated prune in the style of Cortex. Test arm: "baseline + notes file" in the B4 design (origin/cursor/phase1-lean-factory-8c8c:docs/design/phase-2-b4-intent-drift.md, Arms table).
- **Coverage tags are a new habit for agents.** If agents tag carelessly, S2 and S4 give false comfort. Mitigation: tags are checked for presence, but strength comes from witnesses and mutation (03-verification.md:79-80).
- **Slug collisions and double supersedes** surface late, in the merge queue. They are cheap to fix, but they cause queue ejections at 10,000 PRs a month. Measure the rate.
- **Evidence branch push contention** at about 14 records an hour (10,000 per 720 h) is likely fine. Unmeasured.

## 15. Open questions

1. Do path-scoped rules load when the agent reads files only through Bash (`rg`, `sed -n`, heredoc scripts)? The docs name cat and head. Test in the isolated runner.
2. Are unpathed `.claude/rules` files re-injected after compaction?
3. Does a GitHub merge-queue merge leave main at exactly the merge-group tree?
4. Can a SessionStart hook write gitignored rule files that Claude then loads in the same session? That would avoid tracking generated rules. Does Claude scan the rules directory once at launch or on each file touch?
5. Does CODEOWNERS approval count as "the human sets criteria up front" (CONTEXT.md G10), given that it is a PR approval and not a chat answer?
6. What is the real coverage-tag syntax per language for repos without pytest markers? Comment tags are language-agnostic but invisible to test runners.
7. What retention period should evidence blobs have, versus the months-long audit horizon?

## 16. Sources not fully read

- https://doorstop.readthedocs.io/en/latest/cli/validation/ returned 404; covered through github.com/doorstop-dev/doorstop docs.
- https://github.com/itsallcode/openfasttrack/blob/main/doc/user_guide.md returned 404; covered through openfasttrace-ai-skills SKILL.md.
- The BMAD-METHOD README lacked project-context detail; covered through repo docs.
- The git-notes page does not state the push and fetch defaults; inferred from the refspec.
- The Kiro specs page did not give the `.kiro/specs` location or EARS details.
- Cortex (2610.14216) and 2602.11988: abstract only.
- The GitHub merge-driver evidence comes from search-result summaries of community discussion #9288 and kubernetes PR #70576, not the full pages.
