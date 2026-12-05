"""A tiny SQL engine over CSV files: SELECT/WHERE/GROUP BY/ORDER BY/LIMIT with aggregates."""
from __future__ import annotations

import csv
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

NUMBER = re.compile(r"-?\d+(?:\.\d+)?\Z")
TOKEN = re.compile(r"\s*(?:('(?:[^']|'')*')|(\d+(?:\.\d+)?)|([A-Za-z_]\w*)|(<=|>=|<>|!=|[=<>(),*;-]))")
AGGREGATES = {"COUNT", "SUM", "AVG", "MIN", "MAX"}
KEYWORDS = {"SELECT", "FROM", "WHERE", "GROUP", "BY", "ORDER", "ASC", "DESC", "LIMIT", "AS", "AND", "OR",
            "NOT", "IS", "NULL"} | AGGREGATES


class QueryError(Exception):
    pass


@dataclass
class Item:
    agg: str | None   # None for a plain column
    column: str | None  # None for COUNT(*)
    name: str


@dataclass
class Query:
    star: bool
    items: list[Item]
    table: str
    where: object = None
    group_by: list[str] = field(default_factory=list)
    order_by: list[tuple[str, bool]] = field(default_factory=list)
    limit: int | None = None


# ---------------------------------------------------------------- lexing and parsing
def tokenize(sql: str) -> list[tuple[str, str]]:
    tokens, pos, sql = [], 0, sql.rstrip()
    while pos < len(sql):
        m = TOKEN.match(sql, pos)
        if not m or m.end() == pos:
            raise QueryError(f"unexpected text at {sql[pos:pos + 10]!r}")
        string, number, word, op = m.groups()
        if string is not None:
            tokens.append(("str", string[1:-1].replace("''", "'")))
        elif number is not None:
            tokens.append(("num", number))
        elif word is not None:
            tokens.append(("kw", word.upper()) if word.upper() in KEYWORDS else ("id", word))
        else:
            tokens.append(("op", op))
        pos = m.end()
    if tokens and tokens[-1] == ("op", ";"):
        tokens.pop()
    return tokens


class Parser:
    def __init__(self, tokens):
        self.tokens, self.pos = tokens, 0

    def peek(self, kind=None, value=None):
        tok = self.tokens[self.pos] if self.pos < len(self.tokens) else None
        if tok is None or (kind and tok[0] != kind) or (value and tok[1] != value):
            return None
        return tok

    def accept(self, kind, value=None):
        tok = self.peek(kind, value)
        if tok:
            self.pos += 1
        return tok

    def expect(self, kind, value=None):
        tok = self.accept(kind, value)
        if not tok:
            got = self.tokens[self.pos][1] if self.pos < len(self.tokens) else "end of query"
            raise QueryError(f"expected {value or kind}, got {got!r}")
        return tok[1]

    def query(self) -> Query:
        self.expect("kw", "SELECT")
        star, items = False, []
        if self.accept("op", "*"):
            star = True
        else:
            items.append(self.item())
            while self.accept("op", ","):
                items.append(self.item())
        self.expect("kw", "FROM")
        q = Query(star, items, self.expect("id"))
        if self.accept("kw", "WHERE"):
            q.where = self.disjunction()
        if self.accept("kw", "GROUP"):
            self.expect("kw", "BY")
            q.group_by.append(self.expect("id"))
            while self.accept("op", ","):
                q.group_by.append(self.expect("id"))
        if self.accept("kw", "ORDER"):
            self.expect("kw", "BY")
            q.order_by.append(self.order_key())
            while self.accept("op", ","):
                q.order_by.append(self.order_key())
        if self.accept("kw", "LIMIT"):
            text = self.expect("num")
            if not text.isdigit():
                raise QueryError("LIMIT needs a whole number")
            q.limit = int(text)
        if self.pos != len(self.tokens):
            raise QueryError(f"unexpected {self.tokens[self.pos][1]!r}")
        return q

    def item(self) -> Item:
        agg_tok = self.peek("kw")
        if agg_tok and agg_tok[1] in AGGREGATES:
            self.pos += 1
            agg = agg_tok[1]
            self.expect("op", "(")
            if self.accept("op", "*"):
                if agg != "COUNT":
                    raise QueryError(f"{agg}(*) is not allowed")
                column = None
            else:
                column = self.expect("id")
            self.expect("op", ")")
            default = f"{agg}({column or '*'})"
        else:
            agg, column = None, self.expect("id")
            default = column
        name = self.expect("id") if self.accept("kw", "AS") else default
        return Item(agg, column, name)

    def order_key(self) -> tuple[str, bool]:
        name = self.expect("id")
        if self.accept("kw", "DESC"):
            return name, True
        self.accept("kw", "ASC")
        return name, False

    def disjunction(self):
        node = self.conjunction()
        while self.accept("kw", "OR"):
            node = ("or", node, self.conjunction())
        return node

    def conjunction(self):
        node = self.negation()
        while self.accept("kw", "AND"):
            node = ("and", node, self.negation())
        return node

    def negation(self):
        if self.accept("kw", "NOT"):
            return ("not", self.negation())
        if self.accept("op", "("):
            node = self.disjunction()
            self.expect("op", ")")
            return node
        left = self.operand()
        if self.accept("kw", "IS"):
            negated = bool(self.accept("kw", "NOT"))
            self.expect("kw", "NULL")
            return ("isnull", left, negated)
        for op in ("=", "!=", "<>", "<=", ">=", "<", ">"):
            if self.accept("op", op):
                return ("cmp", "!=" if op == "<>" else op, left, self.operand())
        raise QueryError("expected a comparison")

    def operand(self):
        negative = bool(self.accept("op", "-"))
        tok = self.accept("num")
        if tok:
            return ("lit", ("-" if negative else "") + tok[1])
        if negative:
            raise QueryError("expected a number after '-'")
        tok = self.accept("str")
        if tok:
            return ("lit", tok[1])
        return ("col", self.expect("id"))


