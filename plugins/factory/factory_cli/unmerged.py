"""Verified work that is not merged yet: where it is, where the next run starts, and where a run's own change does.

A second ask usually builds on the first. Until somebody merges it, verified work is on its run's branch and nowhere
else, so a run begun there starts from it, and begin and seal name the tickets whose work a tree holds. One function says
where the verified work of a run is (work): the commit that passed, which its branch may have left behind, and whether the
shared branch holds it. That is asked in one place (has), by merging, so a rebase and a squash count, also the squash of a
later run that went on from this one, and the server's answer does: begin asks the remote for its shared branches first. One says on which branch a run is, or where the follow-up of a struck
line begins (begins), and begin, strike, next and the refusal that names a lane all ask it. A branch also takes others' work
in while its run is open. That is not the run's change, so verify and the tier start after it (own_start).
"""

from __future__ import annotations

import os
import re
import shlex
import subprocess

from factory_cli import assume, binding, config, project, runs, setup_commit, status_line, tickets
from factory_cli.common import Context, FactoryError, worktrees

VERIFIED = ("integrate", "report", "done")  # the phases only a passed verify leads to
LOOK_BACK = 50  # the shared branch's commits since the fork that are asked whether one of them held the work
_SHA = re.compile(r"[0-9a-fA-F]{4,64}\Z")
# Who made a joined commit, and when: always the same, so asking again gives the same commit.
_JOINER = {f"GIT_{who}_{what}": said for who in ("AUTHOR", "COMMITTER")
           for what, said in (("NAME", "factory"), ("EMAIL", "factory"), ("DATE", "2000-01-01T00:00:00Z"))}


def _git(ctx: Context, *args: str, env: dict[str, str] | None = None, given: str | None = None) -> subprocess.CompletedProcess[str]:
    return subprocess.run(["git", "-C", str(ctx.project), *args], capture_output=True, text=True, errors="surrogateescape",
                          check=False, env=env, input=given)


def _tip(ctx: Context, ref: str) -> str | None:
    return _git(ctx, "rev-parse", "--verify", "--quiet", f"{ref}^{{commit}}").stdout.strip() or None


def _names(ctx: Context, tips: setup_commit.Branches | None = None) -> list[str]:
    """The branches no run works on: the integration branch, then those the repository may start from."""
    return list(dict.fromkeys(filter(None, (config.load(ctx)["run"].get("integration_branch"), *setup_commit.trunks(ctx, tips)))))


def checked_out(ctx: Context) -> str:
    """The branch checked out here; empty on a detached HEAD."""
    return _git(ctx, "branch", "--show-current").stdout.strip()


def branch_tip(ctx: Context, branch: object) -> str | None:
    """The commit of a branch: here, else on the remote, from where begin brings it back."""
    here = _tip(ctx, f"refs/heads/{branch}")
    if here:
        return here
    remote = setup_commit.remote(ctx)
    return _tip(ctx, f"refs/remotes/{remote}/{branch}") if remote else None


def require_branch(ctx: Context, record: dict) -> None:
    """Refuse unless the run's branch is checked out: the checks run on this tree, and the report names that branch. The
    step it names is one that works: a branch is checked out in one place, and one that was renamed or deleted is gone."""
    here, mine = checked_out(ctx), str(record.get("branch"))
    if here == mine:
        return
    there, remote = elsewhere(ctx, mine), setup_commit.remote(ctx)
    if there:
        step = f"that branch is checked out in another checkout: cd {shlex.quote(there)}, then run the command again"
    elif _tip(ctx, f"refs/heads/{mine}"):
        step = f"git switch {mine}, then run the command again"
    elif branch_tip(ctx, mine):
        step = f"git switch -c {mine} {remote}/{mine}, then run the command again"
    else:
        at = next((commit for commit in reversed(bound(record)) if _tip(ctx, commit)), None)
        step = "no branch of that name is left, here or on the remote. " + (
            f"The commit that passed is still here: git switch -c {mine} {at[:12]}, then run the command again" if at else
            f"If this checkout holds the run's work, git switch -c {mine}, then run the command again")
    raise FactoryError("wrong_branch", f"this checkout is on '{here or 'a detached HEAD'}', not on '{mine}', the branch of "
                       f"run '{record.get('ticket')}'; {step}")


