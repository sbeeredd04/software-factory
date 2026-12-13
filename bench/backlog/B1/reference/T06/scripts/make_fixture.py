"""Rebuild data/lockbay.db, the facility's records from opening day to 2026-03-10.

    python scripts/make_fixture.py [OUT]

The history is generated through the command line, exactly as the front desk would have typed
it, so every record in the file obeys the rules of the program version that wrote it. The
random choices come from a fixed seed: running the script twice gives the same file.
"""
from __future__ import annotations

import contextlib
import io
import random
import sqlite3
import sys
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from lockbay import cli  # noqa: E402

OPENING = date(2025, 1, 2)
LAST_DAY = date(2026, 3, 10)
SEED = 20250102

FIRST_NAMES = ["Ada", "Ben", "Cora", "Dev", "Eli", "Fay", "Gus", "Hana", "Ivo", "Jun", "Kai", "Lena", "Milo",
               "Nora", "Otto", "Pia", "Quin", "Rosa", "Saul", "Tess", "Uma", "Vic", "Wren", "Xavi", "Yara",
               "Zane", "Abel", "Bea", "Cyd", "Dora", "Emil", "Flo", "Gia", "Hugo", "Iris", "Jory", "Kit",
               "Lou", "Mae", "Ned", "Oona", "Pete", "Rhea", "Sid", "Tali", "Ugo", "Vera", "Will"]
LAST_NAMES = ["Abbot", "Brook", "Cole", "Dunn", "Ellis", "Ford", "Grant", "Hale", "Irwin", "Judd", "Keane",
              "Lowe", "Marsh", "Nash", "Oakes", "Pryce", "Quill", "Reyes", "Shaw", "Tate"]

UNITS = (
    [(f"A1{n:02d}", "5x5", "45.00", False) for n in range(1, 9)]
    + [(f"A1{n:02d}", "5x10", "75.00", False) for n in range(9, 19)]
    + [(f"B2{n:02d}", "10x10", "125.00", True) for n in range(1, 13)]
    + [(f"B2{n:02d}", "5x10", "85.00", True) for n in range(13, 19)]
    + [(f"C3{n:02d}", "10x15", "165.00", False) for n in range(1, 9)]
    + [(f"C3{n:02d}", "10x20", "210.00", False) for n in range(9, 15)]
    + [(f"C3{n:02d}", "10x30", "295.00", False) for n in range(15, 18)]
)
FEATURES = {"A": ["ground-floor"], "B": ["elevator"], "C": ["drive-up", "ground-floor"]}
PRODUCTS = [("LOCK-DISC", "Disc lock", "14.99", False), ("BOX-M", "Moving box medium", "2.50", False),
            ("TAPE", "Packing tape", "4.25", False), ("COVER-MAT", "Mattress cover", "9.00", False)]


class Desk:
    """Types commands into the program and keeps what they print."""

    def __init__(self, db: Path) -> None:
        self.db = db
        self.failures = 0

    def run(self, *argv: str) -> list[str]:
        out = io.StringIO()
        err = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = cli.main(["--db", str(self.db), *argv])
        if code != 0:
            self.failures += 1
            return []
        return out.getvalue().splitlines()

    def must(self, *argv: str) -> list[str]:
        out = io.StringIO()
        err = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = cli.main(["--db", str(self.db), *argv])
        if code != 0:
            raise SystemExit(f"{' '.join(argv)} failed: {err.getvalue().strip()}")
        return out.getvalue().splitlines()


class Books:
    """Read-only questions about the file, for deciding what happens next."""

    def __init__(self, db: Path) -> None:
        self.db = db

    def rows(self, sql: str, params=()) -> list[sqlite3.Row]:
        conn = sqlite3.connect(str(self.db))
        conn.row_factory = sqlite3.Row
        try:
            return conn.execute(sql, params).fetchall()
        finally:
            conn.close()

    def available_units(self) -> list[str]:
        return [row["id"] for row in self.rows("SELECT id FROM units WHERE status = 'available' ORDER BY id")]

    def open_leases(self) -> list[sqlite3.Row]:
        return self.rows("SELECT * FROM leases WHERE end_on IS NULL ORDER BY id")

    def tenants_without_lease(self) -> list[str]:
        return [row["id"] for row in self.rows(
            "SELECT id FROM tenants WHERE id NOT IN (SELECT tenant_id FROM leases WHERE end_on IS NULL) ORDER BY id")]

    def open_invoices(self) -> list[sqlite3.Row]:
        return self.rows(
            "SELECT i.*, i.rent_cents + i.insurance_cents + i.admin_fee_cents + i.late_fee_cents - i.promo_cents"
            " - COALESCE((SELECT SUM(amount_cents) FROM allocations a WHERE a.invoice_id = i.id), 0)"
            " - COALESCE((SELECT amount_cents FROM write_offs w WHERE w.invoice_id = i.id), 0) AS owed"
            " FROM invoices i ORDER BY i.id")


def cents_text(cents: int) -> str:
    return f"{cents // 100}.{cents % 100:02d}"


