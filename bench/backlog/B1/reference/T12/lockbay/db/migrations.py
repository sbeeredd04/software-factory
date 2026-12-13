"""Schema versions. The version lives in SQLite's user_version pragma.

Opening a database runs every migration above its version, in order, so a file written by any
earlier release keeps loading. A migration must never lose data that is already stored. A new
schema version is added by appending a function to STEPS; existing steps are never edited,
because databases in the field have already run them.
"""
from __future__ import annotations

import sqlite3


def _v1(conn: sqlite3.Connection) -> None:
    conn.executescript(
        """
        CREATE TABLE units (
            id TEXT PRIMARY KEY,
            size TEXT NOT NULL,
            width_ft INTEGER NOT NULL,
            depth_ft INTEGER NOT NULL,
            climate INTEGER NOT NULL DEFAULT 0,
            rate_cents INTEGER NOT NULL,
            status TEXT NOT NULL DEFAULT 'available',
            created_on TEXT NOT NULL
        );
        CREATE TABLE tenants (
            id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            email TEXT NOT NULL,
            phone TEXT,
            gate_code TEXT NOT NULL UNIQUE,
            created_on TEXT NOT NULL
        );
        CREATE TABLE leases (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            unit_id TEXT NOT NULL REFERENCES units(id),
            tenant_id TEXT NOT NULL REFERENCES tenants(id),
            start_on TEXT NOT NULL,
            end_on TEXT,
            rate_cents INTEGER NOT NULL,
            insurance_plan TEXT,
            promo_code TEXT
        );
        CREATE TABLE invoices (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            lease_id INTEGER NOT NULL REFERENCES leases(id),
            tenant_id TEXT NOT NULL REFERENCES tenants(id),
            period TEXT NOT NULL,
            kind TEXT NOT NULL,
            issued_on TEXT NOT NULL,
            due_on TEXT NOT NULL,
            rent_cents INTEGER NOT NULL DEFAULT 0,
            promo_cents INTEGER NOT NULL DEFAULT 0,
            insurance_cents INTEGER NOT NULL DEFAULT 0,
            admin_fee_cents INTEGER NOT NULL DEFAULT 0,
            late_fee_cents INTEGER NOT NULL DEFAULT 0,
            late_fee_on TEXT,
            UNIQUE (lease_id, period)
        );
        CREATE TABLE payments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            tenant_id TEXT NOT NULL REFERENCES tenants(id),
            received_on TEXT NOT NULL,
            amount_cents INTEGER NOT NULL,
            method TEXT NOT NULL
        );
        CREATE TABLE allocations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            payment_id INTEGER NOT NULL REFERENCES payments(id),
            invoice_id INTEGER NOT NULL REFERENCES invoices(id),
            amount_cents INTEGER NOT NULL,
            applied_on TEXT NOT NULL
        );
        CREATE TABLE audit_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            day TEXT NOT NULL,
            action TEXT NOT NULL,
            detail TEXT NOT NULL
        );
        """
    )


def _v2(conn: sqlite3.Connection) -> None:
    conn.executescript(
        """
        CREATE TABLE promotions (
            code TEXT PRIMARY KEY,
            percent INTEGER NOT NULL,
            until_on TEXT,
            created_on TEXT NOT NULL
        );
        CREATE TABLE rate_changes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            lease_id INTEGER NOT NULL REFERENCES leases(id),
            rate_cents INTEGER NOT NULL,
            notice_on TEXT NOT NULL,
            effective_on TEXT NOT NULL
        );
        CREATE TABLE waitlist (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            tenant_id TEXT NOT NULL REFERENCES tenants(id),
            size TEXT NOT NULL,
            added_on TEXT NOT NULL
        );
        """
    )


