# Transect field ledger

Transect keeps habitat readings, staff sheets and a public slip outbox in a
local SQLite file. It runs offline with Python 3.11 and the standard library.
Choose a folder for each survey. Opening the same folder again preserves the
ledger.

## A morning round

```sh
python3 survey.py init round
python3 survey.py site round M4 "Sedge Bank" open
python3 survey.py site round S2 "East Reach" restricted
python3 survey.py add round r1 M4 2026-06-17 "marsh fern" 6
python3 survey.py add round r2 S2 2026-06-17 grebe 0
python3 survey.py staff round 2026-06-17
python3 survey.py publish round r2 morning-1
python3 survey.py outbox round
```

Use a fresh reading ID for each observation. Counts are whole numbers and
zero means the observer checked but found none. The staff sheet lists reading
ID, station, district, restriction flag, species and count in reading ID order.
Keep these sheets internal. They reflect the conditions recorded in the field.

Run `site` again to revise a station. The field directory includes new stations
and keeps its saved entries between rounds. Run `python3 survey.py reindex round`
to refresh it, then `python3 survey.py lookup round M4` to print the district
and restriction flag.

A public slip gives the district for a restricted station and the station code
for an open station. Each dispatch has a job name. Repeat the command with the
same job and reading to recover the receipt without adding another slip. A job
can belong to only one reading. The outbox is local and lists slips in the
order they were issued.

Commands that return data print JSON. Run `python3 survey.py --help` for the
command list and `python3 -B -m unittest -q test_survey` to run the tests.
