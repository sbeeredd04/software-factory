#!/usr/bin/env python3
"""H24 replay (see HYPOTHESIS.md). Stdlib only. Usage: replay.py REPO --clones D --work D --out D [--limit N].
Each commit runs in a fresh --rm container h24-<repo>-<n>; the named volume h24-cache is the package cache."""
from __future__ import annotations

import argparse
import fnmatch
import hashlib
import json
import re
import shlex
import subprocess
import time
import tomllib
from pathlib import Path

PINNED = {  # name: (lang, url, branch, commit 0, end) as fixed in HYPOTHESIS.md
    "click": ("py", "pallets/click", "main", "505e48531d5db8332550a371c598a6edc753ebce", "08b803cf32ceb2ae6a772c62d5da42757a897d44"),
    "attrs": ("py", "python-attrs/attrs", "main", "874aaf8e826a6cfd541210603f26deb69a3d5e73", "5079a77d5e4a6ba394611f54aee3be649ef41837"),
    "ky": ("js", "sindresorhus/ky", "main", "5fc5bfb859b9d2c87ce5c8bcb398f7be39761ccb", "3541888878c4d303a8bc2ad61815f4e048f55a5d"),
    "axios": ("js", "axios/axios", "v1.x", "e64bcf9c5af231d6f37d8389b1e57ded314fff86", "7c281d8f7a054a5a1527a50cbe444e217599274a"),
}
EXTRA = {"itsdangerous": ("py", "pallets/itsdangerous"), "chalk": ("js", "chalk/chalk"),
         "blinker": ("py", "pallets/blinker"), "execa": ("js", "sindresorhus/execa")}
PRE_RECIPES = {"click": "python -m pytest -q", "attrs": "python -m pytest -q",
               "ky": "npm run build && npx ava", "axios": "npx vitest run --project unit"}
PY_GLOBS = ["pyproject.toml", "setup.py", "setup.cfg", "tox.ini", "noxfile.py", "pytest.ini",
            "conftest.py", "requirements*.txt", "uv.lock", "poetry.lock", "Pipfile",
            "Pipfile.lock", ".python-version"]
JS_GLOBS = ["package.json", "package-lock.json", "npm-shrinkwrap.json", "yarn.lock",
            "pnpm-lock.yaml", "pnpm-workspace.yaml", ".npmrc", ".nvmrc", ".node-version",
            "tsconfig*.json", "vitest.config.*", "vitest.workspace.*", "jest.config.*",
            "ava.config.*", ".mocharc*", "babel.config.*", ".babelrc*"]
EXCLUDED_DIRS = {"node_modules", "docs", "examples"}
GROUP_NAMES = ("test", "tests", "testing", "dev")
LINT_TOOLS = {"xo", "eslint", "prettier", "tsd", "standard", "biome", "ruff", "flake8", "mypy",
              "pyright", "black", "dprint", "oxlint"}
CAP = 900
PY_IMAGE = "ghcr.io/astral-sh/uv:python3.12-bookworm"
LTS = [18, 20, 22, 24]


def git(repo: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True, text=True).stdout


def git_bytes(repo: Path, sha: str, path: str) -> bytes:
    return subprocess.run(["git", "-C", str(repo), "show", f"{sha}:{path}"], check=True, capture_output=True).stdout


def is_bound(path: str, lang: str, recipe: str | None, root_only: bool) -> bool:
    parts = path.split("/")
    if EXCLUDED_DIRS & set(parts[:-1]):
        return False
    if root_only and len(parts) > 1:  # root-only secondary: workflows are not root-level
        return False
    if path.startswith(".github/workflows/") or "/.github/workflows/" in path:
        return True
    if (recipe and path in recipe.replace("&&", " ").split()) or (lang == "py" and "requirements" in parts[:-1]):
        return True
    return any(fnmatch.fnmatchcase(parts[-1], g) for g in (PY_GLOBS if lang == "py" else JS_GLOBS))


def bound_files(repo: Path, sha: str, lang: str, recipe: str | None, root_only: bool) -> dict[str, str]:
    paths = git(repo, "ls-tree", "-r", "--name-only", sha).splitlines()
    return {p: hashlib.sha256(git_bytes(repo, sha, p)).hexdigest()
            for p in sorted(paths) if is_bound(p, lang, recipe, root_only)}


