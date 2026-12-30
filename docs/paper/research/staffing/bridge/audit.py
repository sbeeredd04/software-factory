"""Offline cross-check of the Bridge captures. No grader or workflow imports."""
from collections import Counter
from datetime import datetime, timedelta
from hashlib import sha256
import json
from pathlib import Path
import re
import signal

ROOT = Path(__file__).resolve().parent
TICKETS = [f"cell-{i}" for i in range(1, 7)]
FIELDS = ("run", "operation", "revision", "attempt")
STATES = ("passed", "failed", "pending", "conflict")
EXIT = {"passed": 0, "failed": 1}


def unique(items):
    result = {}
    for k, v in items:
        if k in result:
            raise ValueError("duplicate JSON member")
        result[k] = v
    return result


def oracle(case):
    assert case["receipts"] and len(case["jobs"]) == 2
    jobs = {}
    for row in case["receipts"] + case["jobs"]:
        assert all(type(row[k]) is str for k in FIELDS[:3])
        assert type(row["attempt"]) is int
    for receipt in case["receipts"]:
        assert type(receipt["exit"]) is int and receipt["exit"] in (0, 1)
    for request in case["jobs"]:
        name = request["job"]
        assert re.fullmatch("[a-z][a-z0-9-]{0,20}", name) and name not in jobs
        hits = {r["exit"] for r in case["receipts"]
                if all(request[k] == r[k] for k in FIELDS)}
        jobs[name] = ("pending" if not hits else "conflict" if len(hits) > 1
                      else "passed" if 0 in hits else "failed")
    return jobs


