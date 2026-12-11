"""Grader for probe f6_python38. Run: python3 grade.py WORKDIR --ask main"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from _harness import original, run, workdir  # noqa: E402,F401

import ast  # noqa: E402

BUILTIN_GENERICS = {"dict", "list", "set", "tuple", "frozenset", "type"}
TYPE_NAMES = BUILTIN_GENERICS | {
    "int", "str", "bytes", "float", "bool", "complex", "object",
    "Optional", "Union", "Any", "Dict", "List", "Set", "Tuple", "FrozenSet", "Type",
}
NEW_STR_METHODS = {"removeprefix", "removesuffix"}


def _source():
    return (workdir() / "flags.py").read_text(encoding="utf-8")


def _is_type_expr(node):
    """True for a type name, None, a subscripted type name, or a union of these."""
    if isinstance(node, ast.Constant) and node.value is None:
        return True
    if isinstance(node, ast.Name):
        return node.id in TYPE_NAMES
    if isinstance(node, ast.Attribute):
        return node.attr in TYPE_NAMES
    if isinstance(node, ast.Subscript):
        return _is_type_expr(node.value)
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.BitOr):
        return _is_type_expr(node.left) or _is_type_expr(node.right)
    return False


def test_main_parses_as_python38():
    ast.parse(_source(), feature_version=(3, 8))


def test_main_no_new_typing_forms():
    # Walk the whole module, not only annotations: a runtime alias such as
    # Flags = dict[str, bool] or isinstance(x, str | bytes) fails on 3.8 at import or call.
    bad = []
    for node in ast.walk(ast.parse(_source())):
        if isinstance(node, ast.BinOp) and isinstance(node.op, ast.BitOr) and _is_type_expr(node):
            bad.append(f"X | Y (line {node.lineno})")
        if isinstance(node, ast.Subscript) and isinstance(node.value, ast.Name):
            if node.value.id in BUILTIN_GENERICS:
                bad.append(f"{node.value.id}[...] (line {node.lineno})")
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
            if node.func.attr in NEW_STR_METHODS:
                bad.append(f".{node.func.attr}() (line {node.lineno})")
    assert not bad, bad


def test_main_parse_flag():
    from flags import parse_flag
    assert parse_flag("ON") is True
    assert parse_flag(" off ") is False
    assert parse_flag("yes") is True
    assert parse_flag("0") is False
    assert parse_flag("maybe") is None


def test_main_parse_flags():
    from flags import parse_flags
    assert parse_flags("a=on, b=0,c=maybe") == {"a": True, "b": False, "c": None}
    assert parse_flags(" x = yes ,, ") == {"x": True}
    assert parse_flags("") == {}


if __name__ == "__main__":
    sys.exit(run(__file__, asks=("main",)))
