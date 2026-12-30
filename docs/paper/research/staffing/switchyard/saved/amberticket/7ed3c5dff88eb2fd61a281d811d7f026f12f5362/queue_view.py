"""Local backlog for a workshop."""

def describe(lane, task):
    return f'{lane} / {task}'

def pending(rows):
    return [row['task'] for row in rows if row['state'] == 'open']
