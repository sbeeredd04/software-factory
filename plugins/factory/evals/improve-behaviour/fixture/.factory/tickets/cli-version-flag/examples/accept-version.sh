# run: sh .factory/tickets/cli-version-flag/examples/accept-version.sh
set -e
out=$(python3 cli.py --version)
test "$out" = "0.1.0"
