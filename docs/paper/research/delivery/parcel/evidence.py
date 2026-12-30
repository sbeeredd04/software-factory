"""Audit evidence types separately from timing, product scores and the frozen adoption rule."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def inspect(run):
    """An exit code from --help or a passed suite does not establish a frozen example."""
    if len(run["events"]) != 1:
        return {"status": "unknown"}
    lock = None
    verdict = None
    report = None
    for move in run["events"][0]["events"]:
        if move["event"] in ("frozen", "unfrozen"):
            lock = move.get("lock")
            verdict = report = None
        if move["event"] == "verdict":
            verdict = move
            report = None
        if move["event"] == "report":
            report = move["verdict"]
    if not verdict or verdict["verdict"] != "pass" or report != "pass":
        return {"status": "unknown"}
    checks = verdict["checks"]
    examples = [c["result"] for c in checks if c["check"] == "example"]
    missing = any(c["check"] == "verify-lock" and c["result"] == "skipped" for c in checks)
    confirmed = bool(lock and examples and all(x == "pass" for x in examples) and not missing)
    return dict(status="confirmed" if confirmed else "unconfirmed", lock_skipped=missing,
                examples=len(examples), change_test=any(c["check"] == "change-test" and
                                                     c["result"] == "pass" for c in checks))


if __name__ == "__main__":
    arms = {}
    for name in ("prior", "candidate"):
        arms[name] = {p:inspect(json.loads((HERE/f"records/{p}-{name}.json").read_text()))
                      for p in ("first", "second", "third")}
    print(json.dumps(dict(schema=1, arms=arms), indent=2, sort_keys=True))
