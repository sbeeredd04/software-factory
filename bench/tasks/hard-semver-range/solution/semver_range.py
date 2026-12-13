"""npm-style semver range matching, following node-semver's satisfies/maxSatisfying (default options)."""
from __future__ import annotations

import re
from functools import cmp_to_key

MAX_LENGTH = 256
MAX_SAFE_INTEGER = 2**53 - 1

NUM = r"0|[1-9]\d*"
NONNUM = r"\d*[a-zA-Z-][a-zA-Z0-9-]*"
PREID = f"(?:{NUM}|{NONNUM})"
PRERELEASE = rf"(?:-({PREID}(?:\.{PREID})*))"
BUILDID = r"[a-zA-Z0-9-]+"
BUILD = rf"(?:\+({BUILDID}(?:\.{BUILDID})*))"
MAINVERSION = rf"({NUM})\.({NUM})\.({NUM})"
FULLPLAIN = f"v?{MAINVERSION}{PRERELEASE}?{BUILD}?"
GTLT = r"((?:<|>)?=?)"
XRID = rf"{NUM}|x|X|\*"
XRANGEPLAIN = rf"[v=\s]*({XRID})(?:\.({XRID})(?:\.({XRID})(?:{PRERELEASE})?{BUILD}?)?)?"
PREID_LOOSE = rf"(?:\d+|{NONNUM})"
LOOSEPLAIN = rf"[v=\s]*(\d+)\.(\d+)\.(\d+)(?:-?({PREID_LOOSE}(?:\.{PREID_LOOSE})*))?{BUILD}?"

F = re.ASCII


def _safe(pattern: str) -> str:
    """node-semver compiles its regexes with bounded repeats (input whitespace is collapsed first)."""
    for token, limit in ((r"\s", 1), (r"\d", MAX_LENGTH), ("[a-zA-Z0-9-]", 250)):
        pattern = pattern.replace(token + "*", f"{token}{{0,{limit}}}").replace(token + "+", f"{token}{{1,{limit}}}")
    return pattern


def _re(pattern: str) -> re.Pattern:
    return re.compile(_safe(pattern), F)


RE_FULL = _re(rf"^{FULLPLAIN}\Z")
RE_HYPHEN = _re(rf"^\s*({XRANGEPLAIN})\s+-\s+({XRANGEPLAIN})\s*\Z")
RE_COMPARATOR_TRIM = _re(rf"(\s*){GTLT}\s*({LOOSEPLAIN}|{XRANGEPLAIN})")
RE_TILDE_TRIM = _re(r"(\s*)(?:~>?)\s+")
RE_CARET_TRIM = _re(r"(\s*)(?:\^)\s+")
RE_TILDE = _re(rf"^(?:~>?){XRANGEPLAIN}\Z")
RE_CARET = _re(rf"^(?:\^){XRANGEPLAIN}\Z")
RE_XRANGE = _re(rf"^{GTLT}\s*{XRANGEPLAIN}\Z")
RE_STAR = _re(r"(<|>)?=?\s*\*")
RE_GTE0 = _re(r"^\s*>=\s*0\.0\.0\s*\Z")
RE_COMPARATOR = _re(rf"^{GTLT}\s*({FULLPLAIN})\Z|^\Z")
RE_WS = re.compile(r"\s+")


class SemVer:
    def __init__(self, text: str):
        if not isinstance(text, str) or len(text) > MAX_LENGTH:
            raise ValueError(f"invalid version {text!r}")
        m = RE_FULL.match(text.strip())
        if not m:
            raise ValueError(f"invalid version {text!r}")
        self.major, self.minor, self.patch = (int(g) for g in m.group(1, 2, 3))
        if max(self.major, self.minor, self.patch) > MAX_SAFE_INTEGER:
            raise ValueError(f"invalid version {text!r}")
        self.prerelease: list[int | str] = []
        if m.group(4):
            for ident in m.group(4).split("."):
                if ident.isdigit() and int(ident) < MAX_SAFE_INTEGER:
                    self.prerelease.append(int(ident))
                else:
                    self.prerelease.append(ident)

    @property
    def main(self) -> tuple[int, int, int]:
        return (self.major, self.minor, self.patch)

    def compare(self, other: "SemVer") -> int:
        if self.main != other.main:
            return -1 if self.main < other.main else 1
        return _compare_pre(self.prerelease, other.prerelease)


