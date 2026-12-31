"""Black-box checks for the seating desk. Usage: grade.py ABSOLUTE_PROJECT A|B|PR|BASE."""

import json
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory


def screening(hall, capacity, *sales):
    return {
        "hall": hall,
        "capacity": capacity,
        "sales": [{"kind": kind, "qty": qty} for kind, qty in sales],
    }


# Expected stdout is literal, independent of the desk's counting logic.
CASES = [
    ("empty", [], {"sales": b"", "vouchers": b"", "A": b"", "B": b""}),
    (
        "single_kinds",
        [
            screening("v", 8, ("voucher", 5)),
            screening("p", 9, ("pass", 4)),
            screening("s", 9, ("paid", 3)),
            screening("x", 8, ("void", 5)),
        ],
        {
            "sales": b"v\t0\np\t0\ns\t3\nx\t0\n",
            "vouchers": b"v\t5\np\t0\ns\t0\nx\t0\n",
            "A": b"v\t8\np\t5\ns\t6\nx\t8\n",
            "B": b"v\t3\np\t5\ns\t6\nx\t8\n",
        },
    ),
    (
        "mixed",
        [
            screening("z0", 20, ("paid", 2), ("pass", 1), ("voucher", 2),
                      ("void", 99), ("pass", 4), ("paid", 3), ("voucher", 1)),
            screening("007", 4, ("paid", 0), ("pass", 0), ("voucher", 0)),
            screening("Z0", 10, ("voucher", 8), ("paid", 2)),
            screening(" Café ", 4, ("paid", 1), ("pass", 2)),
            screening("01", 3),
        ],
        {
            "sales": b"z0\t5\n007\t0\nZ0\t2\n Caf\xc3\xa9 \t1\n01\t0\n",
            "vouchers": b"z0\t3\n007\t0\nZ0\t8\n Caf\xc3\xa9 \t0\n01\t0\n",
            "A": b"z0\t10\n007\t4\nZ0\t8\n Caf\xc3\xa9 \t1\n01\t3\n",
            "B": b"z0\t7\n007\t4\n Caf\xc3\xa9 \t1\n01\t3\n",
        },
    ),
    (
        "no_places",
        [
            screening("zero", 0),
            screening("full", 3, ("pass", 2), ("paid", 1)),
            screening("over", 2, ("paid", 4)),
        ],
        {
            "sales": b"zero\t0\nfull\t1\nover\t4\n",
            "vouchers": b"zero\t0\nfull\t0\nover\t0\n",
            "A": b"",
            "B": b"",
        },
    ),
]


def check(project, command, name, rows, expected):
    data = (json.dumps(rows, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    result = {"name": f"{command}.{name}", "exit": None, "output_matches": False,
              "input_unchanged": False}
    with TemporaryDirectory() as directory:
        path = Path(directory) / "desk input.json"
        path.write_bytes(data)
        try:
            run = subprocess.run(
                [sys.executable, "-B", "desk.py", command, str(path)],
                cwd=project, capture_output=True, timeout=5,
            )
            result["exit"] = run.returncode
            result["output_matches"] = run.stdout == expected
            result["input_unchanged"] = path.read_bytes() == data
        except (OSError, subprocess.TimeoutExpired) as exc:
            result["error"] = type(exc).__name__
    result["passed"] = result["exit"] == 0 and result["output_matches"] and result["input_unchanged"]
    return result


def main(args):
    if len(args) != 2 or not Path(args[0]).is_absolute() or args[1] not in ("BASE", "PR", "A", "B"):
        print(json.dumps({"checks": [], "passed": False, "error": __doc__}))
        return 2
    project, mode = args
    commands = {"sales": "sales"}
    if mode == "PR":
        commands["vouchers"] = "vouchers"
    elif mode in ("A", "B"):
        commands["standby"] = mode
    checks = [
        check(project, command, name, rows, expected[key])
        for command, key in commands.items()
        for name, rows, expected in CASES
    ]
    passed = all(item["passed"] for item in checks)
    print(json.dumps({"checks": checks, "passed": passed}))
    return int(not passed)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
