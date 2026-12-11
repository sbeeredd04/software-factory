In flags.py, `resolve` lets a user's setting beat the team's, and the team's beat the org's, and
falls back to `DEFAULTS`. Please add `source(flag, org, team, user)` to flags.py that returns which
layer the effective value comes from: `"user"`, `"team"`, `"org"` or `"default"`.