def binding(files: dict[str, str]) -> str:
    blob = "\n".join(f"{p}\0{h}" for p, h in sorted(files.items()))
    return hashlib.sha256(blob.encode()).hexdigest()


def js_split(script: str, scripts: dict[str, str], depth: int = 0) -> list[str]:
    out = []
    for seg in [s.strip() for s in script.split("&&") if s.strip()]:
        m = re.fullmatch(r"npm (?:run )?(test[\w:-]*)", seg)
        if m and depth < 5 and m.group(1) in scripts:
            out += js_split(scripts[m.group(1)], scripts, depth + 1)
        else:
            out.append(seg)
    return out


def is_typecheck(seg: str, repo: Path, sha: str) -> bool:
    words = seg.split()
    if words[0] != "tsc" or "--noEmit" in words:
        return words[0] == "tsc"
    flag = next((f for f in ("--project", "-p") if f in words), None)
    try:
        return bool(flag) and '"noEmit": true' in git_bytes(repo, sha, words[words.index(flag) + 1]).decode()
    except subprocess.CalledProcessError:
        return False


def js_recipe(pkg: dict, name: str, repo: Path, sha: str) -> str | None:
    scripts = pkg.get("scripts") or {}
    if "test" not in scripts:
        return None
    keep = []
    for seg in js_split(scripts["test"], scripts):
        head = seg.split()[0]
        if head in LINT_TOOLS or re.fullmatch(r"npm run (lint|format|fmt|typecheck)\S*", seg):
            continue
        if is_typecheck(seg, repo, sha):
            continue
        keep.append(seg if head in {"npm", "node", "npx"} else f"npx {seg}")
    if name == "axios":  # fixed choice in HYPOTHESIS.md: the unit project only
        keep = [s + " --project unit" if s.startswith("npx vitest run") else s for s in keep]
    return " && ".join(keep) or None


def py_recipe(repo: Path, sha: str) -> str | None:
    paths = set(git(repo, "ls-tree", "--name-only", sha).splitlines())
    cfg = [f for f in ("pyproject.toml", "pytest.ini", "tox.ini", "setup.cfg") if f in paths]
    text = "".join(git_bytes(repo, sha, f).decode(errors="replace") for f in cfg)
    return "python -m pytest -q" if "pytest" in text else None


def regen_recipe(repo: Path, sha: str, name: str, lang: str) -> str | None:
    if lang == "py":
        return py_recipe(repo, sha)
    return js_recipe(json.loads(git_bytes(repo, sha, "package.json")), name, repo, sha)


def satisfies(major: int, rng: str) -> bool:
    def one(c: str) -> bool:
        if not (m := re.fullmatch(r"(>=|<=|>|<|\^|~|=)?v?(\d+)(?:\.[\dx*]+)*", c)):
            return True
        op, n = m.group(1) or "=", int(m.group(2))
        return {">=": major >= n, ">": major > n, "<=": major <= n, "<": major < n}.get(op, major == n)
    return any(all(one(c) for c in alt.split()) for alt in rng.split("||") if alt.strip())


def node_major(repo: Path, sha: str) -> int:
    paths = set(git(repo, "ls-tree", "--name-only", sha).splitlines())
    nvm = git_bytes(repo, sha, ".nvmrc").decode().strip().lstrip("v").split(".")[0] if ".nvmrc" in paths else ""
    eng = (json.loads(git_bytes(repo, sha, "package.json")).get("engines") or {}).get("node") or ""
    rngs = [r for r in (nvm, eng) if re.search(r"\d", r)]
    return next((v for v in [22, *LTS] if all(satisfies(v, r) for r in rngs)), 22)


def install_cmd(repo: Path, sha: str, lang: str, date: str) -> tuple[str, str]:
    paths = set(git(repo, "ls-tree", "--name-only", sha).splitlines())
    if lang == "js":
        img = f"node:{node_major(repo, sha)}-bookworm"
        if paths & {"package-lock.json", "npm-shrinkwrap.json"}:
            return img, "npm ci"
        return img, f"npm install --before={date}"
    py = tomllib.loads(git_bytes(repo, sha, "pyproject.toml").decode())
    groups = [g for g in GROUP_NAMES if g in py.get("dependency-groups", {})]
    extras = [e for e in GROUP_NAMES if e in py.get("project", {}).get("optional-dependencies", {})]
    sel = " ".join([f"--group {g}" for g in groups] + [f"--extra {e}" for e in extras])
    if "uv.lock" in paths:
        return PY_IMAGE, f"uv sync --frozen --python 3.12 --no-default-groups {sel}"
    ex, gs = f"[{','.join(extras)}]" if extras else "", " ".join(f"--group {g}" for g in groups)
    return PY_IMAGE, f"uv venv -p 3.12 .venv && uv pip install -p .venv --exclude-newer {date} -e '.{ex}' {gs}"


