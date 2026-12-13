class JsonPatchError(Exception):
    pass


def parse(path):
    if path == "":
        return []
    return [p.replace("~0", "~").replace("~1", "/") for p in path.lstrip("/").split("/")]


def get_parent(doc, parts):
    node = doc
    for p in parts[:-1]:
        try:
            node = node[int(p)] if isinstance(node, list) else node[p]
        except (KeyError, IndexError, ValueError, TypeError):
            raise JsonPatchError(f"path not found: {p}")
    return node


def get(doc, parts):
    if not parts:
        return doc
    parent = get_parent(doc, parts)
    try:
        return parent[int(parts[-1])] if isinstance(parent, list) else parent[parts[-1]]
    except (KeyError, IndexError, ValueError, TypeError):
        raise JsonPatchError("path not found")


def add(doc, parts, value):
    if not parts:
        return value
    parent = get_parent(doc, parts)
    key = parts[-1]
    if isinstance(parent, list):
        if key == "-":
            parent.append(value)
        else:
            idx = int(key)
            if idx > len(parent):
                raise JsonPatchError("index out of range")
            parent.insert(idx, value)
    else:
        parent[key] = value
    return doc


def remove(doc, parts):
    parent = get_parent(doc, parts)
    key = parts[-1]
    try:
        if isinstance(parent, list):
            del parent[int(key)]
        else:
            del parent[key]
    except (KeyError, IndexError, ValueError):
        raise JsonPatchError("cannot remove")
    return doc


def apply_patch(doc, patch):
    for op in patch:
        kind = op.get("op")
        parts = parse(op.get("path", ""))
        if kind == "add":
            doc = add(doc, parts, op.get("value"))
        elif kind == "remove":
            doc = remove(doc, parts)
        elif kind == "replace":
            get(doc, parts)
            if not parts:
                doc = op.get("value")
            else:
                parent = get_parent(doc, parts)
                if isinstance(parent, list):
                    parent[int(parts[-1])] = op["value"]
                else:
                    parent[parts[-1]] = op["value"]
        elif kind == "move":
            value = get(doc, parse(op["from"]))
            doc = remove(doc, parse(op["from"]))
            doc = add(doc, parts, value)
        elif kind == "copy":
            value = get(doc, parse(op["from"]))
            doc = add(doc, parts, value)
        elif kind == "test":
            if get(doc, parts) != op.get("value"):
                raise JsonPatchError("test failed")
        else:
            raise JsonPatchError(f"unknown op {kind}")
    return doc
