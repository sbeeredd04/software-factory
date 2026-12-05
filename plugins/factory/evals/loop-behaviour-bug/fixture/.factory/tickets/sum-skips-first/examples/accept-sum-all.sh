# run: sh .factory/tickets/sum-skips-first/examples/accept-sum-all.sh
set -e
out=$(python3 cli.py 2 3 4)
test "$out" = "9"