SCRIPT = """set -u
git config --global --add safe.directory '*'
git clone -q --shared /src /w && cd /w && git checkout -q --detach {sha} || exit 90
timeout {cap} bash -c {install} > /out/install.log 2>&1; echo $? > /out/install.rc
export PATH=/w/.venv/bin:/w/node_modules/.bin:$PATH
{cmds}
"""


def run_container(name: str, n: int, clone: Path, work: Path, image: str, install: str,
                  sha: str, recipes: list[str]) -> dict:
    out = work / f"{n:03d}"
    subprocess.run(["rm", "-rf", str(out)], check=True)
    out.mkdir(parents=True)
    cmds = "\n".join(f"timeout {CAP} bash -c {shlex.quote(r)} > /out/cmd{k}.log 2>&1; echo $? > /out/cmd{k}.rc"
                     for k, r in enumerate(recipes))
    (out / "run.sh").write_text(SCRIPT.format(sha=sha, cap=CAP, install=shlex.quote(install), cmds=cmds))
    cname = f"h24-{name}-{n}"
    subprocess.run(["docker", "rm", "-f", cname], capture_output=True)
    t0, err = time.time(), ""
    try:
        err = subprocess.run(["docker", "run", "--rm", "--name", cname, "--cpus", "4", "--memory", "6g",
                        "-e", "CI=true", "-e", "UV_CACHE_DIR=/cache/uv", "-e", "UV_PYTHON_DOWNLOADS=never",
                        "-e", "npm_config_cache=/cache/npm", "-v", "h24-cache:/cache",
                        "-v", f"{clone}:/src:ro", "-v", f"{out}:/out", image, "bash", "/out/run.sh"],
                       capture_output=True, text=True, timeout=CAP * (2 + len(recipes)) + 300).stderr[-500:]
    except subprocess.TimeoutExpired:
        subprocess.run(["docker", "rm", "-f", cname], capture_output=True)
        err = "host timeout"
    runs = {r: {"rc": read_rc(out / f"cmd{k}.rc"), "out": rd(out / f"cmd{k}.log")} for k, r in enumerate(recipes)}
    return {"secs": round(time.time() - t0), "install_rc": read_rc(out / "install.rc"),
            "install_log": rd(out / "install.log"), "docker_err": err, "runs": runs}


def read_rc(p: Path) -> int | None:
    txt = rd(p).strip()
    return int(txt) if txt.lstrip("-").isdigit() else None


def rd(p: Path) -> str:
    return p.read_text(errors="replace") if p.exists() else ""


def install_ok(res: dict, lang: str) -> tuple[bool, bool]:
    """(env built, root prepare script failed). npm runs the root package's own prepare
    script after the deps are installed; that failure is reported apart (see RESULTS)."""
    if res["install_rc"] == 0:
        return True, False
    root = lang == "js" and re.search(r"^npm error path /w$", res["install_log"], re.M) \
        and "npm error command failed" in res["install_log"]
    return bool(root), bool(root)


ANSI = re.compile(r"\x1b\[[0-9;]*m")


def count_tests(out: str, runner: str) -> int:
    out = ANSI.sub("", out)
    if runner == "pytest":
        lines = [ln for ln in out.splitlines() if re.search(r" in [\d.]+s\b", ln)]
        pat = r"(\d+) (?:passed|failed|xfailed|xpassed)\b"
    elif runner == "vitest":
        lines = re.findall(r"^\s*Tests\s+(.*)$", out, re.M)
        pat = r"(\d+) (?:passed|failed)\b"
    else:  # ava, with mocha's wording as a fallback
        lines, pat = [out], r"(\d+) (?:tests? passed|tests? failed|known failures?|passing|failing)\b"
    return sum(int(x) for ln in lines for x in re.findall(pat, ln))


def tests_started(out: str) -> bool:
    out = ANSI.sub("", out)
    return bool(re.search(r"^[.FEsxX]{3,}", out, re.M) or re.search(r"^\s*[✔✘✓×] ", out, re.M))


