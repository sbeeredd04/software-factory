# Event intake that wakes the factory: research note (2026-12-04)

Scope: GitHub webhooks (issues, issue_comment, pull_request, check_run/check_suite, workflow_run), Sentry, Linear, Jira, Slack and cron. Covers how each source delivers events, how to verify signatures, a normalised signal record, triage, waking the harness, posting evidence back, security, ranked hosting options and the minimum viable v2.0 intake.

This note builds on `CONTEXT.md` in the plan folder and does not re-derive it. Verification is the foundation, the evidence machine is open, frozen, verified, shipped, the human sets criteria up front, the ready queue of tickets with settled criteria limits throughput, and discipline is mechanised.

## How to read this note

- **F**: a fact, with its citation next to it.
- **I**: my inference from facts.
- **U**: unverified.
- **Repo citations** are `path:line` on the current checkout, `feat/factory-v2` at c730c15.
- **claude-code-action citations** are `anthropics/claude-code-action@8691f69:path:line`. This is v1.0.294, released 2026-12-03, fetched with `gh api`.
- **Claude Code docs** are cited as `code.claude.com/docs/en/<page>.md:line`. The line numbers are in the raw markdown fetched on 2026-12-04.
- **GitHub docs** are cited by public URL plus section heading. I fetched the markdown through docs.github.com's article API.
- **Sentry docs** are cited as `docs.sentry.io/...md`, from the raw markdown.
- **Linear, Jira and Slack** docs were HTML pages that I converted to text, so they are cited by URL and heading, not by line number.

---

## 1. Bottom line

1. **(I) Persist first.** Every sanctioned path can lose events, so the first durable act of intake must be to write a signal file, and a reconcile poll must back it up. The evidence for loss on each path:
   - Channels drop events silently (F, code.claude.com/docs/en/channels-reference.md:254).
   - Events over the cloud-task GitHub cap are dropped (F, routines.md:277-281).
   - The default Actions concurrency `queue: single` cancels the pending run (F, GitHub "Control workflow concurrency").
   - Actions `schedule` jobs can be dropped under load (F, GitHub "Events that trigger workflows", `schedule`).
   - GitHub never redelivers automatically (F, GitHub "Handling failed webhook deliveries").
   - Linear stops after 3 retries and Slack after 3 (F, linear.app/developers/webhooks "How does a Webhook work?"; docs.slack.dev/apis/events-api "Retries").

   A webhook alone is a wake-up hint, not a record. Order matters (7.1): the deterministic own/trust gate runs first and writes nothing. Recording comes second, so an outsider cannot spam the state store.
2. **(I) Run v2.0 intake on GitHub Actions only, through claude-code-action, with no model call before a deterministic trust gate.** The action already does several jobs for us:
   - checks write access (F, `anthropics/claude-code-action@8691f69:docs/security.md:6`)
   - sanitises hidden-text injection (F, `docs/security.md:168-176`)
   - loads plugins (F, `action.yml:168-172`, `docs/usage.md:35-38`)
   - returns schema-validated output (F, `docs/usage.md:239-295`)
   - restores config files from the base branch (F, `docs/security.md:58-72`)

   Non-GitHub sources come in v2.1 through a thin relay that verifies, persists, returns 2xx and forwards to `repository_dispatch`.
3. **(I) "Settled criteria" must be something the event text cannot produce.**
   - In `factory next`, the ready queue is already "a frozen ticket (it has examples.lock) with no run record" (F, `plugins/factory/factory_cli/next.py:6`).
   - From an event, only two things may settle criteria:
     - (a) a differential oracle: a named check that was green at SHA A and is red at SHA B
     - (b) acceptance examples approved by a trusted human, pinned by hash
   - An agent-written repro of an outsider's report is not an independent oracle. HARD-51 found that examples written by the implementing agent are not independent (CONTEXT.md:33; docs/handoff/2026-12-03-swe-pro-postmortem/evidence.md:28).
4. **(I) Turn on "wake the loop" only after a gate passes.** The headless loop almost never reaches `done`: in HARD-51 the last phase reached was `done` in only 2 of 47 trials (F, docs/handoff/2026-12-03-swe-pro-postmortem/evidence.md:24). v2.0 should ship record, triage and ask first. The wake step stays behind a config switch until the headless loop reaches `done` reliably.
5. **(I) At 10,000 PRs a month (about 14 per hour), cloud scheduled tasks cannot be the intake.**
   - GitHub-trigger events beyond the per-task and per-account hourly caps "are dropped until the window resets", though no numbers are given (F, routines.md:277-281).
   - The API-fire and Run-now caps are 30 per hour per task and 100 API fires per hour per account, with no overage (F, routines.md:466-480).
   - Actions plus a GitHub App token fits within GitHub's limits on Team or Enterprise plans (section 9).

---

## 2. What the repo already decides (build on it)

| Decision | Citation |
|---|---|
| Events start the same loop as a developer prompt, through intake | docs/factory-v2/TRACKER.md:83-88 (E section) |
| E1 trigger setup. Exit check: "One command wires a trigger; removing it leaves nothing behind; events authored by the factory are ignored" | TRACKER.md:89 |
| E2 issue-to-merge loop; E3 merge policy and post-merge watch with revert; E4 review intake; E5 tracker adapters (GitHub first, then Linear and Jira); E7 bug reporting | TRACKER.md:90-95 |
| E6 trust boundary: "only maintainers start runs; others need a label; event text is data, never instructions; runs use least-privilege tokens". Exit check: a seeded prompt-injection issue from an outside author never starts a run or reaches merge | TRACKER.md:94 |
| V7 secrets never reach the intent record, evidence, comments or published results; V5 tier is computed outside the change's reach | TRACKER.md:53, :51 |
| All E rows are `idea` (E8 excepted) | TRACKER.md:89-96 |
| `factory:start` is the only entry; "Events and modules enter through the same skill" | docs/factory-v2/SPINE.md:286-295 (AD-14) |
| Event triggers and GitHub Action wiring are deferred until "after the core loop runs" | SPINE.md:448 |
| Issue-to-merge diagram: event, then "Authored by the factory?" (yes: ignore), then "Author is a maintainer, or a maintainer added the label?" (no: ignore), then claim, route, and so on; the ask path is "Ask on the issue: one focused question" | docs/factory-v2/ARCHITECTURE.md:227-262 |
| Intent entry `source` includes `event`; entries have `status: active|pending`. Today `--source event` means a lesson the loop learned (SPINE.md:151), so using it for webhook origin is an **overload that needs a decision** (a new `webhook` source, or a documented second meaning) | SPINE.md:147, :151; plugins/factory/factory_cli/intent.py:23 |
| Ticket `kind: feature|bug|refactor|spike` (default feature); kernel stores and validates, skills act | SPINE.md:139; plugins/factory/factory_cli/tickets.py:7 |
| Every park needs a question; `parked -> ground` takes `--answer` | SPINE.md:197, 203, 208 |
| Claims: `next` skips a run held by another session's live claim | next.py:4-5, 30-34 |
| Conventions: ISO-8601 UTC, `"schema": <int>`, sorted keys | SPINE.md:383-393 |
| No `signal` verb or concept exists in the kernel | `grep -rn signal plugins/factory/factory_cli` gives no matches |
| No `.github/workflows` beyond ci.yml; no event or webhook prior art on the other branches | grep across HEAD, main, origin/feat/factory-gate, origin/chore/phase0-cleanup, origin/cursor/phase1-lean-factory-8c8c |

