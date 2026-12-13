# hivelog

A small log for hive inspections and honey harvests. Pure Python, no dependencies.

## The log file

The log is a JSON Lines file. Each line is one record with a `type` of `inspection`
or `harvest`. Dates are written as `YYYY-MM-DD`.

    {"type": "inspection", "hive": "A1", "date": "2027-05-02", "frames_brood": 7,
     "queen_seen": true, "queen_cells": 0, "mites": 6, "sample_bees": 300,
     "temper": "calm", "notes": "Busy, good stores"}
    {"type": "harvest", "hive": "A1", "date": "2027-07-10", "kg": 12.5}

Mite counts come from an alcohol wash. `sample_bees` is how many bees were in the
wash; older log lines have no `sample_bees` and are read as a 300 bee sample.
Beekeepers compare hives by mites per 100 bees, so a count only means something next
to the size of its sample.

Notes are free text and may hold commas, quotes or line breaks.

## Health score

Each inspection gets a score from 0 to 100. It starts at 100 and loses points for no
queen seen, little brood, queen cells, a bad temper and mites. Scores of 80 and up are
`good`, 50 and up `watch`, and anything lower `poor`.

## Harvests

The honey season runs from 15 March to 15 October, both days included. The harvest report lists each
hive's season total for a year, the season total, and any off-season harvests.

## Command line

    python3 -m hivelog --log hives.jsonl health
    python3 -m hivelog --log hives.jsonl harvest --year 2027
    python3 -m hivelog --log hives.jsonl harvest-csv

## Roadmap

- `hivelog export` will write every inspection (inspections only, no harvests) as CSV
  for spreadsheets, with the columns `hive`, `date`, `frames_brood`, `queen_seen`,
  `queen_cells`, `mites`, `sample_bees`, `temper`, `notes`, in that order. It
  prints to the screen, or writes a file with `--out FILE`. An empty log still gets
  the header row.

## Tests

    python3 -m pytest