def label(rc: int, out: str, runner: str) -> tuple[str, int, str]:
    n = count_tests(out, runner)
    if rc == 124:
        return ("Working", n, "cap hit, tests running") if (n or tests_started(out)) else \
            ("Broken", 0, "cap hit before any test")
    if rc in (126, 127):
        return "Broken", n, f"exit {rc}"
    if "Missing script:" in out:
        return "Broken", n, "missing script"
    if runner == "pytest" and rc in (2, 3, 4, 5):
        return "Broken", n, f"pytest exit {rc}"
    if n == 0:
        return "Broken", 0, "zero tests run"
    return "Working", n, "ok" if rc == 0 else "test failures"


def runner_of(recipe: str | None) -> str:
    r = recipe or ""
    return "pytest" if "pytest" in r else "vitest" if "vitest" in r else "ava"


def new_state(recipe: str, files: dict[str, str], status: str) -> dict:
    return {"recipe": recipe, "hash": binding(files), "files": files, "prev": status, "pending": False}


def step(state: dict, files_now: dict[str, str], buildable: bool) -> tuple[bool, list[str]]:
    """Flag decision at one commit. Mutates only the pending carry."""
    changed = sorted(set(files_now.items()) ^ set(state["files"].items()))
    flagged = binding(files_now) != state["hash"] or state["pending"]
    if not buildable:
        state["pending"] = state["pending"] or flagged
    return flagged, sorted({p for p, _ in changed})


def is_onset(status: str, prev: str) -> bool:
    return status == "Broken" and prev == "Working"


def scrub(s: str) -> str:
    return re.sub(r"/(Users|home|private)/[^\s'\"]*", "<path>", s)


def repo_range(name: str, clone: Path) -> tuple[str, list[str]]:
    if name in PINNED:
        lang, _, _, c0, end = PINNED[name]
    else:  # the HYPOTHESIS.md range rule, for extension repos
        lang = EXTRA[name][0]
        end = git(clone, "rev-list", "--first-parent", "-n", "1", "--before=2026-12-01", "origin/HEAD").strip()
        c0 = None
    revs = git(clone, "rev-list", "--first-parent", "-n", "200", end).split()[::-1]
    assert len(revs) == 200 and (c0 is None or revs[0] == c0), "range is not as registered"
    return lang, revs


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("repo", choices=[*PINNED, *EXTRA])
    for f in ("--clones", "--work", "--out"):
        ap.add_argument(f, type=Path, required=True)
    ap.add_argument("--limit", type=int, default=199)
    a = ap.parse_args()
    name, clone, work = a.repo, a.clones / a.repo, a.work / a.repo
    lang, revs = repo_range(name, clone)
    raw = a.out / f"{name}.jsonl"
    rows = [json.loads(x) for x in raw.read_text().splitlines()] if raw.exists() else []
    if not rows:
        rows = [prove0(name, lang, clone, work, raw, revs[0])]
    st, base_prev = rows[-1]["state"], rows[-1]["baseline_prev"]
    if st is None:
        raise SystemExit(f"commit-0 prove failed: {rows[-1]['prove']}")
    for i in range(len(rows), min(a.limit, 199) + 1):
        base_prev = replay_one(name, lang, clone, work, raw, i, revs[i], st, base_prev)


def prove0(name, lang, clone, work, raw, c0) -> dict:
    cmd0 = regen_recipe(clone, c0, name, lang)
    if name in PRE_RECIPES:
        assert cmd0 == PRE_RECIPES[name], f"regenerated {cmd0!r} != registered recipe"
    res, install = run_with_retry(name, 0, clone, work, c0, lang, [cmd0])
    lab = results_for(res, [cmd0])[cmd0] if res["env_ok"] else ("EnvUnbuildable", 0, "install")
    files = {k: bound_files(clone, c0, lang, cmd0, k == "root") for k in ("full", "root")}
    st = {k: new_state(cmd0, files[k], lab[0]) for k in files} | {"cmd0": cmd0}
    row = {"i": 0, "sha": c0, "prove": lab, "cmd0": cmd0, "install": install, "image": res["image"],
           "secs": res["secs"], "install_tail": scrub(tail_text(res["install_log"])),
           "out_tail": scrub(tail_text(res["runs"][cmd0]["out"])),
           "state": st if lab[0] == "Working" else None, "baseline_prev": lab[0]}
    emit(raw, row)
    return row