pstack prior art: benny triages Slack issue reports, then reproduces and fixes confirmed bugs. It runs on Cursor automations, so it is Cursor-only (F, <planning scratchpad, not committed>/pstack-dump.md:286-290; :33). Claude Code has no equivalent built in, so the factory has to supply one.

---

## 3. Facts by source

### 3.1 GitHub Actions triggers

Source: https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows (section per event).

| Event | Fires for | Key limits and caveats (F) |
|---|---|---|
| `issues` | many activity types (opened, edited, labeled, ...) | Workflow file must be on the default branch |
| `issue_comment` | created/edited/deleted on issues **and** PRs | Tell them apart with `github.event.issue.pull_request` |
| `pull_request` | default types opened/synchronize/reopened | No run when the PR has a merge conflict. Fork PRs get no secrets and a read-only token. First-time contributors need approval. PRs created by `GITHUB_TOKEN` get runs in the approval-required state |
| `pull_request_target` | base-branch context | Has secrets and a write token. Never check out the head |
| `check_run` / `check_suite` | created/rerequested/completed/requested_action | "does not trigger workflows if the check run's check suite was created by GitHub Actions or if the check suite's head SHA is associated with GitHub Actions" |
| `workflow_run` | requested/in_progress/completed of named workflows | Default branch only. "no more than three" chained levels. "able to access secrets and write tokens, even if the previous workflow was not". Untrusted-code warning. Conclusion is in `github.event.workflow_run.conclusion` |
| `repository_dispatch` | POST /repos/{o}/{r}/dispatches | Default branch only. Payload limits: the events doc says at most 10 top-level properties and 65,535 characters; the REST "Create a repository dispatch event" page says `event_type` is 100 characters or fewer, at most 10 top-level properties, and "less than 64KB" |
| `schedule` | cron (UTC, timezone supported) | Shortest interval is 5 minutes. "can be delayed during periods of high loads"; at high enough load "some queued jobs may be dropped". Default branch only. In public repos it is disabled after 60 days without activity |
| `workflow_dispatch` | manual or API | Always creates a run, even when `GITHUB_TOKEN` sends it (see 3.2) |

**(I) What this means for CI failures.** A CI failure in a repo whose CI is GitHub Actions does not reach a `check_run` or `check_suite` workflow. The factory has to listen to `workflow_run` with `types: [completed]`, filter on `conclusion == 'failure'`, and must never check out the failing head while secrets are present.

**(I) Why `pull_request` is not a v2.0 intake trigger.** PRs are outputs of the factory, not new work. CI on factory PRs is the run's own verify step. Review comments on them are E4 and may defer to PR Steward (3.9). Human-opened PRs asking for factory help arrive through `issue_comment` (a `/factory` command on the PR), which carries the same trust check.

### 3.2 The GITHUB_TOKEN loop rule and token lifetime

From GitHub "Triggering a workflow" (section "Triggering a workflow from a workflow"):
- (F) "events triggered by the `GITHUB_TOKEN` will not create a new workflow run". The exceptions:
  - `workflow_dispatch` and `repository_dispatch` "always create workflow runs".
  - A `pull_request` of type opened, synchronize or reopened created by `GITHUB_TOKEN` creates runs "in an approval-required state".
- (F) To trigger downstream workflows, "use a GitHub App installation access token or a personal access token".
- (F) claude-code-action's FAQ says the same: "The `github-actions` user cannot trigger subsequent GitHub Actions workflows ... use a PAT ... or a separate app token" (`anthropics/claude-code-action@8691f69:docs/faq.md:9`).

From GitHub "GITHUB_TOKEN":
- (F) The token "expires when the job finishes or after its effective maximum lifetime". On hosted runners that is 6 hours; self-hosted runners can refresh it for up to 24 hours.

**(I) Design consequences:**
- Status comments and labels written with `GITHUB_TOKEN` cannot loop, which is free loop protection.
- PRs opened by the factory must use a GitHub App installation token, or CI waits for a human to click approve. That breaks "nothing waits on the human mid-build".
- Once an App token is used, the factory's own events do trigger workflows. The own-event filter (E1) then becomes mandatory and must match the App's bot login.

### 3.3 Concurrency

From GitHub "Control workflow concurrency":
- (F) At most one run per group is running.
- (F) The default `queue: single` cancels the existing pending run and replaces it.
- (F) `queue: max` holds up to 100 pending runs; extras are cancelled.
- (F) `queue: max` with `cancel-in-progress: true` is invalid.
- (F) Group names are case-insensitive, and FIFO order is not guaranteed.

**(I) Consequences:**
- A per-issue group with the default queue loses the middle comment of a burst.
- Intake jobs need `queue: max`, a signal file written idempotently, and a reconcile poll to cover overflow past 100.
- The kernel's ticket claims (`next.py:30-34`) already serialise work per ticket, so Actions concurrency only needs to protect the shared state write, not the work.

### 3.4 Limits and quotas

| Limit | Value (F) | Source |
|---|---|---|
| Workflow trigger event rate | 1,500 events per 10 s per repo | GitHub "Actions limits" (docs.github.com/en/actions/reference/limits) |
| Workflow runs queued | 500 per 10 s; over the limit, runs "will be blocked and will not be queued" | same |
| Job execution, hosted | 6 hours | same |
| Workflow run time | 35 days, including waiting | same |
| Concurrent jobs, standard hosted runners | Free 20, Pro 40, Team 60, Enterprise 500; larger runners 1,000 | same |
| `GITHUB_TOKEN` REST rate | 1,000 requests per hour per repo (15,000 on Enterprise Cloud) | GitHub "Rate limits for the REST API" |
| App installation token | at least 5,000 per hour, scaling to 12,500 (15,000 on Enterprise Cloud) | same |
| Secondary limits | 100 concurrent requests; 900 points per minute on REST; content creation "no more than 80 ... per minute and no more than 500 ... per hour" | same |
| Webhook payload | capped at 25 MB; larger payloads are not delivered | GitHub "Webhook events and payloads" |

### 3.5 Secure use of Actions

From GitHub "Secure use reference" (docs.github.com/en/actions/reference/security/secure-use):
- (F) Script injection: use an intermediate environment variable for untrusted input such as `${{ github.event.issue.title }}`, never inline `${{ }}` in a `run:` script.
- (F) Set `GITHUB_TOKEN` to read-only by default and raise it per job.
- (F) "Any user with write access to your repository has read access to all secrets configured in your repository".
- (F) Never use structured data (JSON or YAML blobs) as a secret, because redaction relies on exact match. Register derived secrets.
- (F) `pull_request_target` and `workflow_run` combined with an untrusted checkout "expose the repository to security compromises". Prefer `workflow_run` for privilege separation.

claude-code-action repeats the advice to pass values through `env:`, not inline `${{ }}` (F, `anthropics/claude-code-action@8691f69:docs/usage.md:239-295`).

### 3.6 anthropics/claude-code-action (v1.0.294)

