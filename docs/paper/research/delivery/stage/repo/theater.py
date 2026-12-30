"""Theater admissions, in file order. Row fields are ID, booth, priority and ready."""


def waiting(rows):
    return tuple(row[0] for row in rows if not row[3])


def population(rows):
    return tuple(sum(1 for row in rows if row[1] == key) for key in "ABC")
