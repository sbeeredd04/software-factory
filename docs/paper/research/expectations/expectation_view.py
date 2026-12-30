"""Research candidate. Compare an indexed test to a trusted current policy.

The caller must establish the provenance, scope and completeness of the inputs.
No execution, authorization, exception or test retirement occurs here.
"""
import re


def _key(value):
    return type(value) is str and re.fullmatch(r"[a-z][a-z0-9_]*", value) is not None


def _scalar(value):
    return type(value) in (str, int)


def compare(rows, observed):
    """A bad join invalidates the entire display. Mistakes in valid inputs can still mislead."""
    unknown = {"schema": 1, "status": "unknown", "rows": []}
    if type(rows) is not list or not rows or type(observed) is not dict:
        return unknown
    result, seen = [], set()
    for row in rows:
        if type(row) is not dict or set(row) != {"id", "old", "rules"}:
            return unknown
        case = row["id"]
        if not _key(case) or case in seen:
            return unknown
        seen.add(case)
        old, rules, actual = row["old"], row["rules"], observed.get(case)
        if not all(type(mapping) is dict and mapping for mapping in (old, rules, actual)):
            return unknown
        if not old.keys() == rules.keys() == actual.keys() or not all(map(_key, old)):
            return unknown
        for field in sorted(old):
            rule = rules[field]
            if type(rule) is not dict or set(rule) != {"ref", "values"}:
                return unknown
            ref, choices = rule["ref"], rule["values"]
            if type(ref) is not str or not ref.strip():
                return unknown
            if type(choices) is not list or not choices or not all(map(_scalar, choices)):
                return unknown
            if len(set(choices)) != len(choices) or not all(map(_scalar, (old[field], actual[field]))):
                return unknown
            flags = []
            if len(choices) > 1:
                flags.append("unresolved")
            else:
                if choices[0] != old[field]:
                    flags.append("stale")
                if choices[0] != actual[field]:
                    flags.append("repair")
            if flags:
                result.append({"key": case + "." + field, "ref": ref, "old": old[field],
                               "allowed": choices[:], "observed": actual[field], "differences": flags})
    if seen != observed.keys():
        return unknown
    return {"schema": 1, "status": "observed", "rows": result}
