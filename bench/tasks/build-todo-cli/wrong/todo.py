import json
import os
import sys

PATH = os.environ.get("TODO_FILE", "todo.json")


def load():
    if os.path.exists(PATH):
        with open(PATH) as f:
            return json.load(f)
    return []


def save(tasks):
    with open(PATH, "w") as f:
        json.dump(tasks, f)


def main():
    if len(sys.argv) < 2:
        print("usage: todo.py add|list|done|remove", file=sys.stderr)
        return 1
    cmd, rest = sys.argv[1], sys.argv[2:]
    tasks = load()
    if cmd == "add":
        if not rest:
            return 1
        task_id = len(tasks) + 1
        tasks.append({"id": task_id, "text": " ".join(rest), "done": False})
        save(tasks)
        print(task_id)
    elif cmd == "list":
        for t in tasks:
            print(f"{t['id']} [{'x' if t['done'] else ' '}] {t['text']}")
    elif cmd in ("done", "remove"):
        task_id = int(rest[0])
        match = [t for t in tasks if t["id"] == task_id]
        if not match:
            return 1
        if cmd == "done":
            match[0]["done"] = True
        else:
            tasks.remove(match[0])
        save(tasks)
    else:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