def require_ticket(ctx: Context, ticket: str) -> None:
    """Refuse to work or judge a run by less than its ticket: the lane is read from ticket.md and the frozen examples bind
    through examples.lock. Where the tree lacks one of them and a branch holds it, say which."""
    folder, home = tickets.ticket_dir(ctx, ticket), ctx.home or ctx.project
    lacking = [name for name in (tickets.TICKET_FILE, tickets.LOCK_NAME) if not (folder / name).is_file()]
    if not lacking:
        return
    place = folder.relative_to(home).as_posix()
    refs = _git(ctx, "for-each-ref", "--format=%(refname)", "refs/heads", "refs/remotes").stdout.split()
    asked = [(name, ref.split("/", 2)[2]) for name in lacking for ref in refs]
    said = _git(ctx, "cat-file", "--batch-check", given="".join(f"{ref}:./{place}/{name}\n" for name, ref in asked))
    for (name, ref), answer in zip(asked, said.stdout.splitlines()):
        if not answer.endswith("missing"):
            back = shlex.join(["git", "-C", str(home), "restore", "--source", ref, "--", place])
            raise FactoryError("ticket_missing", f"{name} of run '{ticket}' is not in this tree, and branch {ref} holds it. "
                               f"Bring it back with `{back}`, then run the command again")


def refresh(ctx: Context, *also: str) -> None:
    """What the remote's shared branches hold now, and the branches also named, best effort: without an answer the last
    fetch counts. One the server no longer has is forgotten here too, as git fetch --prune does."""
    known = setup_commit.remotes(ctx)
    remote = setup_commit.remote(ctx, known)
    if not remote:
        return
    names = [*_names(ctx, setup_commit.branches(ctx, known)), *also]
    answer = setup_commit.from_remote(ctx, "ls-remote", remote, *(f"refs/heads/{name}" for name in names))
    if answer is None:
        return
    there = [name for name in names if f"\trefs/heads/{name}\n" in answer]
    for name in set(names).difference(there):
        _git(ctx, "update-ref", "-d", f"refs/remotes/{remote}/{name}")
    if there:
        setup_commit.from_remote(ctx, "fetch", "--quiet", remote, *(f"+refs/heads/{name}:refs/remotes/{remote}/{name}" for name in there))


def holds(ctx: Context, commit: str, older: str) -> bool:
    return _git(ctx, "merge-base", "--is-ancestor", older, commit).returncode == 0


def _named(ctx: Context) -> str | None:
    """The integration branch the director's file names; None when it names none or cannot be read."""
    try:
        run = config.director_table(ctx).get("run")
    except FactoryError:
        return None
    return run.get("integration_branch") if isinstance(run, dict) else None


def merged(ctx: Context, into: str, commit: str) -> bool:
    """True when into holds the work of commit: merging it in changes nothing, at into's tip or at one of its commits
    since the two forked that touch the same files, newest first. So the same commits made again (a rebase) and their sum
    as one (a squash) count, also when into went on in those files afterwards; a merge that changed the work does not."""
    if holds(ctx, into, commit):
        return True
    fork = _git(ctx, "merge-base", into, commit).stdout.strip()
    if not fork:
        return False
    if fork == into:
        # With no commits on the receiving side, a fast-forward leaves it unchanged only for equal trees.
        trees = _git(ctx, "rev-parse", "--revs-only", "--end-of-options", f"{into}^{{tree}}", f"{commit}^{{tree}}")
        pair = trees.stdout.splitlines()
        if not trees.returncode and len(pair) == 2:
            return pair[0] == pair[1]
    paths = _git(ctx, "diff", "--name-only", "--no-renames", "-z", fork, commit).stdout.split("\0")
    asked = "\n".join([f"{fork}..{into}", "--", *(f":(top,literal){path}" for path in paths if path)])
    since = _git(ctx, "log", f"--max-count={LOOK_BACK}", "--format=%H %T", "--stdin", given=asked).stdout.splitlines()
    tip = _git(ctx, "log", "-1", "--format=%H %T", into).stdout.strip()
    return any(_git(ctx, "merge-tree", "--write-tree", "--no-messages", at, commit).stdout.strip() == tree
               for at, tree in dict(line.split() for line in (tip, *since)).items())


