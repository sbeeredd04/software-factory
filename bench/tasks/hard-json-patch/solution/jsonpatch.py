"""RFC 6902 JSON Patch over RFC 6901 JSON Pointers, for plain Python JSON values."""
from __future__ import annotations

import copy
import re
from typing import Any

_INDEX = re.compile(r"(?:0|[1-9][0-9]*)\Z")
_MISSING = object()


class JsonPatchError(Exception):
    """Raised when a patch is malformed or an operation cannot be applied."""


def parse_pointer(pointer: Any) -> list[str]:
    if not isinstance(pointer, str):
        raise JsonPatchError(f"pointer must be a string: {pointer!r}")
    if pointer == "":
        return []
    if not pointer.startswith("/"):
        raise JsonPatchError(f"pointer must start with '/': {pointer!r}")
    tokens = []
    for raw in pointer[1:].split("/"):
        if re.search(r"~(?![01])", raw):
            raise JsonPatchError(f"bad escape in pointer {pointer!r}")
        tokens.append(raw.replace("~1", "/").replace("~0", "~"))
    return tokens


def _index(container: list, token: str, allow_end: bool) -> int:
    if token == "-" and allow_end:
        return len(container)
    if not _INDEX.match(token):
        raise JsonPatchError(f"bad array index {token!r}")
    index = int(token)
    limit = len(container) if allow_end else len(container) - 1
    if index > limit:
        raise JsonPatchError(f"array index {index} out of range")
    return index


def _resolve(doc: Any, tokens: list[str]) -> Any:
    node = doc
    for token in tokens:
        if isinstance(node, dict):
            if token not in node:
                raise JsonPatchError(f"no member {token!r}")
            node = node[token]
        elif isinstance(node, list):
            node = node[_index(node, token, allow_end=False)]
        else:
            raise JsonPatchError(f"cannot descend into {type(node).__name__}")
    return node


def _add(doc: Any, tokens: list[str], value: Any) -> Any:
    if not tokens:
        return value
    parent = _resolve(doc, tokens[:-1])
    last = tokens[-1]
    if isinstance(parent, dict):
        parent[last] = value
    elif isinstance(parent, list):
        parent.insert(_index(parent, last, allow_end=True), value)
    else:
        raise JsonPatchError("parent is not a container")
    return doc


def _remove(doc: Any, tokens: list[str]) -> Any:
    if not tokens:
        raise JsonPatchError("cannot remove the whole document")
    parent = _resolve(doc, tokens[:-1])
    last = tokens[-1]
    if isinstance(parent, dict):
        if last not in parent:
            raise JsonPatchError(f"no member {last!r}")
        del parent[last]
    elif isinstance(parent, list):
        del parent[_index(parent, last, allow_end=False)]
    else:
        raise JsonPatchError("parent is not a container")
    return doc


def json_equal(a: Any, b: Any) -> bool:
    if isinstance(a, bool) or isinstance(b, bool):
        return isinstance(a, bool) and isinstance(b, bool) and a == b
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return a == b
    if isinstance(a, dict) and isinstance(b, dict):
        return a.keys() == b.keys() and all(json_equal(a[k], b[k]) for k in a)
    if isinstance(a, list) and isinstance(b, list):
        return len(a) == len(b) and all(json_equal(x, y) for x, y in zip(a, b))
    if a is None or b is None:
        return a is None and b is None
    return type(a) is type(b) and a == b


def _member(operation: dict, name: str) -> Any:
    value = operation.get(name, _MISSING)
    if value is _MISSING:
        raise JsonPatchError(f"operation is missing {name!r}: {operation!r}")
    return value


def _apply_one(doc: Any, operation: Any) -> Any:
    if not isinstance(operation, dict):
        raise JsonPatchError(f"operation must be an object: {operation!r}")
    op = _member(operation, "op")
    path = parse_pointer(_member(operation, "path"))
    if op == "add":
        return _add(doc, path, copy.deepcopy(_member(operation, "value")))
    if op == "remove":
        return _remove(doc, path)
    if op == "replace":
        value = copy.deepcopy(_member(operation, "value"))
        _resolve(doc, path)
        if not path:
            return value
        return _add(_remove(doc, path), path, value)
    if op in ("move", "copy"):
        source = parse_pointer(_member(operation, "from"))
        value = _resolve(doc, source)
        if op == "copy":
            return _add(doc, path, copy.deepcopy(value))
        if path[:len(source)] == source and len(path) > len(source):
            raise JsonPatchError("cannot move a value into one of its own children")
        if path == source:
            return doc
        return _add(_remove(doc, source), path, value)
    if op == "test":
        if not json_equal(_resolve(doc, path), _member(operation, "value")):
            raise JsonPatchError(f"test failed at {operation['path']!r}")
        return doc
    raise JsonPatchError(f"unknown op {op!r}")


def apply_patch(doc: Any, patch: list) -> Any:
    """Apply a JSON Patch atomically and return the new document; doc itself is never changed."""
    if not isinstance(patch, list):
        raise JsonPatchError("patch must be a list of operations")
    result = copy.deepcopy(doc)
    for operation in patch:
        result = _apply_one(result, operation)
    return result