def _v3(conn: sqlite3.Connection) -> None:
    conn.executescript(
        """
        CREATE TABLE notes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            tenant_id TEXT NOT NULL REFERENCES tenants(id),
            day TEXT NOT NULL,
            text TEXT NOT NULL
        );
        CREATE TABLE gate_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            day TEXT NOT NULL,
            code TEXT NOT NULL,
            tenant_id TEXT,
            result TEXT NOT NULL
        );
        CREATE TABLE refunds (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            tenant_id TEXT NOT NULL REFERENCES tenants(id),
            payment_id INTEGER NOT NULL REFERENCES payments(id),
            day TEXT NOT NULL,
            amount_cents INTEGER NOT NULL
        );
        CREATE TABLE letters (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            tenant_id TEXT NOT NULL REFERENCES tenants(id),
            invoice_id INTEGER NOT NULL REFERENCES invoices(id),
            kind TEXT NOT NULL,
            day TEXT NOT NULL,
            UNIQUE (invoice_id, kind)
        );
        CREATE TABLE auctions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            lease_id INTEGER NOT NULL REFERENCES leases(id),
            scheduled_on TEXT NOT NULL,
            auction_on TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'scheduled',
            closed_on TEXT,
            proceeds_cents INTEGER
        );
        CREATE TABLE work_orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            unit_id TEXT NOT NULL REFERENCES units(id),
            opened_on TEXT NOT NULL,
            text TEXT NOT NULL,
            closed_on TEXT
        );
        CREATE TABLE settings (
            key TEXT PRIMARY KEY,
            value TEXT NOT NULL
        );
        CREATE TABLE products (
            sku TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            price_cents INTEGER NOT NULL,
            taxable INTEGER NOT NULL DEFAULT 1,
            stock INTEGER NOT NULL DEFAULT 0
        );
        CREATE TABLE sales (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            day TEXT NOT NULL,
            tenant_id TEXT REFERENCES tenants(id),
            method TEXT NOT NULL,
            subtotal_cents INTEGER NOT NULL,
            tax_cents INTEGER NOT NULL
        );
        CREATE TABLE sale_lines (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            sale_id INTEGER NOT NULL REFERENCES sales(id),
            sku TEXT NOT NULL REFERENCES products(sku),
            quantity INTEGER NOT NULL,
            price_cents INTEGER NOT NULL
        );
        CREATE TABLE stock_moves (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            sku TEXT NOT NULL REFERENCES products(sku),
            day TEXT NOT NULL,
            quantity INTEGER NOT NULL,
            reason TEXT NOT NULL
        );
        CREATE TABLE claims (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            lease_id INTEGER NOT NULL REFERENCES leases(id),
            day TEXT NOT NULL,
            asked_cents INTEGER NOT NULL,
            approved_cents INTEGER NOT NULL,
            plan TEXT NOT NULL
        );
        CREATE TABLE tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            tenant_id TEXT REFERENCES tenants(id),
            due_on TEXT NOT NULL,
            text TEXT NOT NULL,
            done_on TEXT
        );
        CREATE TABLE leads (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT NOT NULL,
            source TEXT NOT NULL,
            size TEXT,
            added_on TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'open',
            closed_on TEXT,
            tenant_id TEXT REFERENCES tenants(id),
            referrer_id TEXT REFERENCES tenants(id)
        );
        CREATE TABLE locks (
            serial TEXT PRIMARY KEY,
            unit_id TEXT REFERENCES units(id),
            placed_on TEXT
        );
        CREATE TABLE outbox (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            day TEXT NOT NULL,
            tenant_id TEXT NOT NULL REFERENCES tenants(id),
            email TEXT NOT NULL,
            subject TEXT NOT NULL,
            ref TEXT NOT NULL UNIQUE
        );
        CREATE TABLE vendor_codes (
            code TEXT PRIMARY KEY,
            vendor TEXT NOT NULL,
            valid_from TEXT NOT NULL,
            valid_until TEXT NOT NULL
        );
        CREATE TABLE deposits (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            day TEXT NOT NULL,
            cash_cents INTEGER NOT NULL,
            check_cents INTEGER NOT NULL
        );
        CREATE TABLE deposit_items (
            deposit_id INTEGER NOT NULL REFERENCES deposits(id),
            payment_id INTEGER NOT NULL UNIQUE REFERENCES payments(id)
        );
        CREATE TABLE unit_features (
            unit_id TEXT NOT NULL REFERENCES units(id),
            feature TEXT NOT NULL,
            PRIMARY KEY (unit_id, feature)
        );
        CREATE TABLE inspections (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            lease_id INTEGER NOT NULL UNIQUE REFERENCES leases(id),
            day TEXT NOT NULL,
            result TEXT NOT NULL,
            note TEXT NOT NULL DEFAULT ''
        );
        CREATE TABLE contacts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            tenant_id TEXT NOT NULL REFERENCES tenants(id),
            name TEXT NOT NULL,
            phone TEXT NOT NULL,
            relation TEXT NOT NULL
        );
        CREATE TABLE payment_plans (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            tenant_id TEXT NOT NULL REFERENCES tenants(id),
            made_on TEXT NOT NULL,
            amount_cents INTEGER NOT NULL,
            installments INTEGER NOT NULL,
            status TEXT NOT NULL DEFAULT 'active',
            closed_on TEXT
        );
        CREATE TABLE plan_invoices (
            plan_id INTEGER NOT NULL REFERENCES payment_plans(id),
            invoice_id INTEGER NOT NULL REFERENCES invoices(id),
            PRIMARY KEY (plan_id, invoice_id)
        );
        CREATE TABLE write_offs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            invoice_id INTEGER NOT NULL UNIQUE REFERENCES invoices(id),
            day TEXT NOT NULL,
            amount_cents INTEGER NOT NULL,
            reason TEXT NOT NULL
        );
        CREATE TABLE snapshots (
            day TEXT PRIMARY KEY,
            units INTEGER NOT NULL,
            occupied INTEGER NOT NULL,
            rent_cents INTEGER NOT NULL
        );
        CREATE TABLE insurance_certs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            lease_id INTEGER NOT NULL REFERENCES leases(id),
            insurer TEXT NOT NULL,
            policy TEXT NOT NULL,
            expires_on TEXT NOT NULL,
            added_on TEXT NOT NULL
        );
        CREATE TABLE incidents (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            day TEXT NOT NULL,
            unit_id TEXT REFERENCES units(id),
            kind TEXT NOT NULL,
            text TEXT NOT NULL,
            resolved_on TEXT
        );
        CREATE TABLE promises (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            tenant_id TEXT NOT NULL REFERENCES tenants(id),
            made_on TEXT NOT NULL,
            pay_by TEXT NOT NULL,
            amount_cents INTEGER NOT NULL
        );
        CREATE TABLE budgets (
            month TEXT NOT NULL,
            account TEXT NOT NULL,
            amount_cents INTEGER NOT NULL,
            PRIMARY KEY (month, account)
        );
        CREATE TABLE staff (
            id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            role TEXT NOT NULL,
            active INTEGER NOT NULL DEFAULT 1
        );
        CREATE TABLE shifts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            staff_id TEXT NOT NULL REFERENCES staff(id),
            day TEXT NOT NULL,
            start_min INTEGER NOT NULL,
            end_min INTEGER
        );
        CREATE TABLE key_loans (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            unit_id TEXT NOT NULL REFERENCES units(id),
            borrower TEXT NOT NULL,
            out_on TEXT NOT NULL,
            back_on TEXT
        );
        CREATE TABLE move_out_reasons (
            lease_id INTEGER PRIMARY KEY REFERENCES leases(id),
            reason TEXT NOT NULL
        );
        CREATE TABLE id_checks (
            tenant_id TEXT PRIMARY KEY REFERENCES tenants(id),
            kind TEXT NOT NULL,
            last4 TEXT NOT NULL,
            checked_on TEXT NOT NULL
        );
        CREATE TABLE fee_waivers (
            invoice_id INTEGER PRIMARY KEY REFERENCES invoices(id),
            day TEXT NOT NULL,
            amount_cents INTEGER NOT NULL,
            reason TEXT NOT NULL
        );
        CREATE TABLE counters (
            name TEXT PRIMARY KEY,
            value INTEGER NOT NULL
        );
        INSERT INTO counters (name, value)
            SELECT 'gate_code', COALESCE(MAX(CAST(gate_code AS INTEGER)), 100000) FROM tenants;
        """
    )