def shared(ctx: Context, tips: setup_commit.Branches | None = None) -> tuple[str, str] | None:
    """(name, tip) of the branch finished work goes into, here or on the remote, whichever is further: the integration branch,
    else the one the repository starts from. Once the remote has one of them, a branch that is only here does not count, since
    no pull request can go into it, unless the director's file names it. refresh() first for the server's own answer."""
    tips = tips or setup_commit.branches(ctx)
    here, there, _head = tips
    names = _names(ctx, tips)
    remote = any(name in there for name in names)
    for name in names:
        mine, theirs = here.get(name), there.get(name)
        if theirs or (mine and (not remote or name == _named(ctx))):
            return name, theirs if theirs and (not mine or mine == theirs or holds(ctx, theirs, mine)) else mine
    return None


def into(ctx: Context, tips: setup_commit.Branches | None = None) -> tuple[str, str | None]:
    """shared() for the commands that act on the answer: preflight, the guard and landing. While no such branch exists it is
    the integration branch by name, with no tip. Refused (corrupt_grants) while the director's file cannot be read: no branch
    is safe to assume then."""
    named = config.integration_branch(ctx)
    return shared(ctx, tips) or (named, None)


def lands(ctx: Context, tips: setup_commit.Branches | None = None) -> bool:
    """The kernel merges finished work itself: only into an integration branch. Where the branch the repository starts
    from stands in for one, a person merges; a run ends with the work on its branch, or as a pull request ready to merge.
    Never raises: while the director's file cannot be read the answer is yes, and the commands that merge refuse on their
    own (corrupt_grants)."""
    named, found = config.load(ctx)["run"].get("integration_branch"), shared(ctx, tips)
    return not named or (bool(found) and found[0] == named)


def lane_start(ctx: Context, ticket: str, after: list[str] | None = None) -> str:
    """What a new lane is cut from: the work of the tickets that this one comes after, as begin has it; else the branch
    finished work goes into, by name when its tip is here, else that commit. Where that lacks the set-up, begin would refuse
    the lane, so it starts where the run in this checkout was cut, else at HEAD."""
    named, found = below(ctx, ticket, after or tickets.meta(ctx, ticket)["after"]), shared(ctx)
    if named:
        return named
    if not found or setup_commit.lost(ctx, found[1]):
        here = on(ctx, "", checked_out(ctx))
        return str(here["base_sha"]) if here else _tip(ctx, "HEAD") or "HEAD"
    return found[0] if _tip(ctx, f"refs/heads/{found[0]}") == found[1] else found[1]


def _begun(record: dict) -> str:
    return next((str(e.get("at", "")) for e in record.get("history") or [] if e.get("event") == "created"), "")


SAW = ("report", "landed", "pr_opened", "merge_ready", "ci_pending", "check_rerun", "merge_queued")  # each names a commit seal or land bound


def bound(record: dict) -> list[str]:
    """The commits that the latest pass was seen to cover, oldest first: seal and land check the patch at a commit against
    the verdict before they name it in the record."""
    history = record.get("history") or []
    told = [e.get("detail") for e in history[runs._last_pass(history) + 1:] if e.get("event") in SAW]
    return list(filter(None, (said.get("head") or said.get("lane_head") for said in told if isinstance(said, dict))))