def tail_text(s: str, n: int = 15) -> str:
    return "\n".join(ANSI.sub("", s).splitlines()[-n:])


def run_with_retry(name, i, clone, work, sha, lang, recipes):
    """Install failure: retried once. Missing exit code (infra): retried once, then excluded."""
    date = git(clone, "show", "-s", "--format=%cI", sha).strip()
    image, install = install_cmd(clone, sha, lang, date)
    for attempt in (1, 2):
        res = run_container(name, i, clone, work, image, install, sha, recipes)
        ok, prep = install_ok(res, lang)
        infra = res["install_rc"] is None or (ok and any(v["rc"] is None for v in res["runs"].values()))
        res.update(env_ok=ok and not infra, prepare_failed=prep, infra=infra, attempts=attempt, image=image)
        if res["env_ok"]:
            break
    return res, install


def results_for(res: dict, recipes: list[str]) -> dict:
    return {r: label(res["runs"][r]["rc"], res["runs"][r]["out"], runner_of(r)) for r in recipes}


def replay_one(name, lang, clone, work, raw, i, sha, st, base_prev) -> str:
    regen = regen_recipe(clone, sha, name, lang)
    now = {k: bound_files(clone, sha, lang, st[k]["recipe"], k == "root") for k in ("full", "root")}
    recipes = sorted({st["cmd0"], st["full"]["recipe"], st["root"]["recipe"], regen} - {None})
    res, install = run_with_retry(name, i, clone, work, sha, lang, recipes)
    row = {"i": i, "sha": sha, "date": git(clone, "show", "-s", "--format=%cI", sha).strip(),
           "changed": git(clone, "diff", "--name-only", f"{sha}^1", sha).split(),
           "image": res["image"], "install": install, "env_ok": res["env_ok"], "infra": res["infra"],
           "prepare_failed": res["prepare_failed"], "attempts": res["attempts"], "secs": res["secs"],
           "regen": regen, "rerun": None}
    labs = results_for(res, recipes) if res["env_ok"] else {}
    if not res["env_ok"]:
        row["install_tail"] = scrub(tail_text(res["install_log"]) + "\n" + res["docker_err"])
    prevs = [(st[k]["recipe"], st[k]["prev"]) for k in ("full", "root")] + [(st["cmd0"], base_prev)]
    if labs and any(r and is_onset(labs[r][0], p) for r, p in prevs):
        res2, _ = run_with_retry(name, i, clone, work, sha, lang, recipes)
        if res2["env_ok"]:  # onset re-run once; dropped if it does not reproduce
            row["rerun"] = results_for(res2, recipes)
            labs = {r: row["rerun"][r] if row["rerun"][r][0] == "Working" else labs[r] for r in recipes}
    row["labels"] = labs
    row["broken_tail"] = {r: scrub(tail_text(res["runs"][r]["out"])) for r in labs if labs[r][0] == "Broken"}
    for k in ("full", "root"):
        s = st[k]
        flagged, changed = step(s, now[k], res["env_ok"])
        p = {"flag": flagged, "bound_changed": changed, "recipe": s["recipe"]}
        if res["env_ok"]:
            status = labs[s["recipe"]][0] if s["recipe"] else "Broken"
            p.update(status=status, prev=s["prev"], onset=is_onset(status, s["prev"]))
            if flagged:  # re-prove: regenerate from commit i, reset proven state pass or fail
                st[k] = new_state(regen, bound_files(clone, sha, lang, regen, k == "root"),
                                  labs[regen][0] if regen else "Broken")
                p.update(reprove=regen, reprove_status=st[k]["prev"])
            else:
                s["prev"] = status
        row[k] = p
    if res["env_ok"]:
        b = labs[st["cmd0"]][0]
        row["baseline"] = {"status": b, "onset": is_onset(b, base_prev)}
        base_prev = b
    row["state"], row["baseline_prev"] = st, base_prev
    emit(raw, row)
    return base_prev


def emit(raw: Path, row: dict) -> None:
    raw.parent.mkdir(parents=True, exist_ok=True)
    with raw.open("a") as f:
        f.write(json.dumps(row) + "\n")
    print(json.dumps({k: row.get(k) for k in ("i", "env_ok", "labels", "secs", "prove")}), flush=True)


if __name__ == "__main__":
    main()
