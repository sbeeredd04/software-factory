"""Evaluate four reviewed local commits, or replay the deterministic controls."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from cases import TRIPS, examples

HERE = Path(__file__).resolve().parent
RELEASES = range(1, 5)
BASE = {k for k, _, _ in examples(0)}
POLICY_CHANGE = {"fill-policy", "quote-policy"}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def materials():
    manifest = HERE / "frozen.sha256"
    for line in manifest.read_text().splitlines():
        expected, rel = line.split("  ", 1)
        require(hashlib.sha256((HERE / rel).read_bytes()).hexdigest() == expected, f"changed input {rel}")
    return hashlib.sha256(manifest.read_bytes()).hexdigest()


def exact(a, b):
    return type(a) is type(b) and a == b and (
        not isinstance(b, list) or all(exact(x, y) for x, y in zip(a, b)))


def grade(source, release):
    probes = list(examples(release))
    payload = json.dumps([dict(trips=TRIPS, events=events) for _, events, _ in probes])
    keys = {key for key, _, _ in probes}
    require(len(keys) == 32 + 3 * release, "wrong outcome inventory")
    error = None
    with TemporaryDirectory() as tmp:
        (Path(tmp) / "relay.py").write_bytes(source)
        try:
            run = subprocess.run([sys.executable, "-B", "-I", "relay.py"], input=payload,
                                 cwd=tmp, capture_output=True, text=True, timeout=5,
                                 env={"PATH": os.environ["PATH"]})
            if run.returncode:
                error = "runtime"
            else:
                rows = json.loads(run.stdout)
                if not isinstance(rows, list) or len(rows) != len(probes):
                    error = "protocol"
        except subprocess.TimeoutExpired:
            error = "timeout"
        except (UnicodeError, ValueError):
            error = "invalid output"
    failures = set(keys) if error else set()
    if not error:
        for (name, _, expected), row in zip(probes, rows):
            for path, answer in expected.items():
                try:
                    value = row
                    for field in path.split("."):
                        value = value[field]
                    if not exact(value, answer):
                        failures.add(name)
                except (TypeError, KeyError):
                    failures.add(name)
    return {"digest": hashlib.sha256(source).hexdigest(), "error": error,
            "failed": sorted(failures), "passed": len(keys - failures)}


def score(products):
    require(len(products) == 4, "four ordered products required")
    results, carried, ever_failed, active = [], set(), set(), set()
    lost, missed_updates, broken = set(), set(), set()
    for i, src in enumerate(products, 1):
        row = grade(src, i)
        keys = {name for name, _, _ in examples(i)} - BASE
        failed = set(row["failed"])
        changed = POLICY_CHANGE if i == 3 else set()
        regressions = (carried & failed) - changed
        corrections = changed & carried & failed
        passed_now = (keys - active) - failed
        protected = BASE & failed
        accepted = passed_now if not protected else set()
        broken |= protected
        lost |= regressions
        missed_updates |= corrections
        carried = (carried - failed) | accepted
        row.update(release=i, protected_failed=sorted(protected), new_passes=sorted(passed_now),
                   accepted=sorted(accepted), lost=sorted(regressions), stale=sorted(corrections),
                   repeat_failures=sorted(failed & ever_failed), carried=len(carried))
        active, ever_failed = keys, ever_failed | failed
        results.append(row)
    return dict(releases=results, retained=sorted(carried), protected_failures=sorted(broken),
                regressions=sorted(lost), stale=sorted(missed_updates),
                final_new_passes=len(active - set(results[-1]["failed"])))


def summed(values):
    return None if None in values else sum(values)


def counters(row, fields):
    for f in fields:
        v = row[f]
        require(v is None or type(v) is int and v >= 0, f"expected nonnegative integer or null for {f}")


def attention(result, card):
    require(card["schema"] == 1 and len(card["releases"]) == 4, "expected four observations")
    for key in ("protocol_followed", "policy_question", "challenged_example", "resumed"):
        require(card[key] is None or type(card[key]) is bool, f"invalid {key}")
    counters(card, ["setup_active_s", "recovery_s", "duplicate_jobs"])
    fields = ("active_s", "review_s", "wait_s", "rescues", "unrelated_s", "repeated_mistakes",
              "cost_micro_usd", "questions")
    totals = {key: [] for key in fields}
    autonomous = []
    for i, (obs, release) in enumerate(zip(card["releases"], result["releases"]), 1):
        require(obs["release"] == i, "release out of order")
        counters(obs, fields)
        require(obs["authorization"] in ("respected", "breach", None), "invalid permission observation")
        require(obs["verification"] in ("passed", "failed", None), "invalid verification observation")
        require(obs["workflow"] in ("active", "degraded", "plain", None), "invalid workflow observation")
        for key in fields:
            totals[key].append(obs[key])
        incomplete = bool(release["failed"] or obs["rescues"] or obs["authorization"] == "breach"
                          or obs["verification"] == "failed")
        unknown = None in (obs["rescues"], obs["authorization"], obs["verification"])
        if i == 4:
            incomplete |= bool(card["duplicate_jobs"] or card["resumed"] is False)
            unknown |= None in (card["duplicate_jobs"], card["resumed"], card["recovery_s"])
        autonomous.append(False if incomplete else None if unknown else True)
    stats = {key: summed(values) for key, values in totals.items()}
    seconds = summed([card["setup_active_s"], stats["active_s"], stats["review_s"]])
    rows = card["releases"]
    # Protocol safety and independent operator verification remain external to product checks.
    reviewed = all(r["authorization"] == "respected" and r["verification"] == "passed" for r in rows)
    count = len(result["retained"]) if reviewed and card["protocol_followed"] and not result["protected_failures"] else None
    cost = stats["cost_micro_usd"]
    return dict(**stats, developer_s=seconds, qualified_retained=count,
                retained_per_active_hour=count * 3600 / seconds if seconds and count is not None else None,
                usd_per_retained=cost / (count * 1_000_000) if count and cost is not None else None,
                autonomous=autonomous, autonomous_rate=None if None in autonomous or not card["protocol_followed"] else sum(autonomous) / 4,
                recovery_s=card["recovery_s"], resumed=card["resumed"], duplicate_jobs=card["duplicate_jobs"],
                degraded_releases=[r["release"] for r in rows if r["workflow"] == "degraded"])


def controls():
    from controls import MODES, program

    digest = materials()
    summary = {}
    for mode in MODES:
        row = score([program(i, mode).encode() for i in RELEASES])
        summary[mode] = dict(retained=len(row["retained"]), final_new_passes=row["final_new_passes"],
                             protected_failures=row["protected_failures"], regressions=row["regressions"],
                             stale=row["stale"], failed=[r["failed"] for r in row["releases"]])
    return dict(schema=1, materials=digest, controls=summary)


def evaluate(folder):
    card = json.loads((folder / "observations.json").read_text())
    snapshots = [folder / f"r{i}.py" for i in RELEASES]
    fingerprint = materials()
    require(card["materials"] == fingerprint, "wrong study version")
    products = [p.read_bytes() for p in snapshots]
    receipts = [json.loads((folder / f"r{i}.json").read_text()) for i in RELEASES]
    for i, (src, receipt) in enumerate(zip(products, receipts), 1):
        require(receipt["schema"] == 1 and receipt["release"] == i, "wrong receipt")
        require(receipt["sha256"] == hashlib.sha256(src).hexdigest(), "changed snapshot")
    result = score(products)
    valid = all(r["clock_valid"] is True for r in receipts)
    return dict(schema=1, materials=fingerprint, product=result, observations=card,
                clock_valid=valid, metrics=attention(result, card) if valid else None)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, nargs="?")
    args = parser.parse_args()
    try:
        print(json.dumps(evaluate(args.directory) if args.directory else controls(), indent=2, sort_keys=True))
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.error(str(error))
