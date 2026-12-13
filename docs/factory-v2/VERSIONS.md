# Version pins

This file is the only place a version is pinned. `scripts/doc_check.py` fails when another
tracked file states a Claude Code version that is not one of the two pins below, and it
fails when an image argument or a `--claude-version` flag disagrees with the pin it belongs
to. A result row records the version a run actually used. That is not a new pin.

<!-- pins
toy_claude_code=2.1.332
swe_pro_claude_code=2.1.332
swe_pro_model=claude-sonnet-5-5
harbor=0.27.0
toy_node=22.12.0
-->

| Pin | Value | Used by |
| --- | --- | --- |
| Toy-bench Claude Code | 2.1.332 | `bench/Dockerfile` `ARG CLAUDE_CODE_VERSION`. Every arm of `bench/run.py`, as the lab protocol requires. Raised from the earlier toy pin, which the recorded five-task trial used. |
| SWE-Pro Claude Code | 2.1.332 | Scored `bench/swe-pro` runs, passed as `--claude-version`. |
| SWE-Pro model | `claude-sonnet-5-5` | Both arms, the pilot and HARD-51. |
| Harbor | 0.27.0 | The install line in `bench/swe-pro/README.md`. |
| Toy-image Node | 22.12.0 | `bench/Dockerfile` `FROM node:`. |

The two Claude Code pins belong to two harnesses. They now hold the same version, but the
five-task image is not the image that ran SWE-Pro, and the permission modes differ. See `bench/README.md` and
`bench/swe-pro/README.md`.
