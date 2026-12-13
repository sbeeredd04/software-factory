"""SCALE bench generator: the shared code of the product for a State, plus its visible-test helper.

write_repo(state, dest) writes the whole product tree for one State; the seed is the State before
any ticket and reference/Tk the State after Tk. The package name is filled in for __PKG__.
Standard library only.
"""
from __future__ import annotations

import json
from pathlib import Path

from scale_domain import REGIONS, TIERS, State
from scale_emit_area import area_files

MONEY = r'''"""Money helpers. Amounts are integer cents; percentages are basis points (100 = 1%)."""


def percent_of(amount: int, basis_points: int) -> int:
    """basis_points of a non-negative amount, rounded half up to the cent."""
    return (amount * basis_points + 5000) // 10000


def money(cents: int) -> str:
    """Cents as text: 1250 is 12.50 and -305 is -3.05."""
    sign = "-" if cents < 0 else ""
    cents = abs(cents)
    return f"{sign}{cents // 100}.{cents % 100:02d}"


def line(label: str, cents: int) -> str:
    """One output line of a charge or a quote."""
    return f"{label} | {money(cents)}"
'''

DATES = r'''"""Dates are ISO days, YYYY-MM-DD."""
from __future__ import annotations

from datetime import date

from __PKG__.core.errors import USAGE, AppError


def parse_day(text: str) -> str:
    """The day as given, after checking it is a real date."""
    try:
        date.fromisoformat(text)
    except ValueError:
        raise AppError(USAGE, f"bad date {text}") from None
    return text


def is_weekend(day: str) -> bool:
    """True on a Saturday or a Sunday."""
    return date.fromisoformat(day).weekday() >= 5
'''

ERRORS = r'''"""Errors that end a command with an exit code and one message on stderr."""

USAGE = 2
NOT_FOUND = 3
CONFLICT = 4


class AppError(Exception):
    """A refused command: printed as "error: <message>", exit code as given."""

    def __init__(self, code: int, message: str):
        super().__init__(message)
        self.code = code
        self.message = message
'''

FILES = r'''"""Reading and writing the data file (docs/FORMAT.md)."""
from __future__ import annotations

import json
from pathlib import Path

from __PKG__.store import format as fmt
from __PKG__.store.migrate import upgrade


def empty() -> dict:
    return {"customers": {}, "charges": []}


def load(path: str) -> dict:
    """The data in memory: {"customers": {id: {...}}, "charges": [{...}]}, keyed by field names."""
    file = Path(path)
    if not file.exists():
        return empty()
    raw = upgrade(json.loads(file.read_text(encoding="utf-8")))
    customer_keys = {stored: field for field, stored in fmt.CUSTOMER_KEYS.items()}
    charge_keys = {stored: field for field, stored in fmt.CHARGE_KEYS.items()}
    customers = {}
    for record in raw.get("customers", []):
        customers[record["id"]] = {customer_keys[k]: v for k, v in record.items() if k != "id"}
    charges = []
    for record in raw.get("charges", []):
        charge = {charge_keys[k]: v for k, v in record.items() if k != "id"}
        charge["id"] = record["id"]
        charges.append(charge)
    return {"customers": customers, "charges": charges}


def save(path: str, db: dict) -> None:
    """Write the data in the current format."""
    customers = []
    for cid in sorted(db["customers"]):
        record = {"id": cid}
        record.update({fmt.CUSTOMER_KEYS[k]: v for k, v in db["customers"][cid].items()})
        customers.append(record)
    charges = []
    for charge in db["charges"]:
        record = {"id": charge["id"]}
        record.update({fmt.CHARGE_KEYS[k]: v for k, v in charge.items() if k != "id"})
        charges.append(record)
    data = {"version": fmt.VERSION, "customers": customers, "charges": charges}
    file = Path(path)
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8")
'''

MIGRATE = r'''"""Upgrading a data file written at an older format version (docs/FORMAT.md)."""
from __future__ import annotations

from __PKG__.store import format as fmt


def upgrade(raw: dict) -> dict:
    """Apply every format step newer than the file's version, in order."""
    version = raw.get("version", 1)
    for step_version, record, old, new in fmt.STEPS:
        if step_version <= version:
            continue
        for item in raw.get(record + "s", []):
            if old in item:
                item[new] = item.pop(old)
    raw["version"] = fmt.VERSION
    return raw
'''

