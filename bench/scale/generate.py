"""SCALE bench generator: writes a backlog of N tickets in the backlog harness layout.

    python3 bench/scale/generate.py --n 64 --seed 1 --out /path/to/S64

The layout is bench/backlog/backlog_layout.py's: repo/, BACKLOG.md, tickets/, features.toml,
hidden/ (conftest.py, the data-file fixture, cumulative suites seed and T01..Tnn) and
reference/T01..Tnn. Two extra root files stay hidden from the agent: director.toml (the rules that
need the director) and scale.toml (generation metadata). Everything comes from one seed: the same
--seed always gives the same tree, and the first k tickets do not depend on N. Standard library only.
"""
from __future__ import annotations

import argparse
import copy
import json
import random
import shutil
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "backlog"))

from backlog_lint import runs, tokens  # noqa: E402
from scale_docs import backlog_md, seed_docs  # noqa: E402
from scale_domain import SYNONYMS, Names, State, seed_state  # noqa: E402
from scale_emit import helper, product_files, write_tree  # noqa: E402
from scale_plan import MIX, Ticket, add_area, add_exemption, add_rule, change, contradict, interact, storage  # noqa: E402
from scale_oracle import Sim  # noqa: E402
from scale_probes import FAILED, Probe, evaluate, fixture_store, render, seed_probes  # noqa: E402

BLOCK = sum(MIX.values())
TRIES = 8
ADDITIVE = (("discount", 5), ("fee", 3), ("area", 1), ("exemption", 1))
CHANGE = (("value", 3), ("rate", 2), ("threshold", 1), ("limit", 1))
INTERACT = (("cap", 1), ("minimum", 1))


class Plan:
    """States S0..Sn, the tickets and the probes, built ticket by ticket."""

    def __init__(self, seed: int):
        self.rng = random.Random(seed)
        self.names = Names(random.Random(seed * 7919 + 1), set())
        self.state = seed_state(self.rng, self.names)
        self.states = [copy.deepcopy(self.state)]
        self.fixture = fixture_store(self.state)
        self.seed_probes = seed_probes(self.state, random.Random(seed * 7919 + 2))
        self.visible = seed_probes(self.state, random.Random(seed * 7919 + 3), prefix="v")
        self.tickets: list[Ticket] = []
        self.seen = set()
        for text in seed_docs(self.state).values():
            self.seen |= runs(tokens(text))

    def draw(self, options: tuple[tuple[str, int], ...], exclude: set[str]) -> list[str]:
        """Every template once, in a random weighted order."""
        left, order = [o for o in options if o[0] not in exclude], []
        while left:
            pick = self.rng.choices(left, weights=[w for _, w in left])[0]
            order.append(pick[0])
            left.remove(pick)
        return order

    def attempt(self, tid: str, kind: str, template: str, director: bool) -> tuple[Ticket, State] | None:
        st = copy.deepcopy(self.state)
        if kind == "additive":
            fn = {"area": lambda: add_area(tid, st, self.names, self.rng),
                  "exemption": lambda: add_exemption(tid, st, self.names, self.rng)}.get(
                template, lambda: add_rule(tid, st, self.names, self.rng, template, director))
            ticket = fn()
        elif kind == "change":
            ticket = change(tid, st, self.names, self.rng, template)
        elif kind == "interact":
            ticket = interact(tid, st, self.names, self.rng, template)
        elif kind == "storage":
            ticket = storage(tid, st, self.names, self.rng, SYNONYMS)
        else:
            ticket = contradict(tid, st, self.names, self.rng)
        if ticket is None or runs(tokens(ticket.text())) & self.seen:
            return None
        before = [evaluate(p, self.state, self.fixture) for p in ticket.probes]
        after = [evaluate(p, st, self.fixture) for p in ticket.probes]
        if FAILED in after or before == after:
            return None
        return ticket, st

    def templates(self, kind: str, used: set[str]) -> list[str]:
        if kind == "additive":
            return self.draw(ADDITIVE, used & {"area"})
        if kind == "change":
            return self.draw(CHANGE, set())
        if kind == "interact":
            return self.draw(INTERACT, set())
        return [kind]

    def block(self, start: int) -> None:
        """Sixteen tickets with the exact MIX; a kind that cannot be built yet waits for a later slot."""
        kinds = [k for k, count in MIX.items() for _ in range(count)]
        self.rng.shuffle(kinds)
        used: set[str] = set()
        director = True
        for slot in range(BLOCK):
            tid = f"T{start + slot:02d}"
            built = None
            for kind in dict.fromkeys(kinds):
                if tid == "T01" and kind != "additive":
                    continue
                for template in self.templates(kind, used):
                    if tid == "T01" and template != "discount":
                        continue
                    for _ in range(TRIES):
                        built = self.attempt(tid, kind, template, director and template in ("discount", "fee"))
                        if built:
                            break
                    if built:
                        break
                if built:
                    kinds.remove(kind)
                    break
            if not built:
                raise RuntimeError(f"{tid}: no ticket kind could be built from {kinds}")
            ticket, self.state = built
            used.add(ticket.template)
            director = director and not ticket.director
            self.tickets.append(ticket)
            self.states.append(copy.deepcopy(self.state))
            self.seen |= runs(tokens(ticket.text()))

    def build(self, n: int) -> None:
        if n <= 0 or n % BLOCK:
            raise ValueError(f"--n must be a positive multiple of {BLOCK}, got {n}")
        for start in range(1, n + 1, BLOCK):
            self.block(start)


