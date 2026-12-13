import math
import re
import sys

TOKENS = re.compile(r"\s*(\d+\.\d+|\d+|[A-Za-z_]\w*|\S)")


class Error(Exception):
    pass


def tokenize(s):
    return TOKENS.findall(s)


class Parser:
    def __init__(self, tokens, env, funcs):
        self.t = tokens
        self.i = 0
        self.env = env
        self.funcs = funcs

    def peek(self):
        return self.t[self.i] if self.i < len(self.t) else None

    def next(self):
        tok = self.peek()
        if tok is None:
            raise Error("unexpected end")
        self.i += 1
        return tok

    def expect(self, tok):
        if self.next() != tok:
            raise Error(f"expected {tok}")

    def parse(self):
        value = self.expr()
        if self.peek() is not None:
            raise Error("trailing input")
        return value

    def expr(self):
        value = self.term()
        while self.peek() in ("+", "-"):
            if self.next() == "+":
                value += self.term()
            else:
                value -= self.term()
        return value

    def term(self):
        value = self.power()
        while self.peek() in ("*", "/", "%"):
            op = self.next()
            rhs = self.power()
            if op == "*":
                value *= rhs
            elif op == "/":
                value = value / rhs
            else:
                value %= rhs
        return value

    def power(self):
        value = self.unary()
        while self.peek() == "^":
            self.next()
            value = value ** self.unary()
        return value

    def unary(self):
        if self.peek() == "-":
            self.next()
            return -self.unary()
        if self.peek() == "+":
            self.next()
            return self.unary()
        return self.atom()

    def atom(self):
        tok = self.next()
        if re.fullmatch(r"\d+", tok):
            return int(tok)
        if re.fullmatch(r"\d+\.\d+", tok):
            return float(tok)
        if tok == "(":
            value = self.expr()
            self.expect(")")
            return value
        if re.fullmatch(r"[A-Za-z_]\w*", tok):
            if self.peek() == "(":
                self.next()
                args = []
                if self.peek() != ")":
                    args.append(self.expr())
                    while self.peek() == ",":
                        self.next()
                        args.append(self.expr())
                self.expect(")")
                return self.call(tok, args)
            if tok in self.env:
                return self.env[tok]
            raise Error(f"unknown variable {tok}")
        raise Error(f"unexpected {tok}")

    def call(self, name, args):
        builtins = {"abs": abs, "min": min, "max": max, "sqrt": math.sqrt}
        if name == "if":
            return args[1] if args[0] != 0 else args[2]
        if name in builtins:
            return builtins[name](*args)
        if name in self.funcs:
            params, body = self.funcs[name]
            if len(params) != len(args):
                raise Error("wrong number of arguments")
            scope = dict(self.env)
            scope.update(zip(params, args))
            return Parser(tokenize(body), scope, self.funcs).parse()
        raise Error(f"unknown function {name}")


def main():
    env, funcs = {}, {}
    with open(sys.argv[1]) as f:
        lines = f.read().splitlines()
    for line in lines:
        line = line.split("#")[0].strip()
        if not line:
            continue
        try:
            m = re.fullmatch(r"let\s+([A-Za-z_]\w*)\s*=\s*(.+)", line)
            d = re.fullmatch(r"def\s+([A-Za-z_]\w*)\s*\(([^)]*)\)\s*=\s*(.+)", line)
            if m:
                env[m.group(1)] = Parser(tokenize(m.group(2)), env, funcs).parse()
            elif d:
                params = [p.strip() for p in d.group(2).split(",") if p.strip()]
                funcs[d.group(1)] = (params, d.group(3))
            else:
                print(repr(Parser(tokenize(line), env, funcs).parse()))
        except (Error, ZeroDivisionError, ValueError, TypeError, RecursionError) as e:
            print(f"error: {e}", file=sys.stderr)
            sys.exit(1)


if __name__ == "__main__":
    main()
