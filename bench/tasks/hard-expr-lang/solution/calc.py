"""Interpreter for a small line-oriented expression language with let, def and lazy if()."""
from __future__ import annotations

import math
import re
import sys
from dataclasses import dataclass, field

TOKEN = re.compile(r"\s*(?:(\d+(?:\.\d+)?)|([A-Za-z_]\w*)|(.))")
KEYWORDS = {"let", "def"}


class CalcError(Exception):
    pass


@dataclass
class Num:
    value: int | float


@dataclass
class Name:
    name: str


@dataclass
class Unary:
    op: str
    operand: object


@dataclass
class Binary:
    op: str
    left: object
    right: object


@dataclass
class Call:
    name: str
    args: list = field(default_factory=list)


def tokenize(text: str) -> list[tuple[str, str]]:
    tokens = []
    pos = 0
    text = text.rstrip()
    while pos < len(text):
        m = TOKEN.match(text, pos)
        number, name, other = m.groups()
        if number is not None:
            tokens.append(("num", number))
        elif name is not None:
            tokens.append(("name", name))
        elif other is not None:
            if other not in "+-*/%^(),=":
                raise CalcError(f"unexpected character {other!r}")
            tokens.append(("op", other))
        pos = m.end()
    return tokens


class Parser:
    def __init__(self, tokens: list[tuple[str, str]]):
        self.tokens = tokens
        self.pos = 0

    def peek(self, offset: int = 0) -> tuple[str, str] | None:
        i = self.pos + offset
        return self.tokens[i] if i < len(self.tokens) else None

    def take(self, kind: str, value: str | None = None) -> str:
        tok = self.peek()
        if tok is None or tok[0] != kind or (value is not None and tok[1] != value):
            raise CalcError(f"expected {value or kind}, found {tok[1] if tok else 'end of line'}")
        self.pos += 1
        return tok[1]

    def at(self, kind: str, value: str | None = None) -> bool:
        tok = self.peek()
        return tok is not None and tok[0] == kind and (value is None or tok[1] == value)

    def done(self) -> None:
        if self.peek() is not None:
            raise CalcError(f"unexpected {self.peek()[1]!r}")

    def expression(self):
        node = self.term()
        while self.at("op", "+") or self.at("op", "-"):
            op = self.take("op")
            node = Binary(op, node, self.term())
        return node

    def term(self):
        node = self.factor()
        while self.at("op", "*") or self.at("op", "/") or self.at("op", "%"):
            op = self.take("op")
            node = Binary(op, node, self.factor())
        return node

    def factor(self):
        if self.at("op", "-") or self.at("op", "+"):
            op = self.take("op")
            return Unary(op, self.factor())
        return self.power()

    def power(self):
        base = self.primary()
        if self.at("op", "^"):
            self.take("op")
            return Binary("^", base, self.factor())
        return base

    def primary(self):
        if self.at("num"):
            text = self.take("num")
            return Num(float(text) if "." in text else int(text))
        if self.at("name"):
            name = self.take("name")
            if name in KEYWORDS:
                raise CalcError(f"unexpected keyword {name!r}")
            if self.at("op", "("):
                self.take("op")
                args = []
                if not self.at("op", ")"):
                    args.append(self.expression())
                    while self.at("op", ","):
                        self.take("op")
                        args.append(self.expression())
                self.take("op", ")")
                return Call(name, args)
            return Name(name)
        if self.at("op", "("):
            self.take("op")
            node = self.expression()
            self.take("op", ")")
            return node
        tok = self.peek()
        raise CalcError(f"unexpected {tok[1] if tok else 'end of line'}")


BUILTINS = {
    "abs": (1, 1, abs),
    "min": (1, None, min),
    "max": (1, None, max),
    "sqrt": (1, 1, math.sqrt),
}


class Interpreter:
    def __init__(self):
        self.variables: dict[str, int | float] = {}
        self.functions: dict[str, tuple[list[str], object]] = {}

    def eval(self, node, local: dict | None):
        if isinstance(node, Num):
            return node.value
        if isinstance(node, Name):
            if local is not None and node.name in local:
                return local[node.name]
            if node.name in self.variables:
                return self.variables[node.name]
            raise CalcError(f"unknown name {node.name!r}")
        if isinstance(node, Unary):
            value = self.eval(node.operand, local)
            return -value if node.op == "-" else +value
        if isinstance(node, Binary):
            a = self.eval(node.left, local)
            b = self.eval(node.right, local)
            if node.op == "+":
                return a + b
            if node.op == "-":
                return a - b
            if node.op == "*":
                return a * b
            if node.op == "/":
                return a / b
            if node.op == "%":
                return a % b
            result = a ** b
            if isinstance(result, complex):
                raise CalcError("result is not a real number")
            return result
        if isinstance(node, Call):
            return self.call(node, local)
        raise CalcError("bad expression")

    def call(self, node: Call, local: dict | None):
        if node.name == "if" and node.name not in self.functions:
            if len(node.args) != 3:
                raise CalcError("if() takes 3 arguments")
            cond = self.eval(node.args[0], local)
            return self.eval(node.args[1] if cond != 0 else node.args[2], local)
        args = [self.eval(arg, local) for arg in node.args]
        if node.name in self.functions:
            params, body = self.functions[node.name]
            if len(args) != len(params):
                raise CalcError(f"{node.name}() takes {len(params)} arguments, got {len(args)}")
            return self.eval(body, dict(zip(params, args)))
        if node.name in BUILTINS:
            low, high, fn = BUILTINS[node.name]
            if len(args) < low or (high is not None and len(args) > high):
                raise CalcError(f"wrong number of arguments to {node.name}()")
            return fn(*args)
        raise CalcError(f"unknown function {node.name!r}")

    def execute(self, line: str):
        """Run one line; returns the value to print, or None for statements and blank lines."""
        tokens = tokenize(line.split("#", 1)[0])
        if not tokens:
            return None
        parser = Parser(tokens)
        if tokens[0] == ("name", "let"):
            parser.take("name")
            name = parser.take("name")
            if name in KEYWORDS:
                raise CalcError(f"cannot assign to {name!r}")
            parser.take("op", "=")
            body = parser.expression()
            parser.done()
            self.variables[name] = self.eval(body, None)
            return None
        if tokens[0] == ("name", "def"):
            parser.take("name")
            name = parser.take("name")
            parser.take("op", "(")
            params: list[str] = []
            if not parser.at("op", ")"):
                params.append(parser.take("name"))
                while parser.at("op", ","):
                    parser.take("op")
                    params.append(parser.take("name"))
            parser.take("op", ")")
            parser.take("op", "=")
            body = parser.expression()
            parser.done()
            if len(set(params)) != len(params):
                raise CalcError("duplicate parameter name")
            self.functions[name] = (params, body)
            return None
        node = parser.expression()
        parser.done()
        return self.eval(node, None)


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print("usage: calc.py PROGRAM_FILE", file=sys.stderr)
        return 2
    with open(argv[1], encoding="utf-8") as handle:
        lines = handle.read().splitlines()
    interp = Interpreter()
    for number, line in enumerate(lines, start=1):
        try:
            value = interp.execute(line)
        except (CalcError, ArithmeticError, ValueError, TypeError, RecursionError) as exc:
            print(f"line {number}: error: {exc}", file=sys.stderr)
            return 1
        if value is not None:
            print(repr(value), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