def _compare_ident(a: int | str, b: int | str) -> int:
    a_num, b_num = isinstance(a, int), isinstance(b, int)
    if a_num and not b_num:
        return -1
    if b_num and not a_num:
        return 1
    if a == b:
        return 0
    return -1 if a < b else 1


def _compare_pre(a: list, b: list) -> int:
    if a and not b:
        return -1
    if b and not a:
        return 1
    for i in range(max(len(a), len(b))):
        if i >= len(b):
            return 1
        if i >= len(a):
            return -1
        if a[i] != b[i]:
            return _compare_ident(a[i], b[i])
    return 0


class Comparator:
    def __init__(self, comp: str):
        comp = " ".join(RE_WS.split(comp.strip()))
        m = RE_COMPARATOR.match(comp)
        if not m:
            raise ValueError(f"invalid comparator {comp!r}")
        self.operator = m.group(1) or ""
        if self.operator == "=":
            self.operator = ""
        self.semver = SemVer(m.group(2)) if m.group(2) else None
        self.value = "" if self.semver is None else self.operator + _format(self.semver)

    def test(self, version: SemVer) -> bool:
        if self.semver is None:
            return True
        c = version.compare(self.semver)
        return {"": c == 0, ">": c > 0, ">=": c >= 0, "<": c < 0, "<=": c <= 0}[self.operator]


def _format(v: SemVer) -> str:
    text = f"{v.major}.{v.minor}.{v.patch}"
    return text + ("-" + ".".join(str(p) for p in v.prerelease) if v.prerelease else "")


def _is_x(ident: str | None) -> bool:
    return not ident or ident.lower() == "x" or ident == "*"


def _hyphen(m: re.Match) -> str:
    frm, fM, fm, fp, fpr = m.group(1, 2, 3, 4, 5)
    to, tM, tm, tp, tpr = m.group(7, 8, 9, 10, 11)
    if _is_x(fM):
        frm = ""
    elif _is_x(fm):
        frm = f">={fM}.0.0"
    elif _is_x(fp):
        frm = f">={fM}.{fm}.0"
    else:
        frm = f">={frm}"
    if _is_x(tM):
        to = ""
    elif _is_x(tm):
        to = f"<{int(tM) + 1}.0.0-0"
    elif _is_x(tp):
        to = f"<{tM}.{int(tm) + 1}.0-0"
    elif tpr:
        to = f"<={tM}.{tm}.{tp}-{tpr}"
    else:
        to = f"<={to}"
    return f"{frm} {to}".strip()


def _tilde(m: re.Match) -> str:
    M, mi, p, pr = m.group(1, 2, 3, 4)
    if _is_x(M):
        return ""
    if _is_x(mi):
        return f">={M}.0.0 <{int(M) + 1}.0.0-0"
    if _is_x(p):
        return f">={M}.{mi}.0 <{M}.{int(mi) + 1}.0-0"
    if pr:
        return f">={M}.{mi}.{p}-{pr} <{M}.{int(mi) + 1}.0-0"
    return f">={M}.{mi}.{p} <{M}.{int(mi) + 1}.0-0"


def _caret(m: re.Match) -> str:
    M, mi, p, pr = m.group(1, 2, 3, 4)
    if _is_x(M):
        return ""
    if _is_x(mi):
        return f">={M}.0.0 <{int(M) + 1}.0.0-0"
    if _is_x(p):
        if M == "0":
            return f">={M}.{mi}.0 <{M}.{int(mi) + 1}.0-0"
        return f">={M}.{mi}.0 <{int(M) + 1}.0.0-0"
    low = f">={M}.{mi}.{p}-{pr}" if pr else f">={M}.{mi}.{p}"
    if M == "0":
        if mi == "0":
            return f"{low} <{M}.{mi}.{int(p) + 1}-0"
        return f"{low} <{M}.{int(mi) + 1}.0-0"
    return f"{low} <{int(M) + 1}.0.0-0"


