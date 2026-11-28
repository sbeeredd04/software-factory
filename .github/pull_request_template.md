<!--
Pull requests target the integration branch `dev`. Never push or merge directly to `main`,
and never force-push.
-->

## Summary

<!-- What changed, and why. One or two sentences. Name the plugins touched: factory,
factory-ship, factory-bugs, factory-design. -->

## Verification

<!-- List every command you ran with its exit code and the relevant output. If a check was not
run, say so plainly. -->

- [ ] `bash scripts/check.sh` passes, with its summary pasted below
- [ ] Anything that needs Claude Code (plugin install, `claude plugin validate`, plugin evals,
      hooks in a live session) is marked unverified, not claimed

## Change safety

- [ ] The diff contains no secrets, credentials, personal names, emails or home-directory paths
- [ ] Project state in `.factory/` changes only through the `factory` CLI
- [ ] The core plugin does not import or name a module

## Review

- [ ] Reviewed by someone other than the author

## Target branch

- [ ] This pull request targets `dev`, not `main`

## Evidence

<!-- Paste or link evidence here: CI run, test output, transcripts. -->