class History:
    def __init__(self, db: Path) -> None:
        self.desk = Desk(db)
        self.books = Books(db)
        self.rng = random.Random(SEED)
        self.names = [(f, LAST_NAMES[i % len(LAST_NAMES)]) for i, f in enumerate(FIRST_NAMES)]
        self.next_name = 0
        self.profile: dict[str, str] = {}
        self.pay_day: dict[int, date] = {}

    def setup(self) -> None:
        d = OPENING.isoformat()
        self.desk.must("set-facility", "--name", "Harbor Lane Storage", "--phone", "555-0100", "--on", d)
        for unit_id, dims, rate, climate in UNITS:
            argv = ["add-unit", unit_id, dims, rate, "--on", d]
            if climate:
                argv.append("--climate")
            self.desk.must(*argv)
            for feature in FEATURES[unit_id[0]]:
                self.desk.must("feature", unit_id, feature, "--on", d)
        self.desk.must("add-promo", "OPEN25", "25", "--until", "2025-03-31", "--on", d)
        self.desk.must("add-promo", "SPRING10", "10", "--until", "2025-06-30", "--on", d)
        self.desk.must("add-promo", "FRIEND15", "15", "--on", d)
        for sku, name, price, untaxed in PRODUCTS:
            argv = ["add-product", sku, name, price, "--on", d]
            if untaxed:
                argv.append("--untaxed")
            self.desk.must(*argv)
            self.desk.must("restock", sku, "200", "--on", d)

    def new_tenant(self, day: date) -> str | None:
        if self.next_name >= len(self.names):
            return None
        first, last = self.names[self.next_name]
        self.next_name += 1
        tenant_id = f"{first.lower()}-{last.lower()}"
        phone = f"555-{1000 + self.next_name * 37:04d}"
        email = f"{first.lower()}.{last.lower()}@example.com"
        self.desk.must("add-tenant", tenant_id, f"{first} {last}", "--email", email, "--phone", phone,
                       "--on", day.isoformat())
        roll = self.rng.random()
        self.profile[tenant_id] = "prompt" if roll < 0.62 else "slow" if roll < 0.88 else "poor"
        return tenant_id

    def promo_for(self, day: date) -> str | None:
        if day <= date(2025, 3, 31) and self.rng.random() < 0.6:
            return "OPEN25"
        if day <= date(2025, 6, 30) and self.rng.random() < 0.3:
            return "SPRING10"
        if self.rng.random() < 0.1:
            return "FRIEND15"
        return None

    def move_ins(self, day: date) -> None:
        free_units = self.books.available_units()
        if not free_units:
            return
        chance = 0.55 if day < date(2025, 3, 1) else 0.16
        if self.rng.random() >= chance:
            return
        waiting = self.books.tenants_without_lease()
        returning = [t for t in waiting if self.rng.random() < 0.05]
        tenant_id = returning[0] if returning else self.new_tenant(day)
        if tenant_id is None:
            return
        unit_id = self.rng.choice(free_units)
        plan = self.rng.choice(["none", "none", "p2000", "p5000", "p10000"])
        argv = ["move-in", unit_id, tenant_id, "--insurance", plan, "--on", day.isoformat()]
        promo = self.promo_for(day)
        if promo:
            argv += ["--promo", promo]
        self.desk.must(*argv)

    def payment_day(self, tenant_id: str, due: date) -> date | None:
        profile = self.profile.get(tenant_id, "prompt")
        if profile == "prompt":
            return due + timedelta(days=self.rng.randint(0, 4))
        if profile == "slow":
            return due + timedelta(days=self.rng.randint(2, 14))
        if self.rng.random() < 0.35:
            return None
        return due + timedelta(days=self.rng.randint(15, 70))

    def payments(self, day: date) -> None:
        for row in self.books.open_invoices():
            if row["owed"] <= 0:
                continue
            due = date.fromisoformat(row["due_on"])
            if row["id"] not in self.pay_day:
                self.pay_day[row["id"]] = self.payment_day(row["tenant_id"], due)
            when = self.pay_day[row["id"]]
            if when is None or when > day:
                continue
            method = self.rng.choice(["card", "card", "card", "cash", "check"])
            amount = row["owed"]
            if self.profile.get(row["tenant_id"]) == "poor" and self.rng.random() < 0.4:
                amount = max(amount // 2, 100)
                self.pay_day[row["id"]] = day + timedelta(days=self.rng.randint(10, 30))
            if self.rng.random() < 0.04:
                amount += 2500
            self.desk.must("pay", row["tenant_id"], cents_text(amount), "--method", method, "--on", day.isoformat())

    def move_outs(self, day: date) -> None:
        owing = {row["tenant_id"] for row in self.books.open_invoices() if row["owed"] > 0}
        for lease in self.books.open_leases():
            if lease["tenant_id"] in owing or self.rng.random() >= 0.0025:
                continue
            if date.fromisoformat(lease["start_on"]) + timedelta(days=45) > day:
                continue
            self.desk.must("move-out", str(lease["id"]), "--on", day.isoformat())
            result = "damage" if self.rng.random() < 0.15 else "clean"
            self.desk.must("inspect", str(lease["id"]), "--result", result, "--on", day.isoformat())

    def front_desk(self, day: date) -> None:
        d = day.isoformat()
        for lease in self.books.open_leases():
            if self.rng.random() < 0.03:
                code = self.books.rows("SELECT gate_code FROM tenants WHERE id = ?", (lease["tenant_id"],))[0][0]
                self.desk.run("gate", code, "--on", d)
        if self.rng.random() < 0.02:
            self.desk.run("gate", f"{self.rng.randint(200000, 999999)}", "--on", d)
        if self.rng.random() < 0.08:
            sku = self.rng.choice(PRODUCTS)[0]
            self.desk.must("sell", f"{sku}:{self.rng.randint(1, 6)}", "--method", "card", "--on", d)
        if self.rng.random() < 0.01:
            unit_id = self.rng.choice(UNITS)[0]
            self.desk.must("work-order", unit_id, "door sticks", "--on", d)
        if day.day == 28 and day.month % 3 == 0:
            for order in self.books.rows("SELECT id FROM work_orders WHERE closed_on IS NULL"):
                self.desk.must("close-work-order", str(order["id"]), "--on", d)
        if day.weekday() == 4:
            self.desk.must("deposit", "--on", d)

    def special_days(self, day: date) -> None:
        d = day.isoformat()
        if d == "2025-02-10":
            self.desk.must("note", "ada-abbot", "prefers email", "--on", d)
        if d == "2025-05-02":
            self.desk.must("waitlist-add", "ben-brook", "XL", "--on", d)
        if d == "2025-07-15":
            self.desk.run("lead", "Gale Storm", "gale@example.com", "web", "--size", "M", "--on", d)
            self.desk.run("lead", "Hal Moon", "hal@example.com", "phone", "--on", d)
        if d == "2025-09-01":
            self.desk.must("set-rates", "--size", "M", "--rate", "89.00", "--on", d)
            for unit_id, dims, _, _ in UNITS:
                if unit_id.startswith("B") and dims == "10x10":
                    self.desk.must("set-rate", unit_id, "139.00", "--on", d)
        if d == "2025-10-06":
            self.auction(day)
        if d == "2025-11-20":
            credit = self.books.rows("SELECT tenant_id FROM payments ORDER BY id DESC LIMIT 40")
            for row in credit:
                if self.desk.run("refund", row["tenant_id"], "10.00", "--on", d):
                    break
        if day.day == 5:
            self.desk.must("send-statements", "--month", d[:7], "--on", d)
        if day.weekday() == 0:
            self.desk.must("reminders", "--on", d)
        if d == "2026-01-15":
            self.desk.must("rate-sweep", "--percent", "6", "--notice", d)
        if d == "2026-02-02":
            poor = sorted(t for t, p in self.profile.items() if p == "poor")
            for tenant_id in poor[:1]:
                self.desk.run("payment-plan", tenant_id, "--installments", "3", "--on", d)

    def auction(self, day: date) -> None:
        for lease in self.books.open_leases():
            standing = self.desk.run("tenant-card", lease["tenant_id"], "--on", day.isoformat())
            if "standing | lien" not in standing:
                continue
            lines = self.desk.run("schedule-auction", str(lease["id"]), "--on", day.isoformat())
            if lines:
                self.auction_day = day + timedelta(days=15)
                return

    def hold_auctions(self, day: date) -> None:
        if getattr(self, "auction_day", None) != day:
            return
        for row in self.books.rows("SELECT id FROM auctions WHERE status = 'scheduled'"):
            self.desk.run("hold-auction", str(row["id"]), "180.00", "--on", day.isoformat())

    def write_offs(self, day: date) -> None:
        if day.day != 15:
            return
        for row in self.books.open_invoices():
            if row["owed"] <= 0:
                continue
            ended = self.books.rows("SELECT end_on FROM leases WHERE id = ?", (row["lease_id"],))[0][0]
            if ended or (day - date.fromisoformat(row["due_on"])).days > 120:
                self.desk.run("write-off", str(row["id"]), "--reason", "uncollectable", "--on", day.isoformat())

    def run(self) -> None:
        self.setup()
        day = OPENING
        while day <= LAST_DAY:
            self.special_days(day)
            self.move_ins(day)
            self.payments(day)
            self.move_outs(day)
            self.front_desk(day)
            self.write_offs(day)
            self.hold_auctions(day)
            self.desk.must("nightly", "--on", day.isoformat())
            day += timedelta(days=1)


def main(argv: list[str]) -> int:
    out = Path(argv[0]) if argv else ROOT / "data" / "lockbay.db"
    if out.exists():
        out.unlink()
    out.parent.mkdir(parents=True, exist_ok=True)
    history = History(out)
    history.run()
    print(f"wrote {out} ({history.desk.failures} refused commands)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