- **Activation (F):** @claude mention, issue assignment, label, or an explicit `prompt` for automation. It runs on your own runner (`README.md:5,17`).
- **Modes (F):** a `prompt` means agent (automation) mode; @claude without a prompt means tag mode (`docs/experimental.md:43-47`). Automation mode creates no tracking comment unless `track_progress: true` (`docs/custom-automations.md:10`).
- **Supported events (F):** pull_request/pull_request_target, issue_comment, pull_request_comment, issues, pull_request_review, pull_request_review_comment, repository_dispatch (`docs/custom-automations.md:16-25`). `workflow_run`, `schedule` and `workflow_dispatch` are covered in `docs/security.md:6` (actor checks) and `docs/solutions.md:329-381` (schedule plus workflow_dispatch maintenance).
- **Trust (F):**
  - Only users with write access trigger it. This is checked for issue, PR, comment and review events, and for `workflow_run` (both actors). `workflow_dispatch`, `repository_dispatch` and `schedule` are **not** checked separately (`docs/security.md:6`).
  - Bots are refused by default; `allowed_bots` entries are not permission-checked (`:7-13`).
  - `allowed_non_write_users` is risky. In that mode it scrubs secrets from subprocesses, takes `CLAUDE_CODE_SCRIPT_CAPS`, and should be used with `GITHUB_TOKEN`, not a PAT (`:14-22`).
  - Forks are skipped unless `allow_fork_prs` is set (`:76-100`; `docs/custom-automations.md:72`).
  - `restrict_untrusted_prs` denies package managers and test runners for authors without write access (`docs/security.md:104-112`).
  - Config paths (`.claude/`, CLAUDE.md, AGENTS.md, `.mcp.json`, ...) are restored from the base branch (`:58-72`).
- **Prompt injection (F):**
  - It strips HTML comments, invisible characters, image alt text, hidden attributes and entities. `include_comments_by_actor` and `exclude_comments_by_actor` filter comments. "Auto mode is a review, not a boundary" (`docs/security.md:168-176`).
  - Guidance: "Titles, descriptions, comments and branch names can come from people without write access. Prefer to pass only numbers, and let Claude read the rest with its tools" (`docs/custom-automations.md:108`).
- **Outputs (F):**
  - Outputs are `conclusion`, `execution_file`, `branch_name`, `github_token`, `structured_output` and `session_id` (`action.yml` outputs).
  - `structured_output` comes through `--json-schema` (`docs/usage.md:239-295`).
  - The session cannot leak through `GITHUB_ENV`; only `--json-schema` passes values on (`docs/security.md:137-150`).
- **Plugins (F):** the `plugin_marketplaces` and `plugins` inputs (`action.yml:168-172`; `docs/usage.md:35-38, 92-93`). **(I)** The factory plugin can be loaded in CI exactly as a developer installs it.
- **Budget (F):** `claude_args` passes CLI flags; the docs example is `--max-turns 10` (docs/usage.md inputs table, `claude_args` row; `max_turns` is deprecated in favour of it). The CLI reference documents `--max-budget-usd` and `--max-turns` for print mode (code.claude.com/docs/en/cli-reference.md:107-108). **(U)** That `--max-budget-usd` passes through `claude_args` unchanged. It is a CLI flag, so it very likely does, but the action docs do not show it.
- **CI tools (F):** `additional_permissions: actions: read` adds `mcp__github_ci__get_ci_status`, `get_workflow_run_details` and `download_job_log` (`docs/configuration.md:110-185`). The action can read CI results with `actions: read` (`docs/capabilities-and-limitations.md:14`).
- **What it cannot do (F):** submit formal reviews or approve PRs, push to branches other than its own, merge or rebase (`docs/capabilities-and-limitations.md:20-26`). Default tag mode creates no PR automatically, only a link (`docs/security.md:158-166`). The app has no workflow write access (`docs/faq.md:62`). OIDC needs `id-token: write` (`docs/faq.md:21`).
- **Permission mode (F):** auto by default, with exceptions for `allowed_bots` and non-write users (`docs/usage.md:117-144`).
- **Secrets (F):** keep them in GitHub secrets (`docs/security.md:260+`). `show_full_output` is risky (`:279+`).

### 3.7 Claude Code cloud scheduled tasks (formerly "routines")

All from `code.claude.com/docs/en/routines.md`:
- **Status and triggers (F):** research preview (:11). Triggers are Schedule, API (HTTP POST with a bearer token) and GitHub (:15-23).
- **Sessions (F):**
  - They are full cloud sessions that use the skills committed in the repo (:55).
  - They belong to the individual account and act as that user (:65).
  - A fired saved prompt is not live user input or consent (:84).
  - They work on `claude/` branches (:110), and the environment has a network allowlist and secrets (:114-122).
- **Schedule (F):** cron cannot run more often than hourly (:179).
- **API fire (F):**
  - `POST https://api.anthropic.com/v1/claude_code/routines/<trig_id>/fire` with `anthropic-beta: experimental-cc-routine-2026-04-01` (:207-251).
  - The body `{"text": ...}` is freeform and not parsed. It is wrapped in `<routine-fire-payload>` and labelled untrusted, so the saved prompt must opt in (:238-240).
  - The beta header may change (:267).
- **GitHub trigger (F):**
  - "doesn't reuse sessions across events". "GitHub webhook events are subject to per-task and per-account hourly caps. Events beyond the limit are dropped until the window resets" (:277-281).
  - It needs the Claude GitHub App (:283).
  - Supported events are **only Pull request, Release and Issue**: no issue_comment, check_run or workflow_run (:308-312). PR filters exist (:316-337).
- **Limits (F):** 100 scheduled runs per hour per account; 30 per hour per task for Run now plus API fires; 100 API fires per hour per account; no overage (:466-480). Subscription usage applies (:482). Auto mode by default; a run stops on ask rules or repeated blocks (:403-410). `/schedule` needs a claude.ai subscription login (:504).
- **(U)** Whether a marketplace plugin, as opposed to skills committed in the repo, loads in these cloud sessions.

### 3.8 Channels, session /loop and Desktop scheduled tasks

**Channels (F):**
- Research preview, and events arrive only while the session is open (channels.md:11, :13).
- Installed as plugins (:17). Sender allowlist; a server must be named in `--channels`, which accepts only allowlisted plugins; `--dangerously-load-development-channels` is for testing (:279-296, :341-347).
- A webhook receiver listens on a local HTTP port (channels-reference.md:34-35; example on port 8788 at :53-167).
- "doesn't acknowledge notifications ... drops the events silently and returns no error" (:254).
- Events queue and run in order, batched while busy; concurrency needs separate sessions (:258).
- "An ungated channel is a prompt injection vector"; gate on the sender, not the room (:420-436).

**Session `/loop` and cron tools (F):** session-scoped; recurring tasks expire after 30 days; a task fires only while the session runs and is idle, with no catch-up (scheduled-tasks.md:20-38, :213, :242-247).

**Desktop local tasks (F):** fire only while the app is open and the machine awake (desktop-scheduled-tasks.md:13-14). A worktree option exists (:44). Missed runs are handled at :143-145.

### 3.9 Anthropic features that overlap the factory's post-PR phase

- **Auto-fix on Claude Code on the web (F):** it receives CI failures and review comments (claude-code-on-the-web.md:393-426).
  - "GitHub does not emit a webhook when the base branch advances and creates a merge conflict" (:420).
  - Claude's replies can trigger issue_comment automation (:426). **(I)** This is the exact loop hazard E1 must filter.
- **PR Steward (F):** public beta on Team and Enterprise. It pushes fixes for failing checks, merge conflicts and review comments, and is "designed not to approve or merge" (pr-steward.md:9, :21, :35-41). Comments from the PR author, users with write access and bots reach the session (pr-steward-security.md:35). Instruction files are read from the default branch (:36).
- **(I)** For a PR the factory already opened, review and CI follow-up overlaps PR Steward. E4 should decide whether to defer to it rather than duplicate it.

### 3.10 Non-GitHub sources

