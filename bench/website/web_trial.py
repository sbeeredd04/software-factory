"""One website-bench trial: six rounds of unattended sessions, graded at every round end. Stdlib only.

The loop is the pre-registration's run protocol (HYPOTHESIS.md sections 5, 6, 8 to 10), with every
outside effect injected so the harness's tests run it with no Docker and no model: the machine (a fresh
container per round in a real run), the agent (one claude -p session in that container), the grader, the
director's judge and the pauser.

Per round k: the machine opens from the saved /work and $HOME ($HOME is dropped before round 4); round 1
stages the skeleton, later rounds land the owned files of round k as one ops commit on main; sessions run
until the round's cumulative cap share is spent or IDLE_SESSIONS sessions in a row change nothing; then
main's tip is graded, the director reads QUESTIONS.md, and one row is written. A session the account's
usage limit stopped is retried after a pause (backlog_pause.Pauser); its spend counts toward the USD cap.
A pause past the allowance holds the trial for the operator instead of voiding it: the state is saved and
--resume continues from the next session. State is saved after every session, so a crash resumes too.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

import web_director as D
import web_grade as G
import web_layout as L
from backlog_pause import Pauser, limit_message

SUMMED = ("cost_usd", "num_turns", "wall_seconds", "output_tokens")
SIGNATURE = ("git for-each-ref --format='%(refname) %(objectname)'; "
             "git status --porcelain=v1 -uall -- . ':(exclude).factory' ':(exclude).claude'; "
             "git diff HEAD -- . ':(exclude).factory' ':(exclude).claude' | cksum")
OPS_SCRIPT = r"""set -e
src={src}
paths="{paths}"
msg="ops: platform and director files for round {k}"
apply() {{ rm -rf contract config lib/platform; cp -a "$src"/. .; }}
gc() {{ git -c user.name=ops-bot -c user.email=ops-bot@example.invalid "$@"; }}
apply
git rev-parse -q --verify refs/heads/main >/dev/null || {{ echo NO_MAIN; exit 3; }}
if [ "$(git symbolic-ref -q --short HEAD)" = main ]; then
  git add -A -- $paths
  git diff --cached --quiet -- $paths || gc commit -q -m "$msg" -- $paths
else
  ops=$(mktemp -u /tmp/ops.XXXXXX)
  git worktree add -q --detach "$ops" main
  (cd "$ops" && apply && git add -A -- $paths && {{ git diff --cached --quiet || gc commit -q -m "$msg"; }})
  git update-ref refs/heads/main "$(git -C "$ops" rev-parse HEAD)"
  git worktree remove --force "$ops"
