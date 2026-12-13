# Model-read audit prompts (frozen 2026-12-13T13:49:11.732Z, before any run)

Hypothesis H43: a model reading whole files finds noise comments and stale docs better than the kernel's pattern rules (bar: recall >= 0.8 per kind on the held-out set).

## Hashes (sha256 of the exact bytes fed on stdin)

```
a78ca299b8dca5b146b7484791ecf4ac0ee7225ea5dc29772baa5fea8ba27705  comments.txt
cedce4ccfc9a300b50b740d9823fcd183ff78abd08015fba7f937cb6d3f05d12  docs.txt
b96efd3de1149abd6a34cfad14c6ece058aac0a236dac0c6110e4f843ee42c53  deadcode.txt
```

Files: /private/tmp/claude-501/s/920867281542/scratchpad/audit-model/prompts/{comments,docs,deadcode}.txt

## Run protocol

- Image localhost/factory-bench:dev (claude 2.1.332, no ~/.claude config, no plugins). One fresh container per run, named audit-model-<repo>-<kind>-s<seed>, --rm, removed in a finally.
- Repo copy: `git archive HEAD` of each repo in audit-blind2/repos (tracked files only, no .git), extracted to audit-model/work/<repo>-<kind>-s<seed>/, docker cp to /work/repo, chown bench. Only that repo enters the container.
- Auth: only CLAUDE_CODE_OAUTH_TOKEN, read shell-side from software-factory-v2/.env, passed with --env by name.
- Command (prompt on stdin, cwd /work/repo): `claude -p --output-format json --model claude-sonnet-5-5 --permission-mode dontAsk --allowedTools Read,Glob,Grep --disallowedTools Bash,Edit,Write,NotebookEdit,WebFetch,WebSearch,Task --max-turns 80 --max-budget-usd 1.50 --no-session-persistence --strict-mcp-config`
- Seeds 1 and 2 are two independent runs of the same prompt (sampling variance; no seed flag exists).
- Order: comments and docs for both seeds first, deadcode last. Stop starting runs once summed total_cost_usd reaches $13.

## Conversion rule (pre-registered)

- Parse the result text: take the outermost JSON array (a code fence around it is tolerated).
- Each item: path = file with any leading "./" or "/work/repo/" stripped; line = int(line); rule, summary kept.
- confidence "doubt" -> doubt[]; every other confidence (high, medium, low, missing) -> findings[].
- Written to audit-blind2/raw/model-s<seed>/<repo>.<kind>.json as {"findings": [...], "doubt": [...]}.

## Failure rule (pre-registered)

- A run that returns is_error, hits max turns or budget, or has no parseable array is FAILED. It is retried once with the same prompt. If the retry fails too, it is recorded as failed and scored as {"findings": [], "doubt": []}, and listed as failed in RESULTS.md (never silently).

## Scoring

audit-blind2/score.py, unchanged match rules (+-2 lines, same path, bar 0.8), via an additive --raw flag that reads the raw files instead of invoking factory. Outputs hashed into audit-model/OUTPUTS.sha256 before the scorer runs.
