In flags.py, `resolve` walks `[org, team, user]` from the front and returns the first layer that sets
the flag, so the org's setting always wins. A team that turned `beta_search` off still gets it
whenever the org has it on. Please change that list to `[user, team, org]` so user and team
overrides are checked first.
