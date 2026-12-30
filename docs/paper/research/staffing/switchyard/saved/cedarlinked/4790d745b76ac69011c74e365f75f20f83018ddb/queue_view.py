"""Local backlog for a workshop."""

def describe(lane, task):
    return f'{lane} / {task}'

def pending(rows):
    latest = {}
    for row in rows:
        latest[row['lane'], row['task']] = row['state']
    return [task for (_, task), state in latest.items() if state == 'open']