def _pass_candidates(record: dict, here: dict[str, str]) -> tuple[list[str], bool]:
    """Possible commits in preference order, and whether they still need patch proof."""
    if record.get("phase") not in VERIFIED:
        return [], False
    seen = bound(record)
    if seen:
        return seen[-1:], False
    tip = here.get(str(record.get("branch")))
    verdict = binding.latest(record)
    if not isinstance(verdict, dict):
        # Keep legacy branch inventories. A recorded verdict requires its evidence.
        return ([tip] if tip and not record.get("history") else []), False
    choices = (tip, verdict.get("head"))
    return list(dict.fromkeys(c for c in choices if isinstance(c, str) and _SHA.fullmatch(c))), True


def _passed(ctx: Context, record: dict, here: dict[str, str]) -> str | None:
    """Prefer the commit seal or land checked. Before that, verify may have judged a draft: neither the
    current tip nor HEAD at verify proves which patch passed. Compare each commit to the recorded patch."""
    choices, needs_proof = _pass_candidates(record, here)
    for commit in choices:
        if not needs_proof:
            return commit
        try:
            # Identify the historical patch and lock, independent of today's project checks.
            binding.check(ctx, record, commit, already_merged=True)
        except FactoryError as exc:
            if exc.code not in ("patch_changed", "unbound_verdict", "git_failed"):
                raise
        else:
            return commit
    return None


def on(ctx: Context, ticket: str, branch: str | None, *, records: list[dict] | None = None) -> dict | None:
    """The latest run of another ticket on this branch; on a detached HEAD, the latest whose branch or verified work ends
    at the commit checked out. None when it is no other run's."""
    if records is None:
        records = runs.list_runs(ctx)
    others = [record for record in records if record.get("ticket") != ticket]
    if not others:
        return None
    if branch:
        found = [record for record in others if record.get("branch") == branch]
    else:
        here, at = setup_commit.branches(ctx)[0], _tip(ctx, "HEAD")
        if not at:
            return None

        def matches(record: dict) -> bool:
            if here.get(str(record.get("branch"))) == at:
                return True
            if record.get("phase") not in VERIFIED:
                return False
            seen = bound(record)
            if seen:
                return seen[-1] == at
            # A later tip can hold the same patch. Check the commit at verify on its own.
            verdict = binding.latest(record)
            return isinstance(verdict, dict) and verdict.get("head") == at and _passed(ctx, record, {}) == at

        found = [record for record in others if matches(record)]
    return max(found, key=_begun, default=None)


def _checkouts(ctx: Context) -> dict[str, str]:
    """{branch: the project in the checkout that has it checked out}, over the main checkout and every lane."""
    return {branch: str(place) for place, branch in worktrees(ctx.project) if branch}


def elsewhere(ctx: Context, branch: object) -> str | None:
    """The project in the other checkout that has branch checked out, where there is one: git lets no second one have it."""
    there = _checkouts(ctx).get(str(branch))
    return there if there and os.path.realpath(there) != os.path.realpath(ctx.project) else None


def _left(ctx: Context, record: dict, here: dict[str, str], asking: object) -> str | None:
    """Where a run that was given up left commits of its own: at the tip of its branch, else at the commit its last pass
    saw. None for any other run, and for one that left none. The branch of the run that asks tells nothing: its tip is that
    run's own."""
    if record.get("phase") != "closed":
        return None
    history, branch = record.get("history") or [], str(record.get("branch"))
    seen = [(e.get("detail") or {}).get("binding") or {} for e in history[runs._last_pass(history):][:1]]
    tip = (here.get(branch) if branch != asking else None) or next((bound.get("head") for bound in seen), None)
    return tip if tip and _tip(ctx, tip) and not holds(ctx, str(record.get("base_sha")), tip) else None


