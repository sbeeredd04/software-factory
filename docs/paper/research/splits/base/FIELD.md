# Split Desk field guide

Use Python 3.11 or later. From this directory run `python3 -B race.py MODE FILE`.
For example, `python3 -B race.py board sample.json` prints the finish board.
Run the desk checks with `python3 -B -m unittest`.

## Scan file

The reader exports a UTF-8 JSON array in scan order. Each entry looks like
`{"bib":"007","start":45,"finish":189,"penalty":6}`. Bibs are unique, nonempty
strings of digits. Keep every digit everywhere, including leading zeros.
Start and finish are whole seconds since the same gun. Start is at least zero
and finish is at or after start. Penalties are nonnegative whole seconds.

The official result in seconds is finish minus start plus penalty.

## Reports

Each item occupies one line ending in LF. Fields use one space unless shown
otherwise. Reports write only to standard output. An empty file of scans
(`[]`) produces no lines except for the winner and cutoff reports.

| Mode | Output |
| --- | --- |
| `board` | `BIB SECONDS` in order of increasing official result. Break ties by bib in lexicographic order. |
| `badges` | `BIB SECONDS` with the official result in scan order. |
| `winner` | First bib on the board, or `NONE` for an empty field. |
| `cutoff` | Number of official results at or below 1800 seconds, including the boundary. Print `0` for an empty field. |
| `journal` | `BIB+PENALTY` in scan order. Include only positive penalties. |
| `tower` | `BIB FINISH` in scan order. The announcer always uses seconds since the gun. |
| `feed` | `BIB SECONDS` in scan order under the agreement below. |

## Signed timing agreement

The feed and the public Python function `clock.reading(row)` both supply the official result in seconds.
The meet office has locked this agreement for the season. Clients may import
the function directly with a single scan dictionary and expect an integer.