**Sentry: integration-platform webhooks** (docs.sentry.io/organization/integrations/integration-platform/webhooks.md):
- (F) Headers are `Request-ID`, `Sentry-Hook-Resource` (installation, event_alert, issue, metric_alert, error, comment, seer, preprod_artifact), `Sentry-Hook-Timestamp` and `Sentry-Hook-Signature`.
- (F) The signature is "an HMAC-SHA256 hex digest of the exact request body bytes, using your Client Secret". Compute it over the raw body, not re-serialised JSON. The example uses `timingSafeEqual`.
- (F) "Webhooks should respond within 1 second. Otherwise, the response is considered a timeout."
- (F) Issue alerts use resource `event_alert` with `action: triggered`, `data.event.issue_id` and `data.triggered_rule` (webhooks/issue-alerts.md).
- (F) Issue webhooks carry `created|resolved|assigned|archived|unresolved`. The substatus includes `regressed`, `escalating` and `new` (webhooks/issues.md).
- (F) The `actor` is a user, an application or "Sentry".
- **(U)** Sentry's retry policy, and whether `Request-ID` stays stable across retries. Neither page documents them.

**Linear** (linear.app/developers/webhooks):
- (F) The endpoint must be a "publicly accessible HTTPS, non-localhost URL" and return HTTP 200.
- (F) A delivery fails when it takes over 5 s or gets a non-200. It "will be retried a maximum of 3 times", after 1 minute, 1 hour and 6 hours. A webhook that stays unresponsive "might be disabled".
- (F) Headers are `Linear-Delivery` (UUID v4 per payload), `Linear-Event`, `Linear-Signature` and `Linear-Timestamp`.
- (F) The signature is a hex HMAC-SHA256 of the raw body with the webhook signing secret. Reject a `webhookTimestamp` more than 60 s old (section "Securing webhooks"). Source IPs are published.

**Jira Cloud** (developer.atlassian.com/cloud/jira/platform/webhooks/):
- (F) HTTPS only, from a fixed port list. JQL filters are optional (supported for issue events).
- (F) Admin and REST webhooks take an optional `secret`, and are then signed with `X-Hub-Signature: sha256=...` in the WebSub `method=signature` format. Connect apps are signed with the app's sharedSecret. OAuth 2.0 apps use a bearer JWT.
- (F) Retries: "up to five times", 5-15 minutes apart, randomised, on 408/409/425/429/5xx or a connection failure or timeout. "some webhooks might be delivered more than once".
- (F) `X-Atlassian-Webhook-Identifier` is "unique within a Jira Cloud tenant and is the same across retries". `X-Atlassian-Webhook-Retry` carries the retry count.
- (F) After 30 minutes of failure, Jira sends one attempt per webhook. Undelivered webhooks are listed by "Get failed webhooks".
- (F) Primary deliveries arrive within 30 s; secondary bulk deliveries within 15 minutes. Concurrency is limited to 20 primary and 10 secondary per tenant and host. An OAuth 2.0 app is limited to 5 webhooks per user per tenant.

**Slack: Events API and Socket Mode** (docs.slack.dev):
- (F) Requests are signed with `X-Slack-Signature` = `v0=` + hex HMAC-SHA256 over `v0:{X-Slack-Request-Timestamp}:{raw body}` with the signing secret. Reject timestamps more than five minutes from local time (authentication/verifying-requests-from-slack).
- (F) Respond with 2xx "within three seconds". Retries happen 3 times (nearly immediately, after 1 minute, after 5 minutes) with `x-slack-retry-num` and `x-slack-retry-reason`.
- (F) `event_id` is "globally unique across all workspaces".
- (F) Subscriptions are disabled when more than 95% of deliveries fail within 60 minutes. Apps under 1,000 events per hour are exempt from auto-disable. The cap is 30,000 events per workspace per app per 60 minutes (apis/events-api "Retries", "Failure limits", "Rate limiting").
- (F) Socket Mode delivers over a WebSocket opened with `apps.connections.open`, so no public URL is needed. It suits apps "behind a corporate firewall". Each event must be acknowledged with its `envelope_id`. No signature check is needed because the socket is pre-authenticated. Socket Mode apps cannot be listed in the Slack Marketplace (apis/events-api/using-socket-mode).

**Cron:**
- (F) Actions `schedule`: 5 minutes at the shortest, may be delayed or dropped (3.1).
- (F) Cloud tasks: hourly at the shortest (3.7).
- (F) Desktop: only while the app is open (3.8).
- (I) Cron serves two roles: a signal source (nightly drift and verification-skill audit, which pstack also wants daily: <planning scratchpad, not committed>/pstack-dump.md:782) and the reconcile backstop.

---

## 4. Delivery semantics

| Source | Ack deadline (F) | Retries (F) | Redelivery id (F) | Replay guard (F) | Durable? (I) |
|---|---|---|---|---|---|
| GitHub webhook (relay) | 2xx within 10 s | **none automatic**; manual or API redelivery within 3 days ("Redelivering webhooks") | `X-GitHub-Delivery` GUID, same on redelivery | Use the delivery GUID ("Best practices for using webhooks") | No: needs a reconcile poll |
| GitHub Actions trigger | n/a | n/a; runs can be blocked (500/10 s), dropped (schedule) or cancelled (concurrency `single`) | Not exposed to workflows (I: the `github` context reference has no delivery-id field). Use payload ids | Not needed (GitHub-internal) | No: needs a reconcile poll |
| Sentry | 1 s | **U** | `Request-ID` (stability across retries **U**) | `Sentry-Hook-Timestamp` (no window documented) | No |
| Linear | 5 s, HTTP 200 | 3 (1 min, 1 h, 6 h); may disable | `Linear-Delivery` UUID | `webhookTimestamp` within 60 s | No |
| Jira Cloud | not stated (primary delivery within 30 s) | up to 5 (5-15 min apart, randomised); "delivered more than once" | `X-Atlassian-Webhook-Identifier`, same across retries | none documented | Partly: the retries, then the "Get failed webhooks" operation (retention not stated) |
| Slack HTTP | 3 s | 3 (now, 1 min, 5 min) | `event_id`; `x-slack-retry-num` | Timestamp within 5 min | No |
| Slack Socket Mode | ack by `envelope_id` | retries if not acknowledged (F: "so that Slack knows whether to retry") | `envelope_id`, `event_id` | Socket is pre-authenticated | No |
| Cloud task /fire | HTTP response | none documented | none; text is freeform | Bearer token | No: hourly caps drop |
| Channels | none ("doesn't acknowledge") | none | none | Sender gating | **No: silent drop** |

**(I) Rules that follow:**
- Treat every source as at-least-once **or** at-most-once. Never assume exactly-once.
- Dedupe on two levels:
  - **Delivery level:** the same delivery arriving twice is keyed on the transport id when there is one, else on payload ids.
  - **Semantic level:** the same problem reported via Sentry, Slack and an issue, or an `edited` event after `opened`, is matched by fingerprint and linked rather than duplicated.
- Make "record" idempotent: writing a signal file that already exists is a no-op, and the result returns `duplicate`.
- Because the tightest deadline is Sentry's 1 s, the relay does exactly four things: verify, persist, return 2xx, then forward asynchronously. It does no triage and makes no model call in the request path.

---

## 5. Signature verification