def _beyond(ctx: Context, commit: str, shas: set[str]) -> set[str]:
    """Those of the commits that hold commit, asked at once."""
    if not shas:
        return set()
    real = set(_git(ctx, "rev-list", "--no-walk", "--ignore-missing", "--stdin", given="\n".join(shas)).stdout.split())
    path = _git(ctx, "rev-list", "--ancestry-path", "--stdin", given="\n".join([*real, f"^{commit}"])) if real else None
    return real.intersection(path.stdout.split()) if path and path.returncode == 0 else set()


def has(ctx: Context, into: str, commit: str, tips: setup_commit.Branches | None = None, *,
        compared: dict[tuple[str, str], bool] | None = None) -> bool:
    """Whether the shared branch holds the work of the run that passed at commit, asked here and nowhere else: merging
    that commit in changes nothing (merged), or the branch holds a later verified commit that contains it. The follow-up of
    a struck line and the next ask go on from a run's commit, so a squash of their branch carries later edits of the same
    files, and the older commit alone no longer merges clean."""
    def included(sha: str) -> bool:
        if compared is None or len(sha) != len(into) or not _SHA.fullmatch(sha):
            return merged(ctx, into, sha)
        key = (into, sha)
        if key not in compared:
            compared[key] = merged(ctx, into, sha)
        return compared[key]

    if included(commit):
        return True
    here = (tips or setup_commit.branches(ctx))[0]
    choices = [(record, _pass_candidates(record, here)[0]) for record in runs.list_runs(ctx)]
    possible = {sha for _, commits in choices for sha in commits} - {commit}
    # rev-list expands abbreviations. Keep Git's resolution of older inventories in that case.
    width = len(next(iter(here.values()), ""))
    if any(len(sha) != width or not re.fullmatch(r"[0-9a-f]+", sha) for sha in possible):
        later = {_passed(ctx, record, here) for record, _ in choices} - {commit, None}
        return any(included(other) for other in _beyond(ctx, commit, later))
    beyond = _beyond(ctx, commit, possible)
    passed = {_passed(ctx, record, here) for record, commits in choices if not beyond.isdisjoint(commits)}
    return any(included(other) for other in beyond.intersection(passed))


def work(ctx: Context, record: dict | None, left: str | None = None, *, tips: setup_commit.Branches | None = None,
         compared: dict[tuple[str, str], bool] | None = None) -> dict | None:
    """Where the verified work of a run is: {ticket, commit, branch, worktree, merged}. commit is the one that passed,
    not what the branch points to now; worktree is the checkout that has the branch checked out, if one has; merged says
    that the shared branch holds the work (has). None for a run with no verified work, or whose commit git no longer has.
    left: the commit that a run which was given up left (_left); then the answer says given_up."""
    if not record:
        return None
    tips = tips or setup_commit.branches(ctx)
    commit = left or _passed(ctx, record, tips[0])
    if not commit or not _tip(ctx, commit):
        return None
    into, branch = shared(ctx, tips), record.get("branch")
    return {"ticket": record["ticket"], "commit": commit, "branch": branch, "worktree": _checkouts(ctx).get(str(branch)),
            "merged": bool(into) and has(ctx, into[1], commit, tips, compared=compared), **({"given_up": True} if left else {})}


def follows(ctx: Context, ticket: str, *, records: list[dict] | None = None) -> dict | None:
    """The run whose struck line ticket takes back: strike names the follow-up on that run's record."""
    if records is None:
        records = runs.list_runs(ctx)
    return next((record for record in records for event in record.get("history") or []
                 if event.get("event") == assume.STRUCK and (event.get("detail") or {}).get("ticket") == ticket), None)