# ---------------------------------------------------------------- evaluation
def is_number(value: str) -> bool:
    return bool(NUMBER.match(value))


def to_number(value: str) -> int | float:
    return float(value) if "." in value else int(value)


def compare(a: str | None, b: str | None) -> int | None:
    if a is None or b is None:
        return None
    if is_number(a) and is_number(b):
        x, y = to_number(a), to_number(b)
    else:
        x, y = a, b
    return (x > y) - (x < y)


def sort_key(value: str | None):
    if value is None:
        return (0, 0)
    if is_number(value):
        return (1, to_number(value))
    return (2, value)


def evaluate(node, row: dict) -> bool | None:
    kind = node[0]
    if kind == "or":
        a, b = evaluate(node[1], row), evaluate(node[2], row)
        return True if (a or b) else (None if a is None or b is None else False)
    if kind == "and":
        a, b = evaluate(node[1], row), evaluate(node[2], row)
        return False if (a is False or b is False) else (None if a is None or b is None else True)
    if kind == "not":
        a = evaluate(node[1], row)
        return None if a is None else not a
    if kind == "isnull":
        is_null = value_of(node[1], row) is None
        return not is_null if node[2] else is_null
    c = compare(value_of(node[2], row), value_of(node[3], row))
    if c is None:
        return None
    return {"=": c == 0, "!=": c != 0, "<": c < 0, "<=": c <= 0, ">": c > 0, ">=": c >= 0}[node[1]]


def value_of(operand, row: dict) -> str | None:
    return operand[1] if operand[0] == "lit" else row[operand[1]]


def operand_columns(node) -> list[str]:
    if node is None:
        return []
    if node[0] in ("or", "and"):
        return operand_columns(node[1]) + operand_columns(node[2])
    if node[0] == "not":
        return operand_columns(node[1])
    operands = [node[1]] if node[0] == "isnull" else [node[2], node[3]]
    return [o[1] for o in operands if o[0] == "col"]


def format_number(value: int | float) -> str:
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return str(value) if isinstance(value, int) else repr(value)


def aggregate(item: Item, rows: list[dict]) -> str | None:
    if item.column is None:
        return str(len(rows))
    values = [r[item.column] for r in rows if r[item.column] is not None]
    if item.agg == "COUNT":
        return str(len(values))
    if not values:
        return None
    if item.agg in ("MIN", "MAX"):
        pick = min if item.agg == "MIN" else max
        return pick(values, key=sort_key)
    if not all(is_number(v) for v in values):
        raise QueryError(f"{item.agg}({item.column}) needs numeric values")
    numbers = [to_number(v) for v in values]
    total = sum(numbers)
    return format_number(total if item.agg == "SUM" else total / len(numbers))


def load_table(name: str) -> tuple[list[str], list[dict]]:
    path = Path(f"{name}.csv")
    if not path.is_file():
        raise QueryError(f"no such table: {name}")
    with path.open(newline="", encoding="utf-8") as handle:
        reader = csv.reader(handle)
        header = next(reader, None)
        if header is None:
            raise QueryError(f"table {name} has no header row")
        rows = []
        for raw in reader:
            raw = (raw + [""] * len(header))[:len(header)]
            rows.append({col: (val if val != "" else None) for col, val in zip(header, raw)})
    return header, rows


def run(sql: str) -> tuple[list[str], list[list[str | None]]]:
    q = Parser(tokenize(sql)).query()
    header, rows = load_table(q.table)
    known = set(header)
    used = operand_columns(q.where) + q.group_by + [i.column for i in q.items if i.column]
    for col in used:
        if col not in known:
            raise QueryError(f"no such column: {col}")
    if q.star:
        if q.group_by:
            raise QueryError("SELECT * cannot be grouped")
        q.items = [Item(None, col, col) for col in header]
    if q.where is not None:
        rows = [r for r in rows if evaluate(q.where, r) is True]
    names = [i.name for i in q.items]
    grouped = bool(q.group_by) or any(i.agg for i in q.items)
    if grouped:
        for item in q.items:
            if item.agg is None and item.column not in q.group_by:
                raise QueryError(f"column {item.column} must be grouped or aggregated")
        groups: dict[tuple, list[dict]] = {}
        for r in rows:
            groups.setdefault(tuple(r[c] for c in q.group_by), []).append(r)
        if not q.group_by:
            groups = {(): rows}
        records = []
        for members in groups.values():
            record = {c: members[0][c] for c in q.group_by}
            for item in q.items:
                record["\0" + item.name] = aggregate(item, members) if item.agg else members[0][item.column]
            records.append(record)
    else:
        records = [{**r, **{"\0" + i.name: r[i.column] for i in q.items}} for r in rows]
    for name, descending in reversed(q.order_by):
        if name in names:
            key = "\0" + name
        elif name in known and (not grouped or name in q.group_by):
            key = name
        else:
            raise QueryError(f"cannot order by {name}")
        records.sort(key=lambda rec: sort_key(rec[key]), reverse=descending)
    if q.limit is not None:
        records = records[:q.limit]
    return names, [[rec["\0" + n] for n in names] for rec in records]


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print('usage: query.py "<SQL>"', file=sys.stderr)
        return 2
    try:
        names, rows = run(argv[1])
    except QueryError as exc:
        print(f"query: {exc}", file=sys.stderr)
        return 1
    writer = csv.writer(sys.stdout)
    writer.writerow(names)
    for row in rows:
        writer.writerow(["" if v is None else v for v in row])
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