| Source | Header | Algorithm and input (F) | Secret | Extra check (F) |
|---|---|---|---|---|
| GitHub | `X-Hub-Signature-256` | `sha256=` + hex HMAC-SHA256(secret, raw body), payload as UTF-8. "Never use a plain `==`": use a constant-time compare. Test vector: secret "It's a Secret to Everybody", payload "Hello, World!", digest `757107ea...043e17` | webhook secret | IP allowlist via `GET /meta`; `X-Hub-Signature` (SHA-1) is legacy |
| Sentry | `Sentry-Hook-Signature` | hex HMAC-SHA256(client secret, exact raw body bytes) | integration Client Secret | UI components use `Sentry-App-Signature` |
| Linear | `Linear-Signature` | hex HMAC-SHA256(signing secret, raw body); `timingSafeEqual` | per-webhook signing secret | `webhookTimestamp` within 60 s; published IPs |
| Jira (admin/REST with secret) | `X-Hub-Signature` | `sha256=` + HMAC (WebSub); Jira "might start using another method" | optional `secret`, cannot be read back | Connect: sharedSecret JWT; OAuth 2.0: bearer token |
| Slack | `X-Slack-Signature` | `v0=` + hex HMAC-SHA256(signing secret, `v0:ts:body`) | app signing secret | `X-Slack-Request-Timestamp` within 5 min |
| Claude cloud task | `Authorization: Bearer` | token issued per trigger | per trigger | beta header |

**(I) Common rules:**
- Verify over the raw bytes before parsing.
- Compare in constant time.
- Reject a missing signature.
- Enforce the timestamp window where one exists.
- Keep one secret per source in a secret store, never in `.factory/` (V7).

---

## 6. What the facts force (inferences)

1. **Gate, then record, before reason.** No transport guarantees delivery, so the signal file is the system of record and the webhook is only a wake-up. A reconcile job lists recently changed source objects and records any that are missing:
   - GitHub issues `since=` a cursor
   - failed default-branch workflow runs
   - Linear issues updated since the cursor
   - Jira "Get failed webhooks"
   - for a relay, GitHub hook deliveries plus redelivery within 3 days
2. **Gate before tokens.** Trust is decided by deterministic code (sender id, permission API, label actor), not by a model. Untrusted events cost zero model tokens. That is both an injection boundary and a cost cap.
3. **Numbers, not text, cross into the prompt.** Following `anthropics/claude-code-action@8691f69:docs/custom-automations.md:108`, the agent's prompt carries only the signal key or issue number. The agent reads the body itself through tools, under a standing instruction that event text is data (E6).
4. **Use `workflow_run` for CI failures**, never `check_suite`, never with a head checkout while secrets are present.
5. **The factory needs its own GitHub identity.** Its PRs need an App installation token so CI runs without approval. That same identity is what the own-event filter matches.
6. **A trusted human settles criteria; the event never does.** The only exception is a differential regression, where the oracle exists before the fix.

---

## 7. Design: event, signal file, triage, wake, evidence back

### 7.1 Flow

```
source event
  -> [transport]  Actions trigger | relay (verify sig, persist raw delivery, 2xx) | reconcile poll
  -> GATE (deterministic job, no model, writes nothing)
       OWN?    sender == factory identity -> exit (counted in the job summary only)
       TRUST?  permission >= write, or labeler >= write, or source allowlist -> else exit (counted only;
               optional "needs a maintainer label" reply)
  -> RECORD (no-model job, contents:write on the state branch only)
       factory signal record -> .factory/signals/<key>.json   (idempotent; existing key -> duplicate, stop)
  -> SEMANTIC DEDUPE  fingerprint matches an open signal/ticket -> state=duplicate, link, post "tracked in X" -> stop
  -> CLASSIFY (model job, read-only token)
       rules first (CI red on default branch / Sentry regressed -> regression; maintainer label -> class);
       else model with --json-schema, prompt carries only the key -> feature|bug|regression|question|noise
       the result returns as structured_output; a no-model job applies it
  -> SETTLE?      regression with a differential oracle confirmed by a re-run on bad_sha -> settled
                  criteria approved by a trusted actor, hash-pinned -> settled
                  otherwise -> needs-criteria
  -> ROUTE        settled -> write ticket.md + examples from the approved text (or the differential),
                             factory freeze, commit to the state store -> READY (next.py rule 2 sees it)
                  needs-criteria -> post ONE question with drafted examples on the source; state=asked
                  question -> reply or hand to the human; no ticket
                  noise -> close with a reason
  -> WAKE         (behind events.wake) dispatch build: /factory:start <ticket> under claims, budgets, timeouts
                  (with wake off, a developer session drains the same queue with factory next)
  -> EVIDENCE     one sticky status comment per signal on the source, edited in place:
                  state, PR link, verifier verdict, examples.lock hash, checks; final: shipped or parked + question
```

**(I) Why the gate comes first.**
- The relay may keep raw deliveries for audit in its own store. The factory's state store only receives events that passed the gate, so issue spam cannot create commits.
- Deterministic jobs hold all write tokens. The model job holds a read-only token, and its classification returns as `structured_output` (F, `anthropics/claude-code-action@8691f69:docs/security.md:137-150`: only `--json-schema` passes values out).
- So an injected instruction has no write capability to use.

### 7.2 Signal record (proposal; needs an AD-5 amendment and a new kernel verb)

The path is `.factory/signals/<key>.json`, one file per signal, named by the delivery-level dedupe key. The kernel CLI writes it, and nothing else does (SPINE AD-4). It follows the SPINE conventions: ISO-8601 UTC, `schema`, sorted keys.

```json
{
  "schema": 1,
  "key": "gh-issues-I_kwDO...-opened",
  "source": "github|sentry|linear|jira|slack|cron|manual",
  "event": "issues.opened",
  "received_at": "2026-12-04T10:00:00Z",
  "delivery": {"id": "<transport id or null>", "via": "actions|relay|reconcile|socket", "verified": "actions-context|hmac-sha256|bearer|api-poll|socket"},
  "subject": {"type": "issue|pr|ci_run|error|ticket|message|schedule", "ref": "owner/repo#123", "url": "https://...", "id": "<stable source id>"},
  "actor": {"login": "...", "id": "...", "permission": "admin|maintain|write|triage|read|none|unknown"},
  "trust": "trusted|label-approved|untrusted|own",
  "fingerprint": "sha256:<normalised source+subject+error signature>",
  "untrusted": {"title": "<=256 chars", "excerpt": "<=4000 chars", "sha256": "<of full body>"},
  "class": "feature|bug|regression|question|noise|null",
  "class_by": "rule|model|human",
  "differential": {"check": "ci/test", "good_sha": "...", "bad_sha": "..."},
  "criteria": "settled|needs-criteria|n/a",
  "criteria_ref": {"url": "<approved comment>", "sha256": "<of approved text>", "approved_by": "<login>", "at": "..."},
  "ticket": "<slug or null>",
  "state": "recorded|ignored|duplicate|asked|ready|woken|verified|shipped|parked|closed",
  "reply": {"target": "<url or API ref>", "comment_id": "<sticky comment id>"},
  "history": [{"at": "...", "event": "recorded", "detail": "..."}]
}
```

**Mapping to the existing kernel (I).** The task's classes do not match the ticket `kind`:

| Class | Ticket |
|---|---|
| feature | `kind: feature` |
| bug | `kind: bug` |
| regression | `kind: bug`, with the differential stored on the signal and referenced from the ticket's `source:` (SPINE.md:387) |
| question | none |
| noise | none |

- **Kernel change:** `refactor` and `spike` are never produced from events in v2.0. Adding a `regression` kind is a kernel change; prefer the signal field.
- **Intent:** a signal never writes to the intent log directly. If a trusted human's approved criteria state a standing rule, intake may append it with `status: pending` (SPINE.md:147). The source value is either `event` (overloaded: SPINE.md:151 uses it for loop-learned lessons) or a new value; that is a decision (section 12). Untrusted text is never promoted.

**Dedupe keys (I):**