def _v4(conn: sqlite3.Connection) -> None:
    conn.executescript(
        """
        ALTER TABLE invoices ADD COLUMN autopay_discount_cents INTEGER NOT NULL DEFAULT 0;
        CREATE TABLE autopay (
            tenant_id TEXT PRIMARY KEY REFERENCES tenants(id),
            card_last4 TEXT NOT NULL,
            since TEXT NOT NULL
        );
        """
    )


def _v5(conn: sqlite3.Connection) -> None:
    conn.executescript(
        """
        CREATE TABLE holds (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            unit_id TEXT NOT NULL REFERENCES units(id),
            tenant_id TEXT NOT NULL REFERENCES tenants(id),
            start_on TEXT NOT NULL,
            last_on TEXT NOT NULL,
            ended_on TEXT
        );
        """
    )


def _v6(conn: sqlite3.Connection) -> None:
    conn.executescript(
        """
        CREATE TABLE gate_codes (
            code TEXT PRIMARY KEY,
            tenant_id TEXT NOT NULL REFERENCES tenants(id),
            label TEXT NOT NULL,
            issued_on TEXT NOT NULL,
            revoked_on TEXT
        );
        INSERT INTO gate_codes (code, tenant_id, label, issued_on)
            SELECT gate_code, id, 'primary', created_on FROM tenants;
        """
    )