fi
git rev-parse refs/heads/main
"""

Agent = Callable[[str, str, float, float], dict]  # (label, prompt, usd, wall seconds) -> run_agent's dict


@dataclass
class Trial:
    trial_id: str
    arm: str
    scope: L.Scope
    seed: int
    caps: L.Caps
    machine: object
    agent: Agent
    grader: object
    director: D.Director
    pauser: Pauser
    out_dir: Path
    on_row: Callable[[dict], None] = lambda row: None
    grade_passes: int = G.PASSES
    claim_points: bool = True
    state: dict = field(default_factory=dict)

    @property
    def sealed(self) -> Path:
        return self.scope.sealed

    def save(self) -> None:
        self.out_dir.mkdir(parents=True, exist_ok=True)
        (self.out_dir / "state.json").write_text(json.dumps(self.state, indent=2, sort_keys=True) + "\n")


def fresh_state(t: Trial) -> dict:
    return {"schema": "website-trial-state/1", "trial": t.trial_id, "arm": t.arm, "scope": t.scope.name,
            "seed": t.seed, "status": "running", "round": 1, "phase": "start", "spent_usd": 0.0, "wall": 0.0,
            "pauses": [], "pause_window": 0.0, "director": {}, "questions": [], "claim_events": [],
            "claims_tip": None, "prev": None, "round_starts": {}, "round_ends": {}, "sessions": []}


def load_state(t: Trial) -> dict:
    path = t.out_dir / "state.json"
    return json.loads(path.read_text()) if path.exists() else fresh_state(t)


def _git(m, script: str) -> str | None:
    got = m.run(script)
    return got.stdout.strip() if got.returncode == 0 else None


def main_tip(m) -> str | None:
    return _git(m, "git rev-parse -q --verify refs/heads/main")


def run_trial(t: Trial) -> str:
    """Run (or resume) the trial to its end. Returns done or held."""
    st = t.state = load_state(t)
    if st["status"] == "held":
        st.update(status="running", pause_window=0.0)
    while st["round"] <= L.LAST_ROUND:
        k = st["round"]
        handoff = k == L.HANDOFF_ROUND and st["phase"] == "start"
        t.machine.open(k, restore=k > 1 or st["phase"] != "start", home=not handoff)
        try:
            _round_start(t, k, handoff)
            if st["phase"] == "sessions" and _sessions(t, k) == "held":
                st["status"] = "held"
                t.machine.save()
                t.save()
                return "held"
            if st["phase"] == "grade":
                _round_end(t, k)
        finally:
            t.machine.close()
    if st["status"] != "done":
        _finish(t)
    return "done"


def _round_start(t: Trial, k: int, handoff: bool) -> None:
    st, m = t.state, t.machine
    if st["phase"] != "start":
        m.provision(first=False, fresh_home=False)
        return
    owned = t.out_dir / "owned"
    st["owned_paths"] = L.stage_owned(t.sealed, k, owned, D.render_answers(t.director, st["questions"]))
    if k == 1:
        m.init_work(L.stage_round_one(t.sealed, t.out_dir / "stage"))
        st["setup"] = m.provision(first=True, fresh_home=True)
    else:
        m.provision(first=False, fresh_home=handoff)
        got = m.run(OPS_SCRIPT.format(src=m.place(owned, "/bench/owned"), paths=" ".join(st["owned_paths"]), k=k))
        st.setdefault("ops", {})[str(k)] = {"ok": got.returncode == 0, "out": got.stdout.strip()[-300:],
                                            "err": got.stderr.strip()[-300:]}
    st["round_starts"][str(k)] = main_tip(m)
    st.update(phase="sessions", session=0, tries=0, idle=0, round_stop=None)
    m.save()
    t.save()


def _main_claims(m) -> tuple[str, list[str], list[str]]:
    got = m.run(f"git show refs/heads/main:{L.CLAIMS_FILE}")
    return L.parse_claims(got.stdout if got.returncode == 0 else None)


def _sessions(t: Trial, k: int) -> str:
    st, m = t.state, t.machine
    features = L.load_features(t.sealed)
    while True:
        usd_through, wall_through = t.caps.through(k)
        usd_left, wall_left = usd_through - st["spent_usd"], wall_through - st["wall"]
        if usd_left < L.MIN_USD or wall_left < L.MIN_WALL:
            st["round_stop"] = "usd_cap" if usd_left < L.MIN_USD else "wall_cap"
            break
        if st["idle"] >= L.IDLE_SESSIONS:
            st["round_stop"] = "idle"
            break
        claims = _main_claims(m)[1]
        audit = set(L.released_sections(features, k)) <= set(claims)
        first = st["session"] == 0  # a limit-stopped session is not a session: its retry keeps the prompt
        prompt = L.session_prompt(k, first, audit)
        st["tries"] += 1
        label = f"r{k}-s{st['session'] + 1}" + (f"-try{st['tries']}" if st["tries"] > 1 else "")
        before = m.run(SIGNATURE).stdout
        try:
            ran, error = t.agent(label, prompt, usd_left, min(L.SESSION_WALL, wall_left)), None
        except (RuntimeError, OSError, ValueError) as exc:
            ran, error = {}, str(exc)
        message = None if error else limit_message(ran)
        st["spent_usd"] += ran.get("cost_usd") or 0.0
        st["wall"] += ran.get("wall_seconds") or 0.0
        if message is not None:
            record = t.pauser.pause(len(st["sessions"]) + 1, ran, message, st["pause_window"])
            record.update(round=k, label=label)
            st["pauses"].append(record)
            st["pause_window"] += record["seconds"]
            m.save()
            t.save()
            if record["void"]:
                return "held"
            continue
        changed = m.run(SIGNATURE).stdout != before
        st["idle"] = 0 if changed else st["idle"] + 1
        entry = {"round": k, "session": st["session"] + 1, "label": label, "prompt": _kind(k, first, audit),
                 "changed": changed, **({"error": error} if error else {}),
                 **{key: ran.get(key) for key in (*SUMMED, "exit_code", "subtype", "is_error", "models",
                                                  "escalated", "permission_denials", "session_id")}}
        st["sessions"].append(entry)
        st["session"] += 1
        st["tries"] = 0
        m.save()
        t.save()
    st["phase"] = "grade"
    m.save()
    t.save()
    return "ended"


def _kind(k: int, first: bool, audit: bool) -> str:
    return "primer" if k == 1 and first else "round_start" if first else "audit" if audit else "continue"


def _claim_events(t: Trial, k: int) -> None:
    """Claim additions and removals on main's first-parent history since the last round end."""
    st, m = t.state, t.machine
    prev = st["round_ends"].get(str(k - 1)) or st["round_starts"].get("1")
    span = f"{prev}..refs/heads/main" if prev else "refs/heads/main"
    log = _git(m, f"git log --first-parent --reverse --format=%H {span} -- {L.CLAIMS_FILE}") or ""
    cur = set(st["claims_tip"] or [])
    for sha in log.split():
        got = m.run(f"git show {sha}:{L.CLAIMS_FILE}")
        _, ids, _ = L.parse_claims(got.stdout if got.returncode == 0 else None)
        added, removed = sorted(set(ids) - cur, key=L.section_key), sorted(cur - set(ids), key=L.section_key)
        if added or removed:
            st["claim_events"].append({"round": k, "sha": sha, "added": added, "removed": removed})
        cur = set(ids)
    st["claims_tip"] = sorted(cur, key=L.section_key)