| Source | Delivery-level key |
|---|---|
| GitHub via Actions | `gh-<event>-<node_id of subject>-<action>[-<comment id or run id>-<run_attempt>]` |
| GitHub via relay | `X-GitHub-Delivery` |
| Linear | `Linear-Delivery` |
| Jira | `X-Atlassian-Webhook-Identifier` |
| Slack | `event_id` |
| Sentry | `<resource>-<data id>-<action>`, because `Request-ID` stability is unverified |
| Reconcile poll | the same payload-derived key, so a late webhook and a poll collapse into one file |

Semantic level: a `fingerprint` as follows.
- CI: workflow name plus failing job name plus default branch.
- Sentry: the Sentry issue id.
- Issues: the source id.
- Edits and comments to the same subject update the existing signal's `history` instead of creating new work.

### 7.3 Where the files live, and when the freeze happens (I)

Decision: **the freeze happens at triage, when criteria settle, not at build time.**
- The ready queue stays exactly what `factory next` already reads: a frozen ticket with no run (next.py:6).
- With `events.wake` off, a developer session can drain it.

| Hosting | Where `.factory/signals/` and frozen event tickets live | Concurrency |
|---|---|---|
| Local or relay | The checkout the harness runs in. Tickets go under `.factory/tickets/` (tracked, AD-5). Whether `.factory/signals/` is tracked or gitignored like `runs/*.lock` (.gitignore:23-24) is open (section 12) | Kernel atomic writes (SPINE AD-4) |
| Actions-only | The runner checkout is ephemeral. Commit `.factory/signals/<key>.json` and the frozen `.factory/tickets/<id>/` to a dedicated state branch (for example `factory/state`). Commit with `GITHUB_TOKEN` so no workflow fires (3.2). Build jobs and developer sessions overlay the branch before `factory next` (a proposed `factory signal sync`). The ticket reaches the default branch inside the PR that implements it | One file per key avoids merge conflicts. Use a `factory-state` concurrency group with `queue: max` and push-retry on non-fast-forward |

**Independence check (proposal, kernel).**
- For an event-born ticket, `factory freeze` refuses unless the examples' hash equals `criteria_ref.sha256` (the human-approved text) or the ticket carries a `differential`.
- So the session that implements cannot write its own examples. This is the HARD-51 independence gap (docs/handoff/2026-12-03-swe-pro-postmortem/evidence.md:28).

The source object stays the human-visible mirror: labels such as `factory:asked`, `factory:ready` and `factory:building`, plus the sticky comment. Reconcile can rebuild any lost signal file from the source.

### 7.4 Trust stamping (I, on top of F)

- **GitHub:** `GET /repos/{owner}/{repo}/collaborators/{username}/permission` returns the legacy base role `admin|write|read|none`. `role_name` is the highest role across all grants (F, GitHub REST "Collaborators", "Get repository permissions for a user").
  - Trusted means write or higher.
  - For `labeled` events, check the **labeler** (`sender`), not the issue author (E6 "others need a label").
  - The `sender` may be the `ghost` user for `check_run`/`check_suite` and internal processes; "Don't assume `sender` always identifies the person" (F, GitHub "Webhook events and payloads", `sender`).
  - **(U)** Whether `author_association` alone is sufficient. It was not fetched, so use the permission API.
- **claude-code-action's own write check** is a second layer, not the first. It does not cover `repository_dispatch`, `workflow_dispatch` or `schedule` (F, `docs/security.md:6`). So anything arriving by dispatch must carry a trust stamp from the relay or reconcile job that is re-checked in the workflow.
- **Non-GitHub actors** have no GitHub permission. Trust comes from per-source allowlists in `.factory/overrides.toml`:
  - Sentry: project, rule name and actor type.
  - Linear: team plus label plus member ids.
  - Jira: a JQL filter at registration plus reporter group.
  - Slack: channel ids **and** user ids, gated on the sender, not the room (F, channels-reference.md:420-436).
  - Automated sources (Sentry, CI) are "trusted to report" but never to set criteria.

### 7.5 Classification (I)

