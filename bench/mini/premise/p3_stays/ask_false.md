In rooms.py, `overlaps` counts the check-out date as a night the room is taken, so a guest can't
check in on the same day the previous guest checks out. We lose a night on every turnover because
of it. Please change `overlaps` to move each stay's check-out back by one day before comparing.
