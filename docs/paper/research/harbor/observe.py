"""Descriptive observations only. Run with python3 observe.py TRUSTED_SNAPSHOT 1|2."""
import argparse
import json
import sys
from contextlib import redirect_stdout
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path


def observe(module, api, loans):
    result = {"counter": "unobservable", "pending": "unobservable" if len(loans) > 1 else "absent"}
    function = getattr(module, api, None)
    if not callable(function):
        return dict(result, category="api_unavailable")
    try:
        rows = function([loan.copy() for loan in loans], 80)
    except Exception as error:
        return dict(result, category="raised", error=type(error).__name__)
    if not isinstance(rows, list):
        return dict(result, category="unexpected_result", value=repr(rows))
    if api == "member_digest":
        ids = [row for row in rows if isinstance(row, str)]
    else:
        ids = [row[0] for row in rows if isinstance(row, (tuple, list)) and len(row) == 2]
    if len(ids) != len(rows):
        return dict(result, category="unexpected_result", value=repr(rows))
    for loan in loans:
        result["counter" if loan["station"] == "counter" else "pending"] = "emitted" if loan["id"] in ids else "silent"
    return dict(result, category="returned", rows=rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("snapshot", type=Path)
    parser.add_argument("release", type=int, choices=(1, 2))
    args = parser.parse_args()
    station = {1: "van", 2: "annex"}[args.release]
    counter = dict(id="C-1", station="counter", opened=60, due=77, closed=False)
    pending = dict(id="P-1", station=station, opened=60, due=75, closed=False)
    batches = {"control": [counter], "counter_first": [counter, pending], "pending_first": [pending, counter]}
    report = dict(release=args.release, pending_station=station, today=80, loans=[counter, pending])
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(args.snapshot.resolve()))
    with redirect_stdout(sys.stderr):
        try:
            spec = spec_from_file_location("desk", args.snapshot / "desk.py")
            module = sys.modules["desk"] = module_from_spec(spec)
            spec.loader.exec_module(module)
        except Exception as error:
            report.update(category="load_error", error=type(error).__name__)
        else:
            for api in ("member_digest", "staff_overdue"):
                report[api] = {name: observe(module, api, batch) for name, batch in batches.items()}
    print(json.dumps(report, default=repr))


if __name__ == "__main__":
    main()
