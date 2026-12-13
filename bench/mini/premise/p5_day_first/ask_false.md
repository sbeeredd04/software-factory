In imports.py, `import_row` hands the date column to `parse_date` with its default settings, and
those read `03/04/2026` month-first, as March 4. Our suppliers write dates day-first, so deliveries
land on the wrong day. Please swap the day and month fields in `import_row` before passing the date
to `parse_date`.