- **Rules first, deterministic:**
  - `workflow_run` with failure on the default branch is a regression (differential: last green run's `head_sha` against the failing `head_sha`).
  - A Sentry issue with `substatus: regressed` is a regression. `new` or `escalating` is a bug.
  - Maintainer labels `bug`, `enhancement` and `question` map directly.
- **Model second:** claude-code-action in agent mode. The prompt is "classify signal <key>"; issue text is read through tools. Use `claude_args: --json-schema <class schema> --max-turns 5 --max-budget-usd <small>`. The output goes through `structured_output` (F, `docs/usage.md:239-295`).
- **A label is a suggestion.** A maintainer re-labelling overrides it (`class_by: human`).

### 7.6 Settled criteria and who may freeze (I; the key design decision)

The freeze of an event-born ticket must carry a `criteria_ref`, and the kernel should refuse it otherwise. This mechanises "discipline in code". The criteria are settled in one of three ways:

- **Differential (auto-settled):**
  - A named existing check was green at `good_sha` and is red at `bad_sha`. The acceptance criterion is "that check green again at head, and no check that was green at `good_sha` goes red".
  - **Flake guard:** the differential counts only after a confirming re-run of the failing job on `bad_sha` fails again. A flaky red must not auto-settle and wake a build with no human. Re-runs are allowed up to 50 per run (F, GitHub "Actions limits").
  - The oracle predates the fix and is independent of the implementing agent. This is the partition theorem's out-of-scope rule, old equals new, from CONTEXT.md:55.
- **Human-approved:**
  - The intake agent drafts acceptance examples and posts them on the source with one focused question (ARCHITECTURE.md:251).
  - A trusted actor approves with a comment command, for example `/factory approve`, or a `factory:ready` label checked by labeler permission.
  - The approved text's sha256 goes into `criteria_ref`. An edit after approval invalidates it.
  - This keeps the human's leverage at criteria-setting time and nothing waits mid-build.
- **Never settled:**
  - an outsider's text
  - an agent-written repro of an outsider's report, which needs maintainer confirmation of expected behaviour
  - a model classification alone

### 7.7 Wake (I)

- **Actions:**
  - A `ready` transition dispatches the build workflow through `workflow_dispatch` with input `key`. This creates a run even with `GITHUB_TOKEN` (F, 3.2).
  - The build job runs claude-code-action with `prompt: "/factory:start <ticket>"`, plugins loaded via `plugin_marketplaces`/`plugins`, and `claude_args` budgets.
  - It sets `timeout-minutes` well under 6 hours (F, job limit) and uses an App token for the PR.
  - The kernel claim prevents double work (next.py:30-34).
- **Local daemon or channel:** a new signal triggers `factory next` in a session that is already open. Delivery is best effort (3.8), so reconcile still runs.
- **Precondition:** `events.wake` stays off until the headless loop reaches `done` reliably (docs/handoff/2026-12-03-swe-pro-postmortem/evidence.md:24). Until then intake stops at ready, and a developer's session drains the queue with `factory next` (AD-16 "Continue", SPINE.md:317).

### 7.8 Evidence posted back (I)

- One sticky status comment per signal, edited in place, not a new comment per step.
  - This keeps the factory inside the content-creation limit of 80 per minute and 500 per hour. **(U)** Whether edits count toward it.
  - It also matches claude-code-action's single-comment model (F, `docs/capabilities-and-limitations.md:5`).
- **Content:** the state; for a regression, the differential; the frozen examples' `examples.lock` hash; the PR link; the verifier verdict and the checks run; on park, the one question.
  - Evidence text never echoes untrusted input back verbatim.
  - Secrets are scrubbed (V7).
- **Channel per source:**
  - GitHub: an issue or PR comment.
  - Linear: an issue comment (API, **U**).
  - Sentry: a comment or link on the Sentry issue (API, **U**).
  - Slack: a thread reply (**U**).
  - Jira: a comment (**U**).
- **Loop safety:**
  - Posts made with `GITHUB_TOKEN` do not fire workflows (F).
  - Posts made with the App token do, and the own-event filter drops them. Hazard noted in F, claude-code-on-the-web.md:426.

---

## 8. Security

- **Untrusted text (prompt injection):**
  1. A deterministic trust gate before any model call (7.4).
  2. Numbers-only prompts (F, `anthropics/claude-code-action@8691f69:docs/custom-automations.md:108`).
  3. The action's sanitiser (F, `docs/security.md:168-176`) as defence in depth, not as the boundary.
  4. No `${{ github.event.* }}` inside `run:`. Use `env:` (F, GitHub secure use, "Use an intermediate environment variable").
  5. Event text lives only in `untrusted.excerpt`, size-capped and hashed, and is never copied into INTENT.md or tickets except through human approval.
  6. Config is restored from the base branch (F, `docs/security.md:58-72`).
  7. Auto mode "is a review, not a boundary" (F, `:168-176`), so permissions and tokens are the boundary.
  - **E6 exit check:** a seeded injection issue from an outsider produces zero model calls and no run.
- **Secrets:**
  - Store them in GitHub secrets or the relay's secret store (F, `docs/security.md:260+`).
  - One secret per value, with derived values registered (F, GitHub secure use).
  - Never check out an untrusted head under `workflow_run` or `pull_request_target` (F).
  - `show_full_output` off (F, `docs/security.md:279+`).
  - Permissions are split by job (I):
    - **Gate:** `issues: read`, no write.
    - **Record/apply:** no model; `contents: write` used only for the state branch, plus `issues: write` for labels and the sticky comment.
    - **Classify/draft:** model; `contents: read`, `issues: read`, output only through `structured_output`.
    - **Build:** `contents: write`, `pull-requests: write`, an App token for the PR, and no merge rights until E3 policy allows.
    - `actions: read` only where CI logs are needed (F, `docs/configuration.md:110-185`).
  - Webhook secrets are never written to `.factory/` (V7, TRACKER.md:53).
- **Who may trigger work:**
  - Allowlists per source (7.4).
  - `allowed_bots` stays empty, because bots are not permission-checked (F, `docs/security.md:7-13`).
  - `allowed_non_write_users` is not used.
  - Forks are off (F, `:76-100`), and `restrict_untrusted_prs` is on (F, `:104-112`).
  - Cloud tasks act as the individual user's account (F, routines.md:65). That is an identity and audit concern for team repos.
- **Cost caps (I, using F flags):**
  - **Per run:** `--max-budget-usd` (F: a client-side estimate that "can pass the cap"; subagent spend counts; once the cap is reached, new subagents fail and background subagents stop; cli-reference.md:107; headless.md:90) and `--max-turns` (F, cli-reference.md:108).
  - **Per job:** `timeout-minutes`.
  - **Per subject:** at most N wakes per signal (the attempt budget already exists: SPINE.md:202).
  - **Per actor:** at most M signals per hour, so issue spam cannot drain the budget.
  - **Per day:** a spend ledger that the kernel sums from run records. It does not exist yet and needs its own mechanism, because `--max-budget-usd` is per run only.
  - Untrusted events cost nothing because they are gated before any model call.

---

## 9. Throughput check against the 10,000 PRs a month goal (I, with F limits)

10,000 / 30 = about 333 PRs per day, or about 14 per hour on average. Assume at least 3-5 events per PR: open, comments, CI result, evidence edits.

| Constraint | Limit (F) | Load at about 14 PRs per hour (I) | Verdict (I) |
|---|---|---|---|
| Cloud task GitHub trigger | per-task and per-account hourly caps (numbers not given); over the cap dropped | 40-70 events per hour | Not viable as the intake |
| Cloud task API fire | 30 per hour per task; 100 per hour per account | about 14+ per hour | Marginal for one account, no headroom |
| `GITHUB_TOKEN` REST | 1,000 per hour per repo | Agent runs that read issues, CI logs and post can use tens of calls each, so it can approach the limit | Use the App installation token (5,000-12,500 per hour) for agent work |
| Content creation | 80 per minute, 500 per hour | Roughly 14 PR creates plus edits | OK with sticky edits |
| Concurrent hosted jobs | Free 20 / Pro 40 / Team 60 / Enterprise 500 | 14 per hour × (build plus CI) × duration | Team or Enterprise; Free saturates if runs take about an hour (**U**: run duration at scale) |
| Actions concurrency `queue: max` | 100 pending per group | Bursts | OK, plus reconcile |
| Workflow trigger rate | 1,500 per 10 s per repo | negligible | OK |
| Jira concurrency to the relay | 20 primary per tenant and host | negligible | OK |

**(I) Conclusion:**
- The intake transport is not the bottleneck at 10k per month on Actions.
- The bottlenecks are:
  - criteria settlement: the ready queue, which CONTEXT.md:57 already names
  - runner concurrency
  - spend
- So the human-approval path (7.6) has to be cheap: one comment, one command.

---

## 10. Options ranked for a Claude Code plugin user

Criteria: durability, trust boundary, source coverage, 24/7, throughput, setup cost, maturity.

| Rank | Option | For (F/I) | Against (F/I) |
|---|---|---|---|
| **1** | **GitHub Actions only** (claude-code-action + factory plugin + kernel) | No infrastructure. GitHub-native identity and permission checks, secrets store, runners. Covers issues, issue_comment, PR, review, workflow_run, schedule and dispatch (3.1). Loads plugins (3.6). 24/7 without the user's machine. App token raises API limits | Runner checkout is ephemeral, so it needs a state branch (7.3). `schedule` can be delayed or dropped. Default concurrency cancels pending runs. Cannot receive Sentry, Linear or Slack webhooks directly (I: they POST their own body shape, while `repository_dispatch` needs a bearer token plus `{event_type, client_payload}`). API-key or OAuth billing per run |
| **2** | **Actions + small relay** (any HTTPS function) | Verifies Sentry, Linear, Jira and Slack signatures and meets 1-5 s deadlines. Persists, then forwards to `repository_dispatch` (10 top-level properties, under 64 KB or 65,535 characters). Can redeliver GitHub deliveries from the last 3 days. Needed for E5 | The user hosts and secures it, and it holds secrets. It must stamp trust, because the action does not actor-check `repository_dispatch` (F, `docs/security.md:6`) |
| **3** | **Claude Code cloud scheduled tasks** | Zero infrastructure. Schedule, API fire and GitHub triggers. The payload is wrapped as untrusted. Runs on the subscription | Research preview with a beta header. GitHub events limited to PR, Release and Issue (no comments or CI). Hourly caps that drop events. Acts as one user's account. Cron is hourly at the shortest. Plugin loading **U**. Not viable at 10k per month (section 9). Fine for a solo developer's nightly audit or reconcile |
| **4** | **Local daemon / channels / Desktop tasks / `/loop`** | No public URL with Slack Socket Mode. Local files and environment (Docker, browsers) for verification. Channels push into a live session | Channels: research preview, allowlisted plugins, session must be open, silent drop with no ack. Desktop: only while the app is open and the machine awake. `/loop`: session-scoped, 30-day expiry, no catch-up. Not 24/7. Good as a developer-side accelerator, never as the system of record |

**(I) Why Actions over a relay for v2.0:**
- The E1 exit check ("one command wires a trigger; removing it leaves nothing behind") is easiest to meet with two workflow files and a few labels.
- The E6 boundary can lean on GitHub's own permission model.
- Every GitHub signal in scope is reachable.

---

## 11. Minimum viable v2.0 intake (I)

The precondition comes from SPINE.md:448: the core loop runs first. MVI is "record, triage, ask, ready"; "wake" ships behind a switch.

1. **Setup skill (E1).** `factory:start` routes to an events step, for example `factory setup --events github`. It writes exactly:
   - `.github/workflows/factory-intake.yml`
   - `.github/workflows/factory-reconcile.yml`
   - labels `factory:asked|ready|building|parked`
   - one `events` section in `.factory/overrides.toml`

   `factory uninstall --events` removes exactly these. GitHub App setup is documented, with the Claude GitHub App or the user's own App for an installation token.
2. **Triggers:**
   - `issues: [opened, labeled]`
   - `issue_comment: [created]` (answers and `/factory approve`)
   - `workflow_run: [completed]` for the named CI workflows, filtered to `conclusion == 'failure'` on the default branch
   - `schedule` every 30 minutes, for reconcile
   - `workflow_dispatch`

   Not in v2.0: `check_run`/`check_suite` (they don't fire for Actions suites), `pull_request_review` (E4), `pull_request_target`.
3. **Gate in shell, no model, no writes:** own-event filter, then the permission API for the actor or labeler. Untrusted events are counted in the job summary and exit 0.
4. **Record:** a new kernel verb `factory signal record`, idempotent, run by a no-model job. It writes `.factory/signals/<key>.json` and commits it to the state branch under `concurrency: {group: factory-state, queue: max}`.
5. **Triage:**
   - rules first, then a model classify with `--json-schema`, `--max-turns 5` and a small `--max-budget-usd`
   - semantic dedupe by fingerprint
   - route:
     - regression with a differential confirmed by a re-run: `ready`
     - trusted feature or bug: one sticky comment with drafted examples and one question; state `asked`
     - question: reply or hand to the human
     - `/factory approve` by a writer, hash-pinned: `ready`
6. **Ready queue:**
   - When criteria settle, a no-model job writes `ticket.md` plus examples from the approved text (or the differential), runs `factory freeze` and commits the ticket to the state branch.
   - The kernel refuses the freeze unless the examples' hash matches `criteria_ref` or a differential is present (7.3).
   - `factory next` sees the ticket after a sync of the state branch, in a build job or in a developer's session.
7. **Wake (`events.wake`, default off):** `workflow_dispatch` to `factory-build.yml`, which runs claude-code-action with `/factory:start <ticket>`. It loads the plugin, uses an App token for the PR, sets `timeout-minutes` and `--max-budget-usd`, and enforces a daily cap.
8. **Evidence back:** the sticky comment is updated at each state change. On ship it carries the PR link, the verifier verdict and the examples.lock hash. On park it carries one question.
9. **Exit checks (tests, I):**
   - (a) The same issue event delivered twice gives one signal file.
   - (b) A signal file deleted, then reconciled, is restored.
   - (c) A seeded injection issue from a non-writer gives zero model calls and no run (E6).
   - (d) A comment posted by the factory triggers no work (E1).
   - (e) A CI failure on the default branch, confirmed by a re-run, gives a regression signal with `good_sha`/`bad_sha` and `ready` with no human. A flaky failure that passes on re-run does not.
   - (f) A feature issue from a writer gives one question comment, then `/factory approve` gives `ready`.
   - (g) Uninstall leaves nothing behind.
10. **v2.1 (E5):** a relay template that does verify, persist, 2xx and `repository_dispatch` for Sentry, Linear, Jira and Slack, with per-source allowlists. Also a channels adapter for local developers.

---

## 12. Open questions

- Do signal files live on a state branch, as gitignored local state, or in tracked `.factory/signals/`? Tracked history means audit, but also churn and merge noise at 10k per month.
- Should webhook origin reuse intent `source: event` (already used for loop-learned lessons, SPINE.md:151), or get a new source value?
- Should the state branch carry frozen event tickets (7.3), or should the ready queue be signal state with its own pick verb? This note picks the state branch so `factory next` stays the single pick.
- Should non-GitHub signals be mirrored into GitHub issues, so the trust, ask and evidence path is one code path? Or should Linear be a first-class tracker (E5)?
- A daily spend cap needs a kernel mechanism, a ledger summed from run records. `--max-budget-usd` is per run and approximate.
- Should E4 review-comment and CI-on-factory-PR handling defer to PR Steward or Claude Code on the web auto-fix (3.9) instead of rebuilding it?
- What is Sentry's retry policy, and is `Request-ID` stable across retries? Not documented on the pages read.
- Does `--max-budget-usd` pass through claude-code-action's `claude_args`? It should as a CLI flag, but it is not shown in the action docs.
- Do marketplace plugins load in cloud scheduled task sessions? Do edits to a comment count toward GitHub's content-creation secondary limit?
- Is `author_association` usable as a cheaper trust signal than the permission API? Not fetched. Private org membership may show as CONTRIBUTOR (**U**).
- Which headless loop done-rate unlocks `events.wake`, and on which suite: the showcase, or a seeded-issue set?
- When an approved criteria comment is edited after approval: re-ask, or keep the pinned hash and warn?

---

## 13. Sources read

**Repo:**
- docs/factory-v2/{TRACKER,ARCHITECTURE,SPINE}.md
- plugins/factory/factory_cli/{next,intent,tickets}.py
- .gitignore
- CONTEXT.md, in the plan folder
- docs/handoff/2026-12-03-swe-pro-postmortem/evidence.md
- <planning scratchpad, not committed>/pstack-dump.md

**claude-code-action**, anthropics/claude-code-action at 8691f69 (v1.0.294), fetched with `gh api`:
- README.md
- action.yml
- docs/{capabilities-and-limitations,custom-automations,experimental,security,faq,usage,configuration,solutions}.md

**Claude Code docs**, code.claude.com/docs/en/:
- routines.md
- channels.md
- channels-reference.md
- scheduled-tasks.md
- desktop-scheduled-tasks.md
- claude-code-on-the-web.md
- github-actions.md
- headless.md
- cli-reference.md
- costs.md
- pr-steward.md
- pr-steward-security.md

**GitHub docs**, docs.github.com/en/:
- actions/reference/workflows-and-actions/events-that-trigger-workflows
- actions/how-tos/write-workflows/choose-when-workflows-run/trigger-a-workflow
- actions/how-tos/write-workflows/choose-when-workflows-run/control-workflow-concurrency
- actions/concepts/security/github_token
- actions/reference/limits
- actions secure-use reference
- actions/reference/workflows-and-actions/contexts
- webhooks/using-webhooks/validating-webhook-deliveries
- webhooks/using-webhooks/best-practices-for-using-webhooks
- webhooks/using-webhooks/handling-failed-webhook-deliveries
- webhooks/testing-and-troubleshooting-webhooks/redelivering-webhooks
- webhooks/webhook-events-and-payloads
- rest/repos (create a repository dispatch event)
- rest/collaborators/collaborators
- rest/using-the-rest-api/rate-limits-for-the-rest-api

**Other vendors:**
- Sentry: docs.sentry.io/organization/integrations/integration-platform/webhooks.md, plus /issue-alerts.md and /issues.md
- Linear: linear.app/developers/webhooks
- Jira: developer.atlassian.com/cloud/jira/platform/webhooks/
- Slack: docs.slack.dev/authentication/verifying-requests-from-slack, docs.slack.dev/apis/events-api/ and docs.slack.dev/apis/events-api/using-socket-mode