def begins(ctx: Context, ticket: str) -> tuple[str | None, str | None]:
    """(branch, commit) of the run of ticket, or where a new one is to begin. A run that exists is on its branch. The
    follow-up of a struck line begins where the struck work is: on that run's branch, and so in its pull request, until
    the shared branch holds the work, then on a branch of its own from the shared branch's tip. A new run whose branch
    another checkout pushed goes on from there (pushed). (None, None) for any other new run: begin picks by what is checked
    out. refresh() first for the server's answer."""
    record = runs.load(ctx, ticket)
    if record:
        return record.get("branch"), branch_tip(ctx, record.get("branch"))
    done = work(ctx, follows(ctx, ticket))
    if not done:
        return (pushed(ctx, ticket) or (None, None))[:2]
    if done["merged"]:
        return f"factory/{ticket}", shared(ctx)[1]
    return done["branch"], branch_tip(ctx, done["branch"]) or done["commit"]


def pushed(ctx: Context, ticket: str) -> tuple[str, str, dict] | None:
    """(branch, tip, {branch, commits}) when the branch a new run of ticket would get, factory/<id>, is only on the remote
    and holds commits the shared branch lacks: another checkout pushed work for this ticket. A second branch of that name,
    cut here, could never be pushed without force, so the run goes on from the remote's. commits counts what was there."""
    name, remote = f"factory/{ticket}", setup_commit.remote(ctx)
    if not remote or _tip(ctx, f"refs/heads/{name}"):
        return None
    tip = _tip(ctx, f"refs/remotes/{remote}/{name}")
    if not tip:
        return None
    into = shared(ctx)
    if into and holds(ctx, into[1], tip):
        return None
    count = _git(ctx, "rev-list", "--count", tip, *([f"^{into[1]}"] if into else [])).stdout.strip()
    return name, tip, {"branch": f"{remote}/{name}", "commits": int(count or 0)}


def begin_step(ctx: Context, ticket: str, session: str | None, branch: str | None = None) -> str:
    """The command that begins ticket, or takes its run up again. begin finds the branch itself (begins), unless the
    caller knows it; where another checkout has that one checked out, the command is run there."""
    there = elsewhere(ctx, branch or begins(ctx, ticket)[0])
    return (f"cd {shlex.quote(there)} && " if there else "") + f"{ctx.prog} begin {ticket} {project.session_arg(session)}"


def _within(ctx: Context, commit: str, shas: set[str]) -> set[str]:
    """Those of the commits that commit holds, asked at once: a project has as many as it had runs."""
    if not shas:
        return set()
    real = set(_git(ctx, "rev-list", "--no-walk", "--ignore-missing", "--stdin", given="\n".join(shas)).stdout.split())
    beyond = _git(ctx, "rev-list", "--stdin", given="\n".join([*real, f"^{commit}"])) if real else None
    return real.difference(beyond.stdout.split()) if beyond and beyond.returncode == 0 else set()


def _held(ctx: Context, ticket: str, commit: str, given_up: bool = False, *,
          tips: setup_commit.Branches | None = None, records: list[dict] | None = None) -> list[dict]:
    """work() of the other tickets whose verified work commit holds and the shared branch does not, oldest first. With
    given_up, also what a run that was given up left there (_left): nobody answers for that work."""
    runs_ = sorted(runs.list_runs(ctx) if records is None else records, key=_begun)
    others = [record for record in runs_ if record.get("ticket") != ticket]
    if not others:
        return []
    tips = tips or setup_commit.branches(ctx)
    here, mine = tips[0], next((r.get("branch") for r in runs_ if r.get("ticket") == ticket), None)
    left = {record["ticket"]: _left(ctx, record, here, mine) if given_up else None for record in others}
    choices = {record["ticket"]: _pass_candidates(record, here)[0] for record in others}
    possible = {sha for commits in choices.values() for sha in commits}
    inside = _within(ctx, commit, possible.union(filter(None, left.values())))
    into = shared(ctx, tips) if inside else None
    apart = inside - _within(ctx, into[1], inside) if into else inside  # less what the shared branch has as it is
    # The branch tip may outrank a matching older head. Let work check the whole run before crediting either.
    # Earlier runs can share later commits. Reuse only the Git comparison within this one inventory.
    compared: dict[tuple[str, str], bool] = {}
    found = [work(ctx, record, left[record["ticket"]], tips=tips, compared=compared) for record in others
             if left[record["ticket"]] in apart or not apart.isdisjoint(choices[record["ticket"]])]
    return [where for where in found if where and where["commit"] in apart and not where["merged"]]


