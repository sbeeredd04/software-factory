"""Shell snippets that capture a trial's patch. Kept free of Harbor imports so the tests can
run the real script against a local repository."""
from __future__ import annotations

STATE = "/installed-agent/bench"
REPO = (
    'repo=$(git -C /app rev-parse --show-toplevel 2>/dev/null '
    '|| git -C /testbed rev-parse --show-toplevel 2>/dev/null || echo /app); cd "$repo"'
)
EXCLUDE = "':(exclude).factory' ':(exclude).claude'"
# Files already untracked when the trial starts (a database dump left in the image, say) are
# not the agent's work and the fresh image already has them: they are excluded from the diff
# by literal pathspec in both arms, even if the agent changed or committed them. Built with
# POSIX `set --`, so one git call sees every pathspec in any shell.
CAPTURE = (
    f"{REPO}; mkdir -p /logs/agent; git add -A 2>/dev/null; set --; "
    f"while IFS= read -r f; do set -- \"$@\" \":(exclude,literal)$f\"; done < {STATE}/untracked_at_start; "
    f"git diff --cached --binary \"$(cat {STATE}/setup_sha)\" -- . {EXCLUDE} \"$@\" > /logs/agent/model.patch; "
    "git reset -q 2>/dev/null; wc -c < /logs/agent/model.patch"
)