def _xrange(m: re.Match) -> str:
    gtlt, M, mi, p = m.group(1, 2, 3, 4)
    x_major = _is_x(M)
    x_minor = x_major or _is_x(mi)
    x_patch = x_minor or _is_x(p)
    if gtlt == "=" and x_patch:
        gtlt = ""
    pr = ""
    if x_major:
        return "<0.0.0-0" if gtlt in (">", "<") else "*"
    if gtlt and x_patch:
        major, minor, patch = int(M), 0 if x_minor else int(mi), 0
        if gtlt == ">":
            gtlt = ">="
            if x_minor:
                major, minor = major + 1, 0
            else:
                minor += 1
        elif gtlt == "<=":
            gtlt = "<"
            if x_minor:
                major += 1
            else:
                minor += 1
        if gtlt == "<":
            pr = "-0"
        return f"{gtlt}{major}.{minor}.{patch}{pr}"
    if x_minor:
        return f">={M}.0.0 <{int(M) + 1}.0.0-0"
    if x_patch:
        return f">={M}.{mi}.0 <{M}.{int(mi) + 1}.0-0"
    return m.group(0)


def _each(comp: str, regex: re.Pattern, fn) -> str:
    return " ".join(regex.sub(fn, c, count=1) for c in RE_WS.split(comp.strip()))


def _parse_comparator(comp: str) -> str:
    comp = _each(comp, RE_CARET, _caret)
    comp = _each(comp, RE_TILDE, _tilde)
    comp = " ".join(RE_XRANGE.sub(_xrange, c.strip(), count=1) for c in RE_WS.split(comp))
    return RE_STAR.sub("", comp.strip())


def _parse_range(part: str) -> list[Comparator]:
    part = RE_HYPHEN.sub(_hyphen, part, count=1)
    part = RE_COMPARATOR_TRIM.sub(lambda m: (m.group(1) or "") + (m.group(2) or "") + (m.group(3) or ""), part)
    part = RE_TILDE_TRIM.sub(lambda m: (m.group(1) or "") + "~", part)
    part = RE_CARET_TRIM.sub(lambda m: (m.group(1) or "") + "^", part)
    pieces = " ".join(_parse_comparator(c) for c in part.split(" "))
    comps = [Comparator(RE_GTE0.sub("", c.strip())) for c in RE_WS.split(pieces)]
    seen: dict[str, Comparator] = {}
    for comp in comps:
        if comp.value == "<0.0.0-0":
            return [comp]
        seen[comp.value] = comp
    if len(seen) > 1:
        seen.pop("", None)
    return list(seen.values())


class Range:
    def __init__(self, text: str):
        if not isinstance(text, str):
            raise ValueError("range must be a string")
        raw = " ".join(RE_WS.split(text.strip()))
        sets = [s for s in (_parse_range(r.strip()) for r in raw.split("||")) if s]
        if not sets:
            raise ValueError(f"invalid range {text!r}")
        if len(sets) > 1:
            first = sets[0]
            sets = [s for s in sets if s[0].value != "<0.0.0-0"] or [first]
            for s in sets:
                if len(s) == 1 and s[0].value == "":
                    sets = [s]
                    break
        self.sets = sets

    def test(self, version: SemVer) -> bool:
        return any(_test_set(s, version) for s in self.sets)


def _test_set(comparators: list[Comparator], version: SemVer) -> bool:
    if not all(c.test(version) for c in comparators):
        return False
    if not version.prerelease:
        return True
    for c in comparators:
        if c.semver is not None and c.semver.prerelease and c.semver.main == version.main:
            return True
    return False


def _range(text: str) -> Range | None:
    try:
        return Range(text)
    except (ValueError, TypeError):
        return None


def _version(text: str) -> SemVer | None:
    try:
        return SemVer(text)
    except (ValueError, TypeError):
        return None


def satisfies(version: str, range: str) -> bool:
    """True when version satisfies the range, as node-semver's satisfies() with default options."""
    rng, ver = _range(range), _version(version)
    return bool(rng and ver and rng.test(ver))


def max_satisfying(versions: list[str], range: str) -> str | None:
    """The highest version in versions satisfying range (as given), or None; like maxSatisfying()."""
    rng = _range(range)
    if rng is None:
        return None
    best: str | None = None
    best_ver: SemVer | None = None
    for text in versions:
        ver = _version(text)
        if ver is None or not rng.test(ver):
            continue
        if best_ver is None or best_ver.compare(ver) == -1:
            best, best_ver = text, ver
    return best