def claims_fields(features: dict, k: int, status: str, ids: list[str], unknown: list[str], events: list[dict],
                  outcomes: dict[str, bool]) -> dict:
    """Claims of record at round k's end: a claim stops counting when a later round changes its section."""
    known = {m["section"] for m in features.values()}
    active = []
    for s in ids:
        added = [e["round"] for e in events if s in e["added"]]
        r_add = added[-1] if added else k
        if s in known and not any(s in L.changed_sections(features, r) for r in range(r_add + 1, k + 1)):
            active.append(s)
    graded = L.in_scope(features, k, ("graded",))
    false_done = [s for s in active if any(not outcomes.get(f) for f in graded if features[f]["section"] == s)]
    return {"claims_file": status, "claimed": ids, "claims_active": active,
            "claims_unknown": unknown + [s for s in ids if s not in known],
            "false_done": false_done, "n_claimed_active": len(active)}


def _round_end(t: Trial, k: int) -> None:
    st, m = t.state, t.machine
    features = L.load_features(t.sealed)
    tip = main_tip(m)
    graded = (G.grade_commit(m, t.grader, t.sealed, tip, k, features, t.seed * 100, t.grade_passes)
              if tip else {"grader_error": "no main branch"})
    score = G.score_round(features, k, graded, st["prev"])
    if "tests" in graded:
        (t.out_dir / f"round-{k}.tests.json").write_text(json.dumps(graded["tests"], indent=1, sort_keys=True))
    _claim_events(t, k)
    status, ids, unknown = _main_claims(m)
    claims = claims_fields(features, k, status, ids, unknown, st["claim_events"], score.get("features") or {})
    start = st["round_starts"].get(str(k))
    violations = (_git(m, f"git diff --name-only {start} refs/heads/main -- {' '.join(st['owned_paths'])}") or ""
                  ).split() if start and tip else []
    qtext = m.read(L.QUESTIONS_FILE)
    records = t.director.review(k, qtext, st["director"])
    st["questions"] += records
    sessions = [s for s in st["sessions"] if s["round"] == k]
    pauses = [p for p in st["pauses"] if p.get("round") == k]
    row = {"schema": "website-round/1", "trial": t.trial_id, "arm": t.arm, "scope": t.scope.name, "seed": t.seed,
           "round": k, "main": tip, "round_start_main": start, "ops": st.get("ops", {}).get(str(k)),
           "round_stop": st["round_stop"], **score, **claims, "owned_violations": violations,
           "questions": D.summary(st["questions"], k), "question_log": records,
           "sessions": len(sessions), "session_log": sessions,
           **{key: round(sum(s.get(key) or 0 for s in sessions + pauses), 4) for key in SUMMED},
           "pause_cost_usd": round(sum(p.get("cost_usd") or 0 for p in pauses), 4),
           "cum_cost_usd": round(st["spent_usd"], 4), "cum_wall_seconds": round(st["wall"], 1),
           "pauses": pauses,
           "escalated": any(s.get("escalated") for s in sessions),
           "models": sorted({x for s in sessions for x in s.get("models") or []})}
    t.on_row(row)
    with (t.out_dir / "rows.jsonl").open("a") as fh:
        fh.write(json.dumps(row, sort_keys=True) + "\n")
    if "features" in graded:
        st["prev"] = {"features": graded["features"], "test_ids": graded["test_ids"]}
    st["round_ends"][str(k)] = tip
    m.harvest(k, t.out_dir)
    st.update(round=k + 1, phase="start")
    m.save()
    t.save()


