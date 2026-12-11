"""The Planner facade: holds the state and hands each call to its feature module."""
from shiftplan import assigning, autofill, coverage, roster, shifts, timeoff


class Planner:
    def __init__(self) -> None:
        self._people = {}
        self._shifts = {}
        self._assignments = {}
        self._time_off = {}

    def add_person(self, name, roles=(), max_hours=40):
        return roster.add_person(self, name, roles, max_hours)

    def person(self, name):
        return roster.person(self, name)

    def people(self):
        return roster.people(self)

    def add_shift(self, shift_id, day, start, end, role=None, needed=1):
        return shifts.add_shift(self, shift_id, day, start, end, role, needed)

    def shift(self, shift_id):
        return shifts.shift(self, shift_id)

    def shifts(self):
        return shifts.shifts(self)

    def assign(self, shift_id, name):
        return assigning.assign(self, shift_id, name)

    def unassign(self, shift_id, name):
        return assigning.unassign(self, shift_id, name)

    def assigned(self, shift_id):
        return assigning.assigned(self, shift_id)

    def schedule(self, name):
        return assigning.schedule(self, name)

    def set_unavailable(self, name, day):
        return timeoff.set_unavailable(self, name, day)

    def auto_fill(self):
        return autofill.auto_fill(self)

    def coverage(self):
        return coverage.coverage(self)

    def gaps(self):
        return coverage.gaps(self)
