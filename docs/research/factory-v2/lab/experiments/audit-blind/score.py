#!/usr/bin/env python3
"""Score factory audit detectors (comments, docs, deadcode) on the frozen held-out seed set.

Usage: python3 score.py <factory-checkout> <tag>
Runs <checkout>/plugins/factory/bin/factory audit collect KIND in each repo under repos/,
saves raw JSON to raw/<tag>/<repo>.<kind>.json, scores against labels/, writes RESULTS-<tag>.md.
Match rule: a labelled item is flagged if a candidate of the same kind in the same file is within
+-2 lines. For deadcode only findings[] count; doubt[] is reported separately.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent
KINDS = ("comments", "docs", "deadcode")
TOL = 2
BAR = 0.8
LANG = {"py": "python", "js": "javascript", "ts": "typescript", "tsx": "typescript", "md": "markdown"}


def verify_frozen() -> None:
    text = (ROOT / "FROZEN.txt").read_text()
    section = None
    for line in text.splitlines():
        if line.startswith("sha256"):
            section = "sha"
        elif line.startswith("repo HEADs"):
            section = "head"
        elif line.strip() and section == "sha":
            digest, name = line.split()
            got = hashlib.sha256((ROOT / "labels" / name).read_bytes()).hexdigest()
            if got != digest:
                sys.exit(f"FROZEN mismatch: labels/{name}")
        elif line.strip() and section == "head":
            name, sha = line.split()
            repo = ROOT / "repos" / name
            got = git(repo, "rev-parse", "HEAD").strip()
            if got != sha:
                sys.exit(f"FROZEN mismatch: repos/{name} HEAD {got} != {sha}")
            if git(repo, "status", "--porcelain").strip():
                sys.exit(f"repos/{name} is not clean before scoring")


def git(repo: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True, text=True).stdout


RAW_ONLY = False  # --raw: read raw/<tag>/<repo>.<kind>.json made elsewhere instead of running factory


def collect(factory: Path, repo: Path, kind: str, raw_dir: Path) -> dict:
    if RAW_ONLY:
        path = raw_dir / f"{repo.name}.{kind}.json"
        if not path.is_file():
            print(f"WARN {repo.name} {kind}: no raw file {path}", file=sys.stderr)
            return {"findings": [], "doubt": [], "error": "missing"}
        return json.loads(path.read_text())
    proc = subprocess.run([str(factory), "audit", "collect", kind], cwd=repo, capture_output=True, text=True)
    out = raw_dir / f"{repo.name}.{kind}.json"
    if proc.returncode != 0:
        out.write_text(json.dumps({"error": proc.returncode, "stderr": proc.stderr, "stdout": proc.stdout}, indent=2))
        print(f"WARN {repo.name} {kind}: exit {proc.returncode}: {proc.stderr.strip()[:300]}", file=sys.stderr)
        return {"findings": [], "doubt": [], "error": proc.returncode}
    out.write_text(proc.stdout)
    return json.loads(proc.stdout)


def near(cands: list[dict], path: str, line: int) -> list[dict]:
    return [c for c in cands if c.get("path") == path and abs(int(c.get("line", -999)) - line) <= TOL]


def nearest_owner(cands: list[dict], labels: list[dict]) -> dict:
    """Credit each candidate to its single closest label in the same file (ties go to the defect)."""
    owner = {}
    for c in cands:
        best = None
        for lab in labels:
            if lab["file"] != c.get("path"):
                continue
            d = abs(int(c.get("line", -999)) - lab["line"])
            if d > TOL:
                continue
            key = (d, lab["label"] != "defect")
            if best is None or key < best[0]:
                best = (key, lab)
        if best:
            owner[id(c)] = best[1]
    return owner


def lang_of(path: str) -> str:
    return LANG.get(path.rsplit(".", 1)[-1], path.rsplit(".", 1)[-1])


def score(factory: Path, tag: str) -> tuple[dict, list[dict], list[dict]]:
    raw_dir = ROOT / "raw" / tag
    raw_dir.mkdir(parents=True, exist_ok=True)
    tally: dict = defaultdict(lambda: defaultdict(int))
    rows, unmatched = [], []
    for labels_file in sorted((ROOT / "labels").glob("*.labels.json")):
        name = labels_file.name.split(".")[0]
        repo = ROOT / "repos" / name
        labels = json.loads(labels_file.read_text())
        for kind in KINDS:
            data = collect(factory, repo, kind, raw_dir)
            finds, doubt = data.get("findings", []), data.get("doubt", [])
            used = set()
            kind_labels = [x for x in labels if x["kind"] == kind]
            nearest = nearest_owner(finds, kind_labels)
            for lab in kind_labels:
                hit = near(finds, lab["file"], lab["line"])
                dhit = near(doubt, lab["file"], lab["line"])
                used.update(id(c) for c in hit)
                same_file = [c for c in finds if c.get("path") == lab["file"] and c not in hit]
                row = {**lab, "repo": name, "lang": lang_of(lab["file"]), "flagged": bool(hit),
                       "nearest": any(nearest.get(id(c)) is lab for c in hit),
                       "doubt": bool(dhit), "by": [f"{c.get('line')}:{c.get('rule')}" for c in hit],
                       "elsewhere": [f"{c.get('line')}:{c.get('summary', c.get('rule'))}" for c in same_file]}
                rows.append(row)
                for key in ((kind, row["lang"]), (kind, "ALL")):
                    t = tally[key]
                    t[f"{lab['label']}_n"] += 1
                    t[f"{lab['label']}_flag"] += row["flagged"]
                    t[f"{lab['label']}_near"] += row["nearest"]
                    t[f"{lab['label']}_doubt"] += row["doubt"]
            for c in finds:
                if id(c) not in used:
                    unmatched.append({"repo": name, "kind": kind, **c})
    return tally, rows, unmatched


def ratio(a: int, b: int) -> str:
    return f"{a}/{b} = {a / b:.2f}" if b else "-"


def report(factory: Path, tag: str, tally: dict, rows: list[dict], unmatched: list[dict]) -> str:
    source = (f"Pre-made raw JSON in `raw/{tag}/` (--raw mode; factory not run)." if RAW_ONLY
              else f"Factory checkout: `{factory}` at `{git(factory, 'rev-parse', 'HEAD').strip()}`.")
    out = [f"# Audit detectors on the frozen held-out set: {tag}", "",
           source,
           f"Rule: caught if a candidate of the same kind in the same file is within +-{TOL} lines. "
           "Deadcode counts findings[] only; doubt[] is a separate column. Bar: recall >= 0.8 per kind.",
           "",
           "The +-2 window spans adjacent labels (seeds often put a look-alike on the line next to a defect), "
           "so one candidate can count for both. The 'nearest' columns credit each candidate only to its "
           "closest label in the same file (ties go to the defect). The bar is judged on the +-2 rule.", "",
           "| kind | language | recall on defects (+-2) | recall (nearest) | look-alikes flagged (+-2) | look-alikes flagged (nearest) | defects in doubt[] | look-alikes in doubt[] |",
           "|---|---|---|---|---|---|---|---|"]
    for key in sorted(tally, key=lambda k: (KINDS.index(k[0]), k[1] == "ALL", k[1])):
        t = tally[key]
        dd = ratio(t["defect_doubt"], t["defect_n"]) if key[0] == "deadcode" else "-"
        ld = ratio(t["lookalike_doubt"], t["lookalike_n"]) if key[0] == "deadcode" else "-"
        lang = "**all**" if key[1] == "ALL" else key[1]
        out.append(f"| {key[0]} | {lang} | {ratio(t['defect_flag'], t['defect_n'])} | {ratio(t['defect_near'], t['defect_n'])} | "
                   f"{ratio(t['lookalike_flag'], t['lookalike_n'])} | {ratio(t['lookalike_near'], t['lookalike_n'])} | {dd} | {ld} |")
    out += ["", "## Bar", ""]
    for kind in KINDS:
        t = tally[(kind, "ALL")]
        r = t["defect_flag"] / t["defect_n"] if t["defect_n"] else 0.0
        out.append(f"- {kind}: recall {r:.2f} -> {'PASS' if r >= BAR else 'FAIL'}")
    out += ["", "## Every missed defect", "", "| kind | repo | file:line | note | in doubt[] | other findings in the same file |", "|---|---|---|---|---|---|"]
    for r in rows:
        if r["label"] == "defect" and not r["flagged"]:
            out.append(f"| {r['kind']} | {r['repo']} | {r['file']}:{r['line']} | {r['note']} | {'yes' if r['doubt'] else ''} | {'; '.join(r['elsewhere'])} |")
    out += ["", "## Every flagged look-alike (false positive)", "", "| kind | repo | file:line | note | candidate | nearest label owns it |", "|---|---|---|---|---|---|"]
    for r in rows:
        if r["label"] == "lookalike" and r["flagged"]:
            out.append(f"| {r['kind']} | {r['repo']} | {r['file']}:{r['line']} | {r['note']} | {', '.join(r['by'])} | {'yes' if r['nearest'] else 'no'} |")
    out += ["", "## Findings matching no label", "",
            "Not scored; listed so unlabelled noise is visible.", "", "| kind | repo | path:line | rule | summary |", "|---|---|---|---|---|"]
    for u in unmatched:
        out.append(f"| {u['kind']} | {u['repo']} | {u.get('path')}:{u.get('line')} | {u.get('rule')} | {u.get('summary', '')} |")
    return "\n".join(out) + "\n"


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("checkout", type=Path)
    ap.add_argument("tag")
    ap.add_argument("--raw", action="store_true", help="score existing raw/<tag>/ JSON; checkout is ignored")
    args = ap.parse_args()
    global RAW_ONLY
    RAW_ONLY = args.raw
    factory = args.checkout.resolve() / "plugins/factory/bin/factory"
    if not RAW_ONLY and not factory.exists():
        sys.exit(f"no factory CLI at {factory}")
    verify_frozen()
    tally, rows, unmatched = score(factory, args.tag)
    text = report(args.checkout.resolve(), args.tag, tally, rows, unmatched)
    (ROOT / f"RESULTS-{args.tag}.md").write_text(text)
    for name in sorted(p.name for p in (ROOT / "repos").iterdir()):
        if git(ROOT / "repos" / name, "status", "--porcelain").strip():
            print(f"WARN repos/{name} dirty after run", file=sys.stderr)
    print(text)


if __name__ == "__main__":
    main()