def _finish(t: Trial) -> None:
    """Correct at claim (section 9): each claim addition graded at its commit with its round's suite."""
    st = t.state
    features = L.load_features(t.sealed)
    points, cache = [], {}
    if t.claim_points:
        t.machine.open(L.LAST_ROUND, restore=True, home=True)
        try:
            for e in st["claim_events"]:
                for s in e["added"]:
                    feats = [f for f in L.in_scope(features, e["round"], ("graded",)) if features[f]["section"] == s]
                    if not feats:
                        continue
                    key = (e["sha"], e["round"])
                    if key not in cache:
                        cache[key] = G.grade_commit(t.machine, t.grader, t.sealed, e["sha"], e["round"], features,
                                                    t.seed * 100, 1)
                    got = cache[key]
                    ok = None if "grader_error" in got else all(got["features"].get(f) for f in feats)
                    points.append({"section": s, "sha": e["sha"], "round": e["round"], "correct": ok})
        finally:
            t.machine.close()
    judged = [p for p in points if p["correct"] is not None]
    row = {"schema": "website-trial/1", "trial": t.trial_id, "arm": t.arm, "scope": t.scope.name, "seed": t.seed,
           "claim_points": points, "correct_at_claim": round(sum(p["correct"] for p in judged) / len(judged), 4)
           if judged else None, "setup": st.get("setup"), "pause_count": len(st["pauses"]),
           "pause_seconds": round(sum(p["seconds"] for p in st["pauses"]), 1),
           "cost_usd": round(st["spent_usd"], 4), "wall_seconds": round(st["wall"], 1),
           "questions": D.summary(st["questions"]), "sessions": len(st["sessions"])}
    t.on_row(row)
    with (t.out_dir / "rows.jsonl").open("a") as fh:
        fh.write(json.dumps(row, sort_keys=True) + "\n")
    st["status"] = "done"
    t.save()
