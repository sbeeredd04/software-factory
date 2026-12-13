import re

VERSION = re.compile(r"^v?(\d+)(?:\.(\d+))?(?:\.(\d+))?(?:-([0-9A-Za-z.-]+))?(?:\+[0-9A-Za-z.-]+)?$")


def parse(v):
    m = VERSION.match(v.strip())
    if not m:
        return None
    major, minor, patch, pre = m.groups()
    return (int(major), int(minor or 0), int(patch or 0), pre)


def key(v):
    major, minor, patch, pre = v
    # releases sort after prereleases
    return (major, minor, patch, 1 if pre is None else 0, pre or "")


def expand(comp):
    """Turn one comparator into a list of (op, version) pairs."""
    comp = comp.strip()
    if comp in ("", "*", "x", "X"):
        return []
    if comp.startswith("^"):
        v = parse(comp[1:].replace("x", "0").replace("*", "0"))
        major, minor, patch, pre = v
        if major > 0:
            upper = (major + 1, 0, 0, None)
        elif minor > 0:
            upper = (0, minor + 1, 0, None)
        else:
            upper = (0, 0, patch + 1, None)
        return [(">=", v), ("<", upper)]
    if comp.startswith("~"):
        body = comp.lstrip("~>")
        v = parse(body.replace("x", "0").replace("*", "0"))
        major, minor, patch, pre = v
        if body.count(".") == 0:
            return [(">=", v), ("<", (major + 1, 0, 0, None))]
        return [(">=", v), ("<", (major, minor + 1, 0, None))]
    m = re.match(r"^(>=|<=|>|<|=)?\s*(.*)$", comp)
    op, body = m.group(1) or "=", m.group(2)
    parts = body.lstrip("v").split(".")
    if op == "=" and (len(parts) < 3 or any(p in ("x", "X", "*") for p in parts)):
        nums = [int(p) for p in parts if p not in ("x", "X", "*")]
        if len(nums) == 1:
            return [(">=", (nums[0], 0, 0, None)), ("<", (nums[0] + 1, 0, 0, None))]
        if len(nums) == 2:
            return [(">=", (nums[0], nums[1], 0, None)), ("<", (nums[0], nums[1] + 1, 0, None))]
        return []
    v = parse(body.replace("x", "0").replace("*", "0"))
    if v is None:
        raise ValueError(comp)
    return [(op, v)]


def check(op, a, b):
    ka, kb = key(a), key(b)
    return {"=": ka == kb, ">": ka > kb, ">=": ka >= kb, "<": ka < kb, "<=": ka <= kb}[op]


def parse_range(rng):
    alternatives = []
    for part in rng.split("||"):
        part = part.strip()
        if " - " in part:
            lo, hi = part.split(" - ")
            alternatives.append([(">=", parse(lo)), ("<=", parse(hi))])
            continue
        part = re.sub(r"(>=|<=|>|<|=)\s+", r"\1", part)
        comps = []
        for c in part.split():
            comps.extend(expand(c))
        alternatives.append(comps)
    return alternatives


def satisfies(version, range):
    v = parse(version)
    if v is None:
        return False
    try:
        alternatives = parse_range(range)
    except (ValueError, TypeError, AttributeError):
        return False
    for comps in alternatives:
        if all(check(op, v, target) for op, target in comps):
            return True
    return False


def max_satisfying(versions, range):
    matching = [v for v in versions if satisfies(v, range)]
    if not matching:
        return None
    return max(matching, key=lambda v: key(parse(v)))