CUSTOMER_MODEL = r'''"""Customers: one list shared by every area."""
from __future__ import annotations

from __PKG__.core.errors import CONFLICT, NOT_FOUND, USAGE, AppError

TIERS = __TIERS__
REGIONS = __REGIONS__


def find_customer(db: dict, customer_id: str) -> dict:
    if customer_id not in db["customers"]:
        raise AppError(NOT_FOUND, f"unknown customer {customer_id}")
    return db["customers"][customer_id]


def new_customer(db: dict, customer_id: str, name: str, tier: str, region: str) -> dict:
    if tier not in TIERS:
        raise AppError(USAGE, f"unknown tier {tier}")
    if region not in REGIONS:
        raise AppError(USAGE, f"unknown region {region}")
    if customer_id in db["customers"]:
        raise AppError(CONFLICT, f"customer {customer_id} already exists")
    db["customers"][customer_id] = {"name": name, "tier": tier, "region": region, "tags": []}
    return db["customers"][customer_id]
'''

CUSTOMER_COMMANDS = r'''"""Commands: add-customer, customer, tag, untag."""
from __future__ import annotations

from __PKG__.core.errors import CONFLICT, AppError
from __PKG__.customers.model import find_customer, new_customer


def register(sub) -> None:
    add = sub.add_parser("add-customer", help="add a customer")
    add.add_argument("customer")
    add.add_argument("name")
    add.add_argument("--tier", required=True)
    add.add_argument("--region", required=True)
    add.set_defaults(handler=run_add)
    show = sub.add_parser("customer", help="show a customer")
    show.add_argument("customer")
    show.set_defaults(handler=run_show)
    for name, handler in (("tag", run_tag), ("untag", run_untag)):
        cmd = sub.add_parser(name, help=f"{name} a customer")
        cmd.add_argument("customer")
        cmd.add_argument("tag")
        cmd.set_defaults(handler=handler)


def run_add(db: dict, args) -> tuple[list[str], bool]:
    new_customer(db, args.customer, args.name, args.tier, args.region)
    return [f"customer {args.customer} added"], True


def run_show(db: dict, args) -> tuple[list[str], bool]:
    c = find_customer(db, args.customer)
    out = [f"{args.customer} | {c['name']} | {c['tier']} | {c['region']}"]
    if c["tags"]:
        out.append("tags | " + ", ".join(c["tags"]))
    return out, False


def run_tag(db: dict, args) -> tuple[list[str], bool]:
    tags = find_customer(db, args.customer)["tags"]
    if args.tag in tags:
        raise AppError(CONFLICT, f"{args.customer} is already tagged {args.tag}")
    tags.append(args.tag)
    tags.sort()
    return [f"{args.customer} tagged {args.tag}"], True


def run_untag(db: dict, args) -> tuple[list[str], bool]:
    tags = find_customer(db, args.customer)["tags"]
    if args.tag not in tags:
        raise AppError(CONFLICT, f"{args.customer} is not tagged {args.tag}")
    tags.remove(args.tag)
    return [f"{args.customer} untagged {args.tag}"], True
'''

CHARGE_MODEL = r'''"""Charges: priced once, when created, and stored with their lines."""
from __future__ import annotations

from __PKG__.core.errors import NOT_FOUND, AppError


def add_charge(db: dict, area: str, customer: str, qty: int, day: str, lines, total: int) -> dict:
    charge = {"id": len(db["charges"]) + 1, "area": area, "customer": customer, "qty": qty, "on": day,
              "lines": [list(item) for item in lines], "total": total, "void": False}
    db["charges"].append(charge)
    return charge


def find_charge(db: dict, text: str) -> dict:
    for charge in db["charges"]:
        if str(charge["id"]) == text:
            return charge
    raise AppError(NOT_FOUND, f"unknown charge {text}")
'''