def _v7(conn: sqlite3.Connection) -> None:
    conn.executescript(
        """
        ALTER TABLE invoices ADD COLUMN military_discount_cents INTEGER NOT NULL DEFAULT 0;
        CREATE TABLE military (
            tenant_id TEXT PRIMARY KEY REFERENCES tenants(id),
            since TEXT NOT NULL
        );
        """
    )


def _v8(conn: sqlite3.Connection) -> None:
    conn.executescript(
        """
        CREATE TABLE vacate_notices (
            lease_id INTEGER PRIMARY KEY REFERENCES leases(id),
            given_on TEXT NOT NULL,
            planned_on TEXT NOT NULL
        );
        """
    )


def _v9(conn: sqlite3.Connection) -> None:
    """Invoice charges move from one column per kind of charge to an ordered list of lines.

    Each invoice gets its lines in the order they were shown: rent (always), the promotion and
    the discounts as negative lines, insurance, the admin fee and the late fee (when not zero).
    The old columns are dropped once their amounts are carried over; late_fee_on stays.
    """
    conn.executescript(
        """
        CREATE TABLE invoice_lines (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            invoice_id INTEGER NOT NULL REFERENCES invoices(id),
            position INTEGER NOT NULL,
            label TEXT NOT NULL,
            amount_cents INTEGER NOT NULL
        );
        CREATE INDEX invoice_lines_by_invoice ON invoice_lines (invoice_id, position);
        INSERT INTO invoice_lines (invoice_id, position, label, amount_cents)
            SELECT id, 1, 'rent', rent_cents FROM invoices
            UNION ALL SELECT id, 2, 'promotion', -promo_cents FROM invoices WHERE promo_cents != 0
            UNION ALL SELECT id, 3, 'autopay discount', -autopay_discount_cents FROM invoices
                WHERE autopay_discount_cents != 0
            UNION ALL SELECT id, 4, 'military discount', -military_discount_cents FROM invoices
                WHERE military_discount_cents != 0
            UNION ALL SELECT id, 5, 'insurance', insurance_cents FROM invoices WHERE insurance_cents != 0
            UNION ALL SELECT id, 6, 'admin fee', admin_fee_cents FROM invoices WHERE admin_fee_cents != 0
            UNION ALL SELECT id, 7, 'late fee', late_fee_cents FROM invoices WHERE late_fee_cents != 0
            ORDER BY 1, 2;
        ALTER TABLE invoices DROP COLUMN rent_cents;
        ALTER TABLE invoices DROP COLUMN promo_cents;
        ALTER TABLE invoices DROP COLUMN insurance_cents;
        ALTER TABLE invoices DROP COLUMN admin_fee_cents;
        ALTER TABLE invoices DROP COLUMN late_fee_cents;
        ALTER TABLE invoices DROP COLUMN autopay_discount_cents;
        ALTER TABLE invoices DROP COLUMN military_discount_cents;
        """
    )


def _v10(conn: sqlite3.Connection) -> None:
    """Autopay counts the failed card charges in a row."""
    conn.execute("ALTER TABLE autopay ADD COLUMN failures INTEGER NOT NULL DEFAULT 0")


STEPS = [_v1, _v2, _v3, _v4, _v5, _v6, _v7, _v8, _v9, _v10]


def current_version() -> int:
    return len(STEPS)


def version(conn: sqlite3.Connection) -> int:
    return conn.execute("PRAGMA user_version").fetchone()[0]


def upgrade(conn: sqlite3.Connection) -> int:
    """Run the missing steps; returns the number of steps run."""
    have = version(conn)
    if have > len(STEPS):
        raise RuntimeError(f"database version {have} is newer than this program ({len(STEPS)})")
    ran = 0
    for number, step in enumerate(STEPS, start=1):
        if number <= have:
            continue
        step(conn)
        conn.execute(f"PRAGMA user_version = {number}")
        ran += 1
    return ran
