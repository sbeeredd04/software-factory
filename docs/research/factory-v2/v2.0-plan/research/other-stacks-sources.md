# other-stacks (continued): unreachable sources and method

Part two of [other-stacks.md](other-stacks.md), split to keep each file under 800 lines.

## 7. Unreachable or unverified sources

- https://kiro.dev/docs/specs/concepts returned 404. I used https://kiro.dev/docs/specs/ instead.
- https://ghuntley.com/ralph/: the full article is newsletter-gated (how-to-ralph-wiggum README.md:37). Only the public portion was read.
- The superpowers-evals repository was not read.
- The github MCP server was down (HTTP 401, expired credential); the gh CLI was used instead.
- Search-summary-only items, primary page not fetched:
  - Factory's later Terminal-Bench 65.2% / $4.73 figure;
  - the OpenHands Index dataset and the openhands-index-results repo;
  - GitHub's 2026-02-19 usage-metrics changelog;
  - the gh-aw community merge-rate analyses;
  - arXiv 2602.08915 (AIDev, 7,156 agent PRs);
  - the OpenHands `.agents/skills/` location.
- Devin session limits and ACU documentation: no page found.
- Kiro spec file location (`.kiro/specs/`) and `.github/copilot-instructions.md`: not checked this session.

## 8. Method and cleanup

- Repo files came from `gh api repos/<r>/contents/<path>?ref=<sha>` at the SHAs listed at the top. Every cited line was re-read at those SHAs on 2026-12-04:
  - superpowers: README.md, skills/{brainstorming,writing-plans,subagent-driven-development,verification-before-completion}/SKILL.md, references/fix-loop.md, docs/testing.md and the 2026-07-06 eval-results spec;
  - spec-kit: README.md, templates/spec-template.md, templates/commands/{converge,checklist,analyze}.md and docs/how-to/{persisting,evolving}-specs.md;
  - agent-os: CHANGELOG.md, commands/agent-os/{shape-spec,discover-standards}.md;
  - HRW: README.md, files/loop.sh and files/PROMPT_build.md;
  - SNK: ralph.sh, prompt.md and prd.json.example;
  - RLP: README.md.
  
  The superpowers references/cannot-verify.md and resuming.md files were read earlier but are not cited.
- Vendor pages came from WebFetch on 2026-12-04, following redirects:
  - docs.factory.ai to docs.factory.com;
  - factory.ai to factory.com;
  - cursor.com/docs to docs.grok.com;
  - cognition.ai to cognition.com.
- Nothing was cloned, installed or run locally. No containers or background jobs were started, so there is nothing to clean up.