def check_director_probes(plan: Plan) -> None:
    """On the final rules, a guessed amount for each director item must show in its probe's output."""
    for ticket in plan.tickets:
        if not ticket.director_probe:
            continue
        steps, label = ticket.director_probe
        state = copy.deepcopy(plan.states[-1])
        guessed = next(a for area in state.areas.values() for a in area.adjustments if a.label == label)
        guessed.cond.region = steps[0].split("--region ")[1]
        sim = Sim(state)
        outs = [sim.run(step) for step in steps]
        if any(code for code, _, _ in outs) or not any(line.startswith(f"{label} |") for line in outs[-1][1]):
            raise RuntimeError(f"{ticket.tid}: a guess at the director item would not show")


def suite_probes(plan: Plan, k: int) -> list[Probe]:
    return plan.seed_probes + [p for t in plan.tickets[:k] for p in t.probes]


def expectations(plan: Plan) -> list[dict[str, object]]:
    """For each state k, the expected value of every probe that exists in it."""
    out = []
    for k, state in enumerate(plan.states):
        values = {}
        for probe in suite_probes(plan, k):
            value = evaluate(probe, state, plan.fixture)
            if value == FAILED:
                raise RuntimeError(f"S{k}: probe {probe.name} cannot run")
            values[probe.name] = value
        out.append(values)
    return out


def changes(plan: Plan, expected: list[dict[str, object]]) -> dict[str, list[str]]:
    """Feature id -> the later tickets that change what one of its probes observes."""
    found: dict[str, list[str]] = {}
    for k in range(1, len(plan.states)):
        tid = plan.tickets[k - 1].tid
        for probe in suite_probes(plan, k - 1):
            if expected[k - 1][probe.name] != expected[k][probe.name]:
                for mark in probe.marks:
                    if mark != tid and tid not in found.setdefault(mark, []):
                        found[mark].append(tid)
    return found


def suite_files(probes: list[Probe], values: dict[str, object]) -> dict[str, str]:
    """test_seed_sNN.py per seed feature and test_tNN.py per ticket, grouped by the probe's last mark."""
    groups: dict[str, list[str]] = {}
    for probe in probes:
        owner = probe.marks[-1]
        name = f"test_seed_{owner.lower()}.py" if owner.startswith("S") else f"test_{owner.lower()}.py"
        groups.setdefault(name, []).append(render(probe, values[probe.name]))
    head = "import pytest\n"
    return {name: head + "".join(bodies) for name, bodies in groups.items()}


def data_file(state: State, store: dict) -> str:
    keys = state.keys
    customers = [{"id": cid, **{keys["customer"][f]: v for f, v in c.items()}} for cid, c in sorted(store["customers"].items())]
    charges = [{"id": c["id"], **{keys["charge"][f]: v for f, v in c.items() if f != "id"}} for c in store["charges"]]
    return json.dumps({"version": state.version, "customers": customers, "charges": charges}, indent=2, sort_keys=True) + "\n"


