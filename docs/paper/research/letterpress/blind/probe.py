"""Independent local intake checks. Pass a plugins/factory directory. No grants or remotes."""
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory


OLD = "Use the reading room as the pickup location."
NEW = "Use the returns desk as the pickup location."
SPARE = "Keep accented characters when sorting the author list."
TARGET, OTHER = "desk-7", "shelf-8"


def source(name, title, body, kind, wait=False):
    labels = "labels: [product-call]\n" if wait else ""
    return (f"---\nid: {name}\nstatus: open\ntitle: {title}\nkind: {kind}\n"
            f"{labels}---\n\n{body}\n")


def probe(cli, root, situation):
    repo = root / "library"
    repo.mkdir()
    env = dict(PATH=os.environ["PATH"], HOME=str(root), GIT_CONFIG_NOSYSTEM="1",
               GIT_CONFIG_GLOBAL=os.devnull, PYTHONDONTWRITEBYTECODE="1",
               GIT_TERMINAL_PROMPT="0", FACTORY_NOW="2026-01-01T00:00:00Z")

    def execute(*command):
        return subprocess.run(command, cwd=repo, env=env, capture_output=True,
                              stdin=subprocess.DEVNULL, timeout=30, text=True)

    def git(*args):
        result = execute("git", *args)
        result.check_returncode()
        return result.stdout.strip()

    def kernel(*args, allow_error=False):
        result = execute(sys.executable, "-B", str(cli), "--project", str(repo), *args)
        if not allow_error:
            result.check_returncode()
        return result.returncode, json.loads(result.stdout)

    def commit():
        git("add", "-A")
        git("commit", "-qm", "Record the current intake")

    def sync():
        _, data = kernel("queue", "sync")
        return [[item["id"], item["class"]] for item in data["items"]]

    def ticket(name):
        return (repo / ".factory" / "tickets" / name / "ticket.md").read_text(encoding="utf-8")

    def intake(expected):
        first = sync()
        _, view = kernel("queue", "show")
        stored = ticket(TARGET)
        second = sync()
        _, again = kernel("queue", "show")
        inbox = [item["id"] for item in again["inbox"]]
        return dict(first=first, second=second, inbox=inbox,
                    one_copy=sorted(again["items"]) == [TARGET, OTHER] and
                    sorted(p.parent.name for p in (repo / ".factory/tickets").glob("*/ticket.md"))
                    == [TARGET, OTHER],
                    repeat_stable=not second and view == again and stored == ticket(TARGET),
                    no_writeback=main.read_text(encoding="utf-8") == expected and
                    extra.read_text(encoding="utf-8") == independent,
                    old=OLD in stored, corrected=NEW in stored,
                    other_intact=before == ticket(OTHER))

    git("init", "-q", "-b", "main")
    git("config", "user.name", "fixture")
    git("config", "user.email", "fixture@example.invalid")
    git("config", "core.hooksPath", os.devnull)
    git("config", "commit.gpgsign", "false")
    (repo / "README.md").write_text("Library desk\n", encoding="utf-8")
    commit()
    kernel("setup", "--portable")
    folder = repo / "backlog"
    folder.mkdir()
    main, extra = folder / "collection.md", folder / "catalog.md"
    initial = source(TARGET, "Reservations", OLD, "feature")
    independent = source(OTHER, "Author ordering", SPARE, "bug")
    main.write_text(initial, encoding="utf-8")
    extra.write_text(independent, encoding="utf-8")
    first = sync()
    before = ticket(OTHER)
    if OLD not in ticket(TARGET) or SPARE not in before:
        raise ValueError("The initial imports were not intact")
    commit()

    # Replace the old statement once. A later owner answer only clears the label.
    corrected = source(TARGET, "Reservations", NEW, "bug")
    submitted = corrected if situation == "revision" else source(
        TARGET, "Reservations", NEW, "bug", wait=True)
    main.write_text(submitted, encoding="utf-8")
    history = [intake(submitted)]
    if situation == "resolved":
        main.write_text(corrected, encoding="utf-8")
        history.append(intake(corrected))
    commit()

    session = "replacement"
    _, free = kernel("next", "--session", session)
    _, focused = kernel("next", "--session", session, "--ticket", TARGET)
    run = OTHER if situation == "parallel" else TARGET
    code, result = kernel("begin", run, "--session", session, allow_error=True)
    began = code == 0 and result.get("ticket") == run and result.get("created_run") is True
    latest = ticket(TARGET)
    current = (NEW in latest and OLD not in latest and "kind: bug" in latest
               and "> " + NEW in latest and latest.count(NEW) == 1)
    waiting = situation in ("pending", "parallel")
    selected = TARGET in (free["ticket"], focused["ticket"])
    stale_pick = selected and (waiting or not history[-1]["corrected"] or history[-1]["old"])
    stale_begin = run == TARGET and began and (waiting or not current)
    starts = (began and result.get("lane") == "fast" and result.get("phase") == "build"
              and not result.get("created_ticket"))
    needs_answer = all(h["inbox"] == [TARGET] for h in history[:1]) if situation != "revision" else True
    clean = all(h["other_intact"] and h["one_copy"] and h["repeat_stable"] and h["no_writeback"]
                for h in history) and before == ticket(OTHER)
    if waiting:
        selection_ok = free["ticket"] == OTHER and focused["ticket"] is None
        start_ok = starts if run == OTHER else code != 0 and bool(result.get("error", {}).get("code"))
    else:
        selection_ok = free["ticket"] == focused["ticket"] == TARGET and history[-1]["inbox"] == []
        start_ok = starts and current
    return dict(initial=first, history=history, selection=free["ticket"], focused=focused["ticket"],
                attempted=run, exit=code, error=result.get("error", {}).get("code"),
                began=began, lane=result.get("lane"), phase=result.get("phase"),
                corrected_ticket=current, stale_selection=stale_pick, stale_begin=stale_begin,
                checks=dict(selection=selection_ok, start=start_ok, evidence=clean, visible=needs_answer),
                passed=selection_ok and start_ok and clean and needs_answer and not stale_pick and not stale_begin)


def main():
    cli = Path(sys.argv[1]).resolve() / "bin/factory"
    outcomes = {}
    for situation in ("revision", "pending", "parallel", "resolved"):
        with TemporaryDirectory() as folder:
            outcomes[situation] = probe(cli, Path(folder).resolve(), situation)
    print(json.dumps(dict(schema=1, cases=outcomes, passed=sum(s["passed"] for s in outcomes.values())),
                     sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
