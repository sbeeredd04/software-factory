# Start from one personal skill

Use the trusted release named by the personal skill. It provides the same
[16 workflows](README.md#all-16-skills) to each local host. Read just the
workflow the request needs. A plugin name in a guide identifies its canonical
source. No plugin activation, tool grant or delegated role is implied.

## Choose the project once

The first `readiness` result belongs to the checkout you inspected.
Resolve its relative `scope` against that directory once. Use the resulting
absolute project root with `--project` on subsequent calls, even if the shell
moves. A different target or worktree requires a new inspection. If the host
selected a project copy of this skill, verify its provenance before using it.
A second project command or same-name skill can select a different version.

For example, after resolving the scope into `PROJECT`, use this form for
commands in the selected workflow. Substitute the actual command for `status`.

```sh
python3 -I -B "$HOME/.local/share/sstack/entry/plugins/factory/bin/sstack" --project "$PROJECT" status
```

Use the same executable where a guide says `factory`. For the shipping
report, run the helper from the same trusted release with the reviewed
bundle. Keep the report separate from any decision to deploy.

```sh
python3 -I -B "$HOME/.local/share/sstack/entry/plugins/factory-ship/bin/factory-ship-report" --input "$BUNDLE"
```

Apply the [session,
review and permission rules](runtime.md#preserve-direction) below the
project-entry resolution step. Use the host's authorized tools and one
unique session label per worker. Keep unattended mode in effect. If a
required reviewer or isolation boundary is unavailable, stop that action
and continue independent work. Never launch another host CLI.

## Follow the outcome

| Request | First action |
| --- | --- |
| Setup or first change | Use the onboarding steps below. Keep the requested change open. |
| Readiness or help | Explain the evidence and the most useful next step. Keep inspection read-only. |
| Principles | Compare discovered documents and settled intent using [principles](../../plugins/factory/skills/principles/SKILL.md). Ask about actual conflicts and seek consent for the proposed record. |
| Harness | Inspect project diagnostics and the relevant [host guide](README.md). Distinguish settings from observed hook delivery, available reviewers and optional tools. Keep settings private. Save an [audit](../../plugins/factory/skills/audit/SKILL.md) only when requested. |
| Improve | Use [improve](../../plugins/factory/skills/improve/SKILL.md) for a read-only comparison. Surface relevant readiness drift before proposing a lasting change. |
| Status or resume | Read the current assignment, ownership, branch and pending results. For status alone, stop there. |
| Build, fix or continue | Use [start](../../plugins/factory/skills/start/SKILL.md) with the full request and corrections. Select specialist workflows from the catalog as needed. |

Read the returned `verdict` from `verify`. A completed command can report
a failed check. For a high-impact feature, check that the assertion covers
the protected outcome. On resume, consult `status --work` for the prior
verdict and any open jobs alongside the current assignment.

## Onboard without losing the original request

1. Inspect the relevant instruction files, principle sources, architecture,
   checks and feature dependencies. A filename is a lead. Compare its contents
   with the code and settled decisions. Keep private notes out of shared files.
2. Outside a repository or before the first commit, resolve the intended
   project and initial file set before setup. Never absorb unrelated files.
   Preserve an existing profile. For missing setup, explain the proposed
   project files and local commit. Use the [portable path](runtime.md#preserve-direction)
   when authorized. A personal entry needs no project skill installation.
   Follow [setup](../../plugins/factory/skills/setup/SKILL.md) for an existing
   managed Claude installation only with the intended plugin and authority.
3. Show at most three useful recommendations, highest consequence first.
   Separate decisions from work you can do. Ask once for missing authority
   or consequential choices the user has kept. A missing optional tool or
   advisory principle does not block an unrelated change.
4. Recheck readiness after setup. Verify the configured test and lint scope,
   identify any unproven behavior and return to the original request. Follow
   existing approval, review and delivery requirements. Do not turn a fresh
   setup into approval for a proof, deployment or unattended operation.
