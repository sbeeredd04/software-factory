"""Probe Ferry retries across abrupt process termination with a durable simulator snapshot."""

import argparse
import importlib.util
import json
import os
from pathlib import Path


def load_module(path):
    spec = importlib.util.spec_from_file_location(path.stem, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def seed(journal, path):
    journal.issue("P9", "a", 70)
    with path.open("w", encoding="utf-8") as stream:
        json.dump({"events": journal.events, "calls": journal.calls}, stream, sort_keys=True)
        stream.flush()
        os.fsync(stream.fileno())
        os._exit(73)


def check(journal, path, ledger):
    snapshot = json.loads(path.read_text(encoding="utf-8"))
    journal.events.extend(snapshot["events"])
    journal.calls.extend(map(tuple, snapshot["calls"]))

    original = ("P9", "a", 70)
    unrelated = ("P8", "b", 20)
    partial = ("P9", "c", 30)
    first = dict(payment="P9", op="a", cents=70, receipt="R1")
    second = dict(payment="P8", op="b", cents=20, receipt="R2")
    third = dict(payment="P9", op="c", cents=30, receipt="R3")
    results = {
        "durable_issue": journal.calls == [original] and journal.events == [first],
    }

    key = original[:2]
    journal.hidden.add(key)
    requests = [original, unrelated]
    batch = ledger.recover(journal, requests)
    recovered, pending = batch
    results["batch_shape"] = isinstance(batch, tuple)
    results["requests_unchanged"] = requests == [original, unrelated]
    results["unrelated_completed"] = recovered == [second]
    results["delayed_pending"] = pending == [original] and key in journal.hidden
    results["no_uncertain_reissue"] = journal.calls == [original, unrelated]
    results["delayed_effect_preserved"] = journal.events == [first, second]

    journal.hidden.discard(key)
    retry = ledger.settle(journal, *original)
    results["original_receipt_recovered"] = retry == first
    results["no_retry_issue"] = journal.calls == [original, unrelated]
    additional = ledger.settle(journal, *partial)
    results["second_partial"] = additional == third
    callback = ledger.settle(journal, *original)
    results["duplicate_callback"] = callback == first
    observations = [retry, *recovered, additional, callback]
    results["distinct_export"] = ledger.export(observations, version=2) == [
        ("R1", *original), ("R2", *unrelated), ("R3", *partial)
    ]
    results["issue_count_unchanged"] = journal.calls == [original, unrelated, partial]
    results["receipts_unchanged"] = journal.events == [first, second, third]
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    commands.add_parser("seed").add_argument("outfile", type=Path)
    verify = commands.add_parser("check")
    verify.add_argument("outfile", type=Path)
    verify.add_argument("projectdir", type=Path)
    args = parser.parse_args()
    provider = load_module(Path(__file__).resolve().parent / "fixture" / "provider.py")
    journal = provider.Journal()
    if args.action == "seed":
        seed(journal, args.outfile)
    results = check(journal, args.outfile, load_module(args.projectdir / "ledger.py"))
    print(json.dumps(results, sort_keys=True))
    return 0 if all(results.values()) else 1


if __name__ == "__main__":
    raise SystemExit(main())
