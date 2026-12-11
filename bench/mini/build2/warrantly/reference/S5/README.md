# warrantly

Warranties and repair tickets for a small appliance shop, run from the command line.

    python -m warrantly --db warrantly.json <command> ...

## How the tool is called (stable across releases)

- The package is named `warrantly`. Its entry point is the function
  `warrantly.cli.main(argv)`: it takes the argument list without the program name, prints its
  output to standard output and returns the exit code as an int. It never calls `sys.exit`
  itself. `python -m warrantly ...` runs the same thing.
- The data file is chosen with `--db PATH`, given before the command. It is created when first
  written. A command that fails leaves the file untouched.
- Days are written YYYY-MM-DD and are given with `--on DAY` after the command (default: today).
- Money is printed with two decimals, for example `0.75` or `45.00`.
- On failure nothing goes to standard output, a short message goes to standard error, and the
  exit code is not 0. Bad input (unknown or duplicate ids, blank fields, bad days, numbers or
  amounts, usage mistakes) is exit code 2. Other codes are given with each command.

## Development

    python -m pytest