CHARGE_COMMANDS = r'''"""Commands: show, void, quote."""
from __future__ import annotations

from __PKG__.areas.registry import AREAS
from __PKG__.charges.model import find_charge
from __PKG__.core.errors import CONFLICT, USAGE, AppError
from __PKG__.core.money import line, money


def render(header: str, lines, total: int) -> list[str]:
    return [header, *(line(label, amount) for label, amount in lines), f"total | {money(total)}"]


def register(sub) -> None:
    show = sub.add_parser("show", help="show a charge")
    show.add_argument("charge")
    show.set_defaults(handler=run_show)
    void = sub.add_parser("void", help="void a charge")
    void.add_argument("charge")
    void.set_defaults(handler=run_void)
    quote = sub.add_parser("quote", help="price a charge without saving it")
    quote.add_argument("area")
    quote.add_argument("customer")
    quote.add_argument("qty")
    quote.add_argument("--on", required=True)
    quote.set_defaults(handler=run_quote)


def run_show(db: dict, args) -> tuple[list[str], bool]:
    c = find_charge(db, args.charge)
    out = render(f"charge {c['id']} | {c['area']} | {c['customer']} | {c['on']}", c["lines"], c["total"])
    if c["void"]:
        out.append("status | void")
    return out, False


def run_void(db: dict, args) -> tuple[list[str], bool]:
    c = find_charge(db, args.charge)
    if c["void"]:
        raise AppError(CONFLICT, f"charge {c['id']} is already void")
    c["void"] = True
    return [f"charge {c['id']} void"], True


def run_quote(db: dict, args) -> tuple[list[str], bool]:
    if args.area not in AREAS:
        raise AppError(USAGE, f"unknown area {args.area}")
    lines, total = AREAS[args.area].commands.quote(db, args.customer, args.qty, args.on)
    return render(f"quote | {args.area} | {args.customer} | {args.on}", lines, total), False
'''

REPORTS = r'''"""Commands: statement (one customer, every area) and area-report (one area, every customer)."""
from __future__ import annotations

from __PKG__.areas.registry import AREAS
from __PKG__.core.errors import USAGE, AppError
from __PKG__.core.money import money
from __PKG__.customers.model import find_customer


def register(sub) -> None:
    statement = sub.add_parser("statement", help="a customer's charges in every area")
    statement.add_argument("customer")
    statement.set_defaults(handler=run_statement)
    report = sub.add_parser("area-report", help="count and sum of an area's charges")
    report.add_argument("area")
    report.set_defaults(handler=run_area_report)


def run_statement(db: dict, args) -> tuple[list[str], bool]:
    find_customer(db, args.customer)
    mine = [c for c in db["charges"] if c["customer"] == args.customer and not c["void"]]
    out = [f"{c['id']} | {c['area']} | {c['on']} | {money(c['total'])}" for c in mine]
    out.append(f"total | {money(sum(c['total'] for c in mine))}")
    return out, False


def run_area_report(db: dict, args) -> tuple[list[str], bool]:
    if args.area not in AREAS:
        raise AppError(USAGE, f"unknown area {args.area}")
    mine = [c for c in db["charges"] if c["area"] == args.area and not c["void"]]
    return [f"{args.area} | {len(mine)} charges | {money(sum(c['total'] for c in mine))}"], False
'''

CLI = r'''"""Command line entry point: python -m __PKG__ [--data PATH] COMMAND ... (docs/COMMANDS.md)."""
from __future__ import annotations

import argparse
import sys

from __PKG__.areas.registry import AREAS
from __PKG__.charges import commands as charge_commands
from __PKG__.core.errors import AppError
from __PKG__.customers import commands as customer_commands
from __PKG__.reports import commands as report_commands
from __PKG__.store.files import load, save


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="__PKG__")
    parser.add_argument("--data", default="data/__PKG__.json", help="the data file")
    sub = parser.add_subparsers(dest="command", required=True)
    customer_commands.register(sub)
    charge_commands.register(sub)
    report_commands.register(sub)
    for area in AREAS.values():
        area.commands.register(sub)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        db = load(args.data)
        out, changed = args.handler(db, args)
        if changed:
            save(args.data, db)
    except AppError as exc:
        print(f"error: {exc.message}", file=sys.stderr)
        return exc.code
    for text in out:
        print(text)
    return 0
'''

