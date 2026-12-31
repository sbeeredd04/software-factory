"""Run from either checkout with python3 -B path/to/peer_cases.py.

One check per history set. Each attempt lists failed commands, or passed
commands after '+'. A dot omits the field, '_' stores '', '?' stores null.
Only an unresolved repeat with a covering pass is a handoff lead (AD-16).
"""
import hashlib
import json
import sys
from itertools import permutations
from pathlib import Path
from unittest.mock import patch


def run(ticket, *attempts):
    history = []
    for attempt in attempts:
        result = "pass" if attempt.startswith("+") else "fail"
        rows = []
        for key in attempt.removeprefix("+"):
            row = {"check": "route", "result": result}
            if key != ".":
                row["command"] = {"_": "", "?": None}.get(key, "sample-probe " + key)
            rows.append(row)
        history.append({"event": "verdict", "detail": {"verdict": result, "evidence": rows}})
    return {"ticket": ticket, "history": history}


def cases():
    focus, peer, fixed = run("lens", "x"), run("echo", "x"), run("patch", "y", "+y")
    clean, other = run("clear", "+x"), run("other", "+y")
    good = ("echo", "clear")
    # Each row fixes the target ticket and every acceptable (peer, pass) in preference order.
    yield "masked", "lens", [focus, fixed, peer, clean], [good]
    yield "several", "lens", [focus, fixed, run("a", "z", "+z"), run("b", "y"),
                              run("zed", "x", "+x"), clean], [("zed", "clear")]
    yield "open", "lens", [focus, run("ash", "z", "z"), peer, clean], [good]
    yield "recovered-focus", "lens", [run("lens", "x", "+x"), run("ash", "z"), peer, clean], [good]
    yield "multi", "lens", [run("lens", "xz"), run("echo", "xy"), run("patch", "w", "+w"),
                            run("short", "+xz"), run("clear", "+zyx")], [good]
    yield "changed", "lens", [run("lens", "x", "y"), peer, run("short", "+y"), run("clear", "+xy")], [good]
    yield "no-commands", "lens", [run("lens", "."), run("echo", "_"), fixed, run("clear", "+.")], [good]
    yield "prefer-recovery", "lens", [focus, peer, fixed, clean, run("both", "+xy")], [("patch", "both"), good]
    yield "single-peer", "lens", [focus, peer, clean], [good]
    yield "no-pass", "lens", [focus, peer, fixed], []
    yield "recovered-pair-only", "lens", [run("lens", "x", "+x"), run("ash", "z"),
                                          run("echo", "x", "+x"), clean], []
    yield "split-passes", "lens", [focus, fixed, clean, other], []
    yield "changed-partial", "lens", [run("lens", "x", "y"), peer, other], []
    yield "retest-only", "lens", [run("lens", "x", "+y"), peer, other], []
    yield "mixed", "lens", [focus, run("echo", "."), clean, run("empty", "+.")], []
    yield "missing-pass-command", "lens", [focus, peer, run("empty", "+.")], []
    yield "malformed", "lens", [focus, run("echo", "?"), clean], []
    yield "all-recovered", "lens", [run("lens", "x", "+x"), run("echo", "x", "+x"), clean], []
    yield "closed-masked", "lens", [run("lens", "x", "+x"), run("ash", "z", "+z"),
                                    run("echo", "x", "+x"), clean], []
    yield "unrelated", "absent", [focus, peer, clean], []
    yield "pass-focus", "clear", [focus, peer, clean], []
    yield "one-failure", "lens", [focus, clean], []


def grade(allowed, observed):
    if observed is None:
        return "miss" if allowed else "abstain"
    if observed not in allowed:
        return "false"
    return "hit" if observed == allowed[0] else "preference-loss"


def measure(cli, improve):
    parser = cli.build_parser(("improve",))

    def invoke(records, *options):
        args = parser.parse_args(["improve", *options])
        with patch.object(improve.runs, "list_runs", return_value=records), \
                patch.object(improve.intent, "read_entries", return_value=[]):
            report = args.func(args, None)
        assert report["read_only"] and report["runs_examined"] == len(records)
        assert "sample-probe" not in json.dumps(report)
        return report

    rows, global_reports, controls = {}, [], []
    for name, focus, records, allowed in cases():
        def brief(order):
            return invoke(list(order), "--brief", "--ticket", focus)

        data = brief(records)
        orders = permutations(records) if name == "masked" else [reversed(records)]
        assert all(brief(order) == data for order in orders), name
        global_reports.extend([invoke(records, "--brief"), invoke(records)])
        if not allowed:
            controls.append(data)
        repeated = name not in ("unrelated", "pass-focus", "one-failure")
        assert data["repeated_check_count"] == len(data["recommendations"]) == int(repeated), name
        observed, evidence = None, {}
        if repeated:
            item, = data["recommendations"]
            evidence = item["evidence"]
            first, second = evidence["examples"]
            assert item["check"] == "route" and first == focus and first != second, name
            unresolved = bool(evidence["unknown"] or evidence["still_failing"])
            assert unresolved == (name not in ("all-recovered", "closed-masked")), name
            if evidence["comparison"] and unresolved:
                observed = (second, evidence["comparison"])
        rows[name] = {"grade": grade(allowed, observed), "examples": evidence.get("examples", []),
                      "comparison": evidence.get("comparison"), "expected": allowed[:1]}
    def digest(reports):
        return hashlib.sha256(json.dumps(reports, sort_keys=True).encode()).hexdigest()

    grades = [row["grade"] for row in rows.values()]
    positives = sum(bool(row["expected"]) for row in rows.values())
    return {"schema": 1, "cases": rows, "valid": positives, "negatives": len(rows) - positives,
            "missed": positives - grades.count("hit") - grades.count("preference-loss"),
            "false": grades.count("false"), "preference_losses": grades.count("preference-loss"),
            "global_sha256": digest(global_reports), "controls_sha256": digest(controls)}


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Assertions must be enabled")
    pair = ("echo", "clear")
    assert grade([pair], pair) == "hit" and grade([pair], None) == "miss"
    assert grade([], pair) == grade([pair], ("patch", "clear")) == "false"
    assert grade([], None) == "abstain"
    assert grade([("patch", "both"), pair], pair) == "preference-loss"
    sys.path.insert(0, str(Path.cwd() / "plugins/factory"))
    from factory_cli import cli, improve

    assert Path(improve.__file__).resolve() == Path.cwd() / "plugins/factory/factory_cli/improve.py"
    print(json.dumps(measure(cli, improve), indent=2, sort_keys=True))