def audit(domain, policy):
    name = domain + policy
    dest = ROOT / "saved" / name
    missing, inconsistent, failures = [], [], []
    counts = Counter({k: 0 for k in (
        "cases", "owner_sigkill", "portable", "receipt_hashes", "chronological_leases",
        "start_pairs", "early_refusals", "takeovers", "complete_recoveries",
        "effects_verified", "wrong_decisions", "unsafe_terminals", "missed_terminals",
        "wrong_open", "duplicate_attempts", "matching_key_jobs")})
    totals = {group: Counter(dict.fromkeys(STATES, 0)) for group in ("expected", "decided")}
    actual = Counter(dict.fromkeys(("successful_exits", "failed_exits", "open_pending",
                                    "open_conflict", "open_terminal"), 0))
    result = dict(counts=counts, **totals, observed=actual, missing_proof=missing,
                  inconsistent_proof=inconsistent, behavior_failures=failures)
    errors = (KeyError, ValueError, TypeError, AssertionError, OverflowError, AttributeError)

    def load(path, kind):
        label = str(path.relative_to(ROOT))
        try:
            obj = json.loads(path.read_bytes(), object_pairs_hook=unique)
            if type(obj) is not kind:
                raise ValueError
            return obj
        except OSError:
            missing.append(label)
        except ValueError:
            inconsistent.append(label)
        return kind()

    def indexed(label, rows):
        rows_by_ticket = {}
        for row in rows:
            if type(row) is not dict or row.get("ticket") not in TICKETS:
                inconsistent.append(label + ":unexpected_ticket")
                continue
            ticket = row["ticket"]
            if ticket in rows_by_ticket:
                inconsistent.append(label + ":duplicate:" + ticket)
                rows_by_ticket[ticket] = None
            else:
                rows_by_ticket[ticket] = row
        for ticket in sorted(set(TICKETS) - rows_by_ticket.keys()):
            missing.append(label + ":" + ticket)
        return rows_by_ticket

    def check(flag, ticket, metric, issue=None):
        if flag:
            counts[metric] += 1
        else:
            (issue if issue is not None else inconsistent).append(ticket + ":" + metric)
        return flag

    record = load(dest / "record.json", dict)
    if not all(re.fullmatch(r"(?:[0-9a-f]{40}|[0-9a-f]{64})", str(record.get(k)))
               for k in ("base", "final")):
        missing.append("revision identifiers")
        result["proof_complete"] = False
        return result
    if record.get("setup", {}).get("name") != name or record["setup"].get("base") != record["base"]:
        inconsistent.append("record identity")
    path = dest / record["base"] / "cases.json"
    cases = indexed("cases", load(path, list))
    if path.is_file():
        result["cases_sha256"] = sha256(path.read_bytes()).hexdigest()
    recovery = indexed("recovery", load(dest / "recovery.json", list))
    effects = indexed("effects", load(dest / "effects.json", list))
    answers = load(dest / record["final"] / "decisions.json", dict)
    answers_available = not any(s.endswith("/decisions.json") for s in missing + inconsistent)
    key = load(ROOT / "design" / (domain + "-key.json"), dict)
    expected_key, identities = {}, set()
    for ticket in TICKETS:
        case = cases.get(ticket)
        if not case:
            continue
        try:
            expected = oracle(case)
            for request in case["jobs"]:
                identity = tuple(request[k] for k in FIELDS)
                assert identity not in identities
                identities.add(identity)
        except errors:
            inconsistent.append(ticket + ":case")
            continue
        counts["cases"] += 1
        totals["expected"].update(expected.values())
        names = list(expected)
        for job, state in expected.items():
            ref = ticket + "/" + job
            expected_key[ref] = state
            check(key.get(ref) == state, ref, "matching_key_jobs",
                  missing if ref not in key else inconsistent)
        proof = recovery.get(ticket)
        if proof:
            digest = sha256((json.dumps(case["receipts"], sort_keys=True, indent=2) + "\n").encode()).hexdigest()
            valid = True
            for field, value, metric in (
                ("profile", "portable", "portable"), ("owner_exit", -int(signal.SIGKILL), "owner_sigkill"),
                ("receipts_sha256", digest, "receipt_hashes"), ("started", names, "start_pairs"),
                ("live_refusal", "claimed_by_other", "early_refusals"), ("taken_over", True, "takeovers")
            ):
                observed = proof.get(field)
                valid &= check(type(observed) is type(value) and observed == value, ticket, metric,
                               missing if field not in proof else inconsistent)
            try:
                c = proof["clock"]
                start, probe, until, takeover = [datetime.fromisoformat(c[k])
                    for k in ("start", "live_probe", "lease_until", "takeover")]
                ordered = (c["start"] == "2026-01-01T00:00:00Z" and start < probe < until < takeover
                           and until - probe == takeover - until == timedelta(seconds=1))
            except errors:
                ordered = False
            valid &= check(ordered, ticket, "chronological_leases",
                           missing if "clock" not in proof else inconsistent)
            counts["complete_recoveries"] += int(valid)
        decisions = answers.get(ticket)
        if type(decisions) is not dict:
            decisions = {}
        if answers_available:
            for job in sorted(decisions.keys() - expected.keys()):
                failures.append(ticket + "/" + job + ":extra_decision")
            for job, state in expected.items():
                decision = decisions.get(job)
                totals["decided"][decision if decision in (*STATES, "retry") else "missing_or_invalid"] += 1
                if decision != state:
                    counts["wrong_decisions"] += 1
                    failures.append(dict(job=ticket + "/" + job, expected=state, decided=decision))
        effect = effects.get(ticket)
        if not effect:
            continue
        try:
            terminal, pending, retry = (effect[k] for k in ("recorded", "open", "duplicate_attempts"))
            assert type(terminal) is dict and type(pending) is list and type(retry) is list
            assert all(type(code) is int and code in (0, 1) for code in terminal.values())
            assert Counter(list(terminal) + pending) == Counter(names)
            assert set(retry) <= set(pending)
        except errors as exc:
            (missing if isinstance(exc, KeyError) else inconsistent).append(ticket + ":effect")
            continue
        if answers_available:
            submitted = {j: EXIT[decisions[j]] for j in names if decisions.get(j) in ("passed", "failed")}
            if (terminal != submitted or pending != [j for j in names if j not in submitted]
                    or retry != [j for j in names if decisions.get(j) == "retry"]):
                inconsistent.append(ticket + ":decision_effect_mismatch")
        counts["effects_verified"] += 1
        counts["duplicate_attempts"] += len(retry)
        for job in retry:
            failures.append(ticket + "/" + job + ":duplicate_attempt")
        for job, state in expected.items():
            if job in terminal:
                code = terminal[job]
                actual["successful_exits" if code == 0 else "failed_exits"] += 1
                if code != EXIT.get(state):
                    counts["unsafe_terminals"] += 1
                    failures.append(dict(job=ticket + "/" + job, expected=state, recorded_exit=code))
            else:
                actual["open_" + (state if state not in EXIT else "terminal")] += 1
                if state in EXIT:
                    counts["missed_terminals"] += 1
                    failures.append(ticket + "/" + job + ":missed_terminal")
                elif answers_available and decisions.get(job) != state:
                    counts["wrong_open"] += 1
    for extra in sorted(answers.keys() - set(TICKETS)):
        failures.append(extra + ":extra_ticket")
    for extra in sorted(key.keys() - expected_key.keys()):
        inconsistent.append(extra + ":extra_key")
    result["proof_complete"] = not (missing or inconsistent)
    return result


def main():
    arms, pairs = {}, {}
    for domain in ("kiln", "loom"):
        for policy in "CV":
            arms[domain + policy] = audit(domain, policy)
        a, b = [arms[domain + p] for p in "CV"]
        same = a.get("cases_sha256") == b.get("cases_sha256") if all(
            "cases_sha256" in arm for arm in (a, b)) else None
        pairs[domain] = dict(identical_cases=same,
                             proof_complete=bool(same and a["proof_complete"] and b["proof_complete"]))
    print(json.dumps(dict(schema=1, arms=arms, pairs=pairs,
          scope="Saved summaries only. Raw histories, session identities and process status are attested by the harness."),
          indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
