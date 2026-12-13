# Benchmark image: Claude Code CLI plus python3, pytest and git, run as a non-root user.
# Pinned: Node 22 LTS (the npm package needs Node 22 or later) and the CLI version below.
# Not --bare: the harness never passes --bare, because bare mode skips plugins, hooks and
# CLAUDE.md and ignores CLAUDE_CODE_OAUTH_TOKEN. The headless docs say bare may become the
# -p default later; re-check that when you raise CLAUDE_CODE_VERSION.
FROM node:22.12.0-bookworm-slim

# 2.1.332 for every arm: the lab protocol runs one Claude Code version across all arms.
# Re-checked on the raise (code.claude.com/docs/en/headless, 2026-12-11): --bare "will become
# the default for -p in a future release"; the page names no version where it already is.
ARG CLAUDE_CODE_VERSION=2.1.332

RUN apt-get update \
 && apt-get install -y --no-install-recommends python3 python3-pytest git ca-certificates \
 && rm -rf /var/lib/apt/lists/*

RUN npm install -g "@anthropic-ai/claude-code@${CLAUDE_CODE_VERSION}" \
 && npm cache clean --force \
 && test -x "$(npm prefix -g)/bin/claude"

RUN useradd -m -u 10001 bench \
 && mkdir -p /work /bench \
 && chown bench:bench /work /bench

ENV DISABLE_AUTOUPDATER=1 \
    PYTHONDONTWRITEBYTECODE=1

USER bench
RUN git config --global user.name bench \
 && git config --global user.email bench@example.invalid \
 && git config --global init.defaultBranch main

WORKDIR /work
CMD ["sleep", "infinity"]