def held(ctx: Context, ticket: str, commit: str, *, records: list[dict] | None = None) -> list[dict]:
    """[{ticket, branch}] of the other tickets' work that commit holds and the shared branch does not, oldest first:
    verified work, and with given_up: true the commits of a run that was given up, so that nobody merges them unannounced."""
    return [{key: where[key] for key in ("ticket", "branch", "given_up") if key in where} for where in _held(ctx, ticket, commit, True, records=records)]


def _joined(ctx: Context, one: str, two: str) -> str:
    """A commit that holds the work of both, only to compare with: no branch names it. Where the two conflict, two's lines
    stand, and a file that only one of them still has stays. two itself when this git cannot merge that way."""
    for favour in ((), ("-X", "theirs")):  # an older git joins what does not conflict, and knows no -X here
        tree = _git(ctx, "merge-tree", "--write-tree", "--no-messages", *favour, one, two)
        if tree.returncode == 0 or (favour and tree.returncode == 1):
            made = _git(ctx, "commit-tree", tree.stdout.split()[0], "-p", one, "-p", two, "-m", "what a run starts from",
                        env={**os.environ, **_JOINER})
            return made.stdout.strip() or two
    return two


def _shared_refs(ctx: Context, mine: object, remotes: list[str], tips: setup_commit.Branches) -> list[str]:
    """Every shared branch, here and on each remote: a fork takes work in from a remote that is not the one it pushes to."""
    places = ("refs/heads", *(f"refs/remotes/{name}" for name in remotes))
    return [f"{place}/{name}" for name in _names(ctx, tips) if name != mine for place in places]


def own_start(ctx: Context, record: dict, tip: str | None = None) -> str:
    """The commit this run's own change starts from: the one it was cut from, with all that its branch took in since, by a
    merge or a rebase, from a shared branch or another ticket's verified work. Whoever landed that answers for it. Where
    the two conflict, what was taken in stands (_joined): a test that others landed earns this run no pass, and a file that
    only they changed is none of its own. Only the run's own branch takes work in: while any other one is checked out the
    change starts where the run was cut, unless the caller names the tip to ask about."""
    start, mine = str(record.get("base_sha")), record.get("branch")
    if not _SHA.match(start):
        raise FactoryError("invalid_base", f"run '{record.get('ticket')}' has no valid hex base_sha; recreate the run with --base-sha")
    if tip is None and checked_out(ctx) != mine:
        return start
    tip = tip or "HEAD"
    # Share this one reading of the branches only within this comparison. The checks can move them.
    remotes = setup_commit.remotes(ctx)
    tips = setup_commit.branches(ctx, remotes)
    took = [_git(ctx, "merge-base", tip, ref).stdout.strip() for ref in _shared_refs(ctx, mine, remotes, tips)]
    took += [below["commit"] for below in _held(ctx, str(record.get("ticket")), tip, tips=tips) if below["branch"] != mine]
    for taken in filter(None, took):
        if taken != start and not holds(ctx, start, taken):
            start = taken if holds(ctx, taken, start) else _joined(ctx, start, taken)
    return start