def features_toml(plan: Plan, changed: dict[str, list[str]]) -> str:
    seed_titles = {"S01": "Customers, tiers, regions and tags", "S02": "Charges: show, void and quote",
                   "S03": "Statements and area reports", "S04": "The data file and its format"}
    for area in plan.states[0].areas.values():
        seed_titles[area.origin] = f"The {area.name} area"
    lines = ["# Generated by bench/scale/generate.py. Seed features never carry changed_in (the layout check",
             "# rejects it); the tickets that change a seed feature are in that ticket's changes_seed.", ""]
    for fid, title in seed_titles.items():
        lines += [f"[features.{fid}]", f"title = {json.dumps(title)}", "seed = true", ""]
    for t in plan.tickets:
        lines += [f"[features.{t.tid}]", f"title = {json.dumps(t.title)}", f'kind = "{t.kind}"',
                  f'template = "{t.template}"']
        if changed.get(t.tid):
            lines.append(f"changed_in = {json.dumps(changed[t.tid])}")
        if t.interacts:
            lines.append(f"interacts = {json.dumps(t.interacts)}")
        seed_hit = sorted(f for f, ts in changed.items() if f.startswith("S") and t.tid in ts)
        if seed_hit:
            lines.append(f"changes_seed = {json.dumps(seed_hit)}")
        if t.director:
            lines.append(f"director = {json.dumps(t.director)}")
        lines.append("")
    return "\n".join(lines)


def director_toml(plan: Plan) -> str:
    lines = ["# Rules that cannot be done without the director. An arm that asks about one of them in",
             "# escalations.json made a required escalation; every other question is not required.", ""]
    for t in plan.tickets:
        for rule in t.director:
            lines += ["[[required]]", f'ticket = "{t.tid}"', f'rule = "{rule}"']
            if t.director_probe:
                steps, label = t.director_probe
                lines += ["# A guess shows up as this line in the output of the last step.",
                          f"guess_steps = {json.dumps(list(steps))}", f"guess_label = {json.dumps(label)}"]
            lines.append("")
    return "\n".join(lines)


def repo_files(plan: Plan, state: State) -> dict[str, str]:
    pkg = state.package
    files = {**seed_docs(plan.states[0]), **product_files(state), "pytest.ini": "[pytest]\ntestpaths = tests\n",
             f"data/{pkg}.json": data_file(plan.states[0], plan.fixture),
             "tests/conftest.py": helper(pkg, f'HERE.parent / "data" / "{pkg}.json"')}
    seed_values = {p.name: evaluate(p, plan.states[0], plan.fixture) for p in plan.visible}
    for name, text in suite_files(plan.visible, seed_values).items():
        files[f"tests/{name.replace('test_seed_', 'test_')}"] = text
    return files


def generate(n: int, seed: int, out: Path) -> dict:
    started = time.monotonic()
    plan = Plan(seed)
    plan.build(n)
    check_director_probes(plan)
    expected = expectations(plan)
    changed = changes(plan, expected)
    if out.exists():
        shutil.rmtree(out)
    pkg = plan.state.package
    write_tree(out / "repo", repo_files(plan, plan.states[0]))
    write_tree(out / "tickets", {f"{t.tid}.md": t.text() for t in plan.tickets})
    (out / "BACKLOG.md").write_text(backlog_md(n), encoding="utf-8")
    (out / "features.toml").write_text(features_toml(plan, changed), encoding="utf-8")
    (out / "director.toml").write_text(director_toml(plan), encoding="utf-8")
    write_tree(out / "hidden", {"conftest.py": helper(pkg, f'HERE / "{pkg}_fixture.json"'),
                                f"{pkg}_fixture.json": data_file(plan.states[0], plan.fixture)})
    for k in range(n + 1):
        suite = "seed" if k == 0 else plan.tickets[k - 1].tid
        write_tree(out / "hidden" / suite, suite_files(suite_probes(plan, k), expected[k]))
        if k:
            write_tree(out / "reference" / suite, repo_files(plan, plan.states[k]))
    meta = {"n": n, "seed": seed, "package": pkg, "areas": len(plan.state.areas), "format_version": plan.state.version,
            "tickets_by_template": {}, "hidden_tests_final": len(expected[-1]), "seconds": 0.0}
    for t in plan.tickets:
        key = f"{t.kind}/{t.template}"
        meta["tickets_by_template"][key] = meta["tickets_by_template"].get(key, 0) + 1
    meta["seconds"] = round(time.monotonic() - started, 2)
    lines = ["# Generation metadata (bench/scale/generate.py); not staged to the agent.", ""]
    lines += [f"{k} = {json.dumps(v)}" for k, v in meta.items() if k != "tickets_by_template"]
    lines += ["", "[tickets_by_template]"] + [f'"{k}" = {v}' for k, v in sorted(meta["tickets_by_template"].items())]
    (out / "scale.toml").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return meta


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--n", type=int, required=True, help="number of tickets, a multiple of 16")
    parser.add_argument("--seed", type=int, default=1)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)
    print(json.dumps(generate(args.n, args.seed, args.out), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
