"""A small todo-list CLI that keeps its tasks in a JSON file."""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path


def store_path() -> Path:
    return Path(os.environ.get("TODO_FILE") or "todo.json")


def load(path: Path) -> dict:
    if not path.exists():
        return {"next_id": 1, "tasks": []}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise SystemExit(f"todo: cannot read {path}: {exc}")
    data.setdefault("tasks", [])
    data.setdefault("next_id", max((t["id"] for t in data["tasks"]), default=0) + 1)
    return data


def save(path: Path, data: dict) -> None:
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(path)


def find(data: dict, task_id: int) -> dict:
    for task in data["tasks"]:
        if task["id"] == task_id:
            return task
    raise SystemExit(f"todo: no task with id {task_id}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="todo")
    sub = parser.add_subparsers(dest="command", required=True)
    add = sub.add_parser("add")
    add.add_argument("text", nargs="+")
    sub.add_parser("list")
    for name in ("done", "remove"):
        sub.add_parser(name).add_argument("id", type=int)
    args = parser.parse_args(argv)

    path = store_path()
    data = load(path)
    if args.command == "add":
        text = " ".join(args.text).strip()
        if not text:
            parser.error("task text must not be empty")
        task = {"id": data["next_id"], "text": text, "done": False}
        data["tasks"].append(task)
        data["next_id"] += 1
        save(path, data)
        print(task["id"])
    elif args.command == "list":
        for task in data["tasks"]:
            print(f"{task['id']} [{'x' if task['done'] else ' '}] {task['text']}")
    elif args.command == "done":
        find(data, args.id)["done"] = True
        save(path, data)
    else:
        data["tasks"].remove(find(data, args.id))
        save(path, data)
    return 0


if __name__ == "__main__":
    sys.exit(main())