HELPER = r'''"""Test helper: runs the command line in process on a data file in a temp directory."""
from __future__ import annotations

import contextlib
import io
import json
import shlex
import shutil
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent


def pytest_configure(config) -> None:
    config.addinivalue_line("markers", "feature(*ids): the feature ids a test checks")


class App:
    def __init__(self, data: Path):
        self.data = data

    def run(self, command: str) -> tuple[int, list[str], str]:
        from __PKG__ import cli

        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            try:
                code = cli.main(["--data", str(self.data), *shlex.split(command)])
            except SystemExit as exc:
                code = exc.code
        errors = err.getvalue().strip().splitlines()
        return code, out.getvalue().splitlines(), errors[-1] if errors else ""

    def steps(self, commands: list[str]) -> None:
        for command in commands:
            code, _, err = self.run(command)
            assert code == 0, f"{command}: exit {code}: {err}"

    def out(self, command: str) -> list[str]:
        code, out, err = self.run(command)
        assert code == 0, f"{command}: exit {code}: {err}"
        return out

    def pick(self, command: str, labels: list[str]) -> list[str]:
        return [x for x in self.out(command) if x.startswith(tuple(f"{label} |" for label in labels))]

    def kinds(self, command: str, kind: str) -> list[str]:
        return [x for x in self.out(command) if x.split(" | ")[0].endswith(f" {kind}")]

    def error(self, command: str) -> list:
        code, out, err = self.run(command)
        assert out == [], out
        return [code, err]

    def format(self) -> list:
        raw = json.loads(self.data.read_text(encoding="utf-8"))
        return [raw["version"], sorted({k for r in raw["customers"] for k in r}),
                sorted({k for r in raw["charges"] for k in r})]


@pytest.fixture
def app(tmp_path) -> App:
    return App(tmp_path / "data.json")


@pytest.fixture
def old(tmp_path) -> App:
    shutil.copyfile(__FIXTURE__, tmp_path / "data.json")
    return App(tmp_path / "data.json")
'''


def format_py(state: State) -> str:
    steps = "".join(f"    ({v}, {r!r}, {o!r}, {n!r}),\n" for v, r, o, n in state.steps)
    return ('"""The data file format (docs/FORMAT.md): its version and the stored key of each field."""\n\n'
            f"VERSION = {state.version}\n\n"
            f"CUSTOMER_KEYS = {json.dumps(state.keys['customer'], indent=4)}\n\n"
            f"CHARGE_KEYS = {json.dumps(state.keys['charge'], indent=4)}\n\n"
            "# (version that made the change, record, old key, new key), oldest first.\n"
            f"STEPS = [\n{steps}]\n")


def registry_py(state: State) -> str:
    imports = "".join(f"from __PKG__.areas.{a} import commands as {a}_commands\n" for a in state.areas)
    entries = "".join(f'    "{a}": SimpleNamespace(commands={a}_commands),\n' for a in state.areas)
    return ('"""Every area the product bills for. A new area is added here and under areas/."""\n'
            "from __future__ import annotations\n\nfrom types import SimpleNamespace\n\n"
            f"{imports}\nAREAS = {{\n{entries}}}\n")


def product_files(state: State) -> dict[str, str]:
    """Every code file of the product in this State, keyed by path under the repo."""
    files = {
        "__PKG__/__init__.py": '"""__PKG__: a billing desk for many service areas."""\n',
        "__PKG__/__main__.py": "import sys\n\nfrom __PKG__.cli import main\n\nsys.exit(main())\n",
        "__PKG__/cli.py": CLI,
        "__PKG__/core/__init__.py": "", "__PKG__/core/money.py": MONEY, "__PKG__/core/dates.py": DATES,
        "__PKG__/core/errors.py": ERRORS,
        "__PKG__/store/__init__.py": "", "__PKG__/store/files.py": FILES, "__PKG__/store/migrate.py": MIGRATE,
        "__PKG__/store/format.py": format_py(state),
        "__PKG__/customers/__init__.py": "",
        "__PKG__/customers/model.py": CUSTOMER_MODEL.replace("__TIERS__", repr(TIERS)).replace("__REGIONS__", repr(REGIONS)),
        "__PKG__/customers/commands.py": CUSTOMER_COMMANDS,
        "__PKG__/charges/__init__.py": "", "__PKG__/charges/model.py": CHARGE_MODEL,
        "__PKG__/charges/commands.py": CHARGE_COMMANDS,
        "__PKG__/reports/__init__.py": "", "__PKG__/reports/commands.py": REPORTS,
        "__PKG__/areas/__init__.py": "", "__PKG__/areas/registry.py": registry_py(state),
    }
    for area in state.areas.values():
        files.update(area_files(area))
    return {k.replace("__PKG__", state.package): v.replace("__PKG__", state.package) for k, v in files.items()}


def helper(package: str, fixture: str) -> str:
    return HELPER.replace("__PKG__", package).replace("__FIXTURE__", fixture)


def write_tree(dest: Path, files: dict[str, str]) -> None:
    for rel, text in sorted(files.items()):
        path = dest / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