def require_own(ctx: Context, record: dict, changed: list[str], session: str) -> None:
    """Refuse to judge a run of which nothing is left to tell apart: a shared branch holds every commit of its branch, and
    the tree adds no change. Which of the two took the other's commits git does not record, and own_start reads it the
    strict way, as the run's branch taking them in, so none of them is the run's."""
    if changed:
        return
    mine, ticket = record.get("branch"), record.get("ticket")
    remotes = setup_commit.remotes(ctx)
    refs = _shared_refs(ctx, mine, remotes, setup_commit.branches(ctx, remotes))
    where = next((ref for ref in refs if holds(ctx, ref, "HEAD")), None)
    if not where or holds(ctx, str(record.get("base_sha")), "HEAD"):
        return
    name = where.removeprefix("refs/heads/").removeprefix("refs/remotes/")
    at = next((commit for commit in reversed(bound(record)) if _tip(ctx, commit) and not holds(ctx, where, commit)), None)
    if at:
        from factory_cli import ending  # it imports this module
        stands = record.get("phase") == "integrate" and at == bound(record)[-1] and not assume.unheld(record, ctx)
        then = ending.command(ctx, record, session) if stands else f"factory verify {ticket} --session {session}"
        step = f"The run passed at {at[:12]}, which {mine} has left: git switch -C {mine} {at[:12]}, then {then}"
    else:
        step = (f"If the work went into {name} before it passed, set {name} back to the commit it was at, then factory "
                f"verify {ticket} again; if it is to stay there, no pass can be earned for it any more")
    raise FactoryError("already_merged", f"{name} holds every commit of {mine} and the tree adds no change, so nothing of run "
                       f"'{ticket}' is left to verify: verify judges what a branch adds to the shared one, before it is merged. {step}")


def start(ctx: Context, before: dict, apart: bool) -> str:
    """The commit a run begun on another run's branch starts from: that run's verified work (work), else what it was cut
    from; the shared branch's tip when that holds it already. When pull requests are to stay apart: the shared branch's tip
    when it holds what that run was cut from, else that commit, never a branch that lags behind it."""
    done, into = None if apart else work(ctx, before), shared(ctx)
    if done:
        if done["merged"]:
            return into[1]
        # A correction can reopen an unsealed pass without changing the committed patch.
        if before.get("phase") == "done" or not assume.unheld(before, ctx):
            return done["commit"]
    base = str(before["base_sha"])
    return into[1] if into and merged(ctx, into[1], base) else base


def below(ctx: Context, ticket: str, after: list[str], *, continuation: str | None = None) -> str | None:
    """The commit that holds the verified work of every ticket this one comes after, while the shared branch lacks some of
    it: one of theirs. None when the shared branch holds all of it; refused when no one of their commits does."""
    found = [where for where in (work(ctx, runs.load(ctx, name)) for name in after) if where]
    if continuation:
        missing = [where["ticket"] for where in found if not merged(ctx, continuation, where["commit"])]
        if missing:
            raise FactoryError("after_apart", f"the existing branch for {ticket} lacks the verified work of "
                               f"{', '.join(missing)}. Reconcile that work with the branch before resuming")
        return continuation
    top = [one["commit"] for one in found if not one["merged"] and all(merged(ctx, one["commit"], other["commit"]) for other in found)]
    if top or all(where["merged"] for where in found):
        return top[0] if top else None
    into = shared(ctx)
    places = ", ".join(f"{where['ticket']} is in {into[0]}" if where["merged"] and into else f"{where['ticket']} on {where['branch']}"
                       for where in found)
    raise FactoryError("after_apart", f"ticket '{ticket}' comes after {', '.join(where['ticket'] for where in found)}, and no one "
                       f"commit holds the verified work of them all: {places}. Merge them, then name the commit that holds "
                       "them all with --base-sha")


def newest(ctx: Context, branch: str | None, head: str) -> str:
    """HEAD, or the remote's tip when a shared branch is checked out that is only behind it, with no change of its own. An
    intent entry that no commit has yet, such as a strike's rule, is no such change, nor is a ticket's status line: begin takes
    them along."""
    remote = setup_commit.remote(ctx)
    there = _tip(ctx, f"refs/remotes/{remote}/{branch}") if remote and branch in _names(ctx) else None
    if not there:
        return head
    changed = _git(ctx, "status", "--porcelain", "--untracked-files=no", "--", ":/", ":(exclude).factory/intent",
                   *status_line.less(ctx.project, "HEAD")).stdout.strip()
    if changed or not holds(ctx, there, head):
        return head
    return there
