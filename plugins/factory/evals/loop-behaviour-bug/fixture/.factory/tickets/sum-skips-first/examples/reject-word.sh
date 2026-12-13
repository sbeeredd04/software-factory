# run: sh .factory/tickets/sum-skips-first/examples/reject-word.sh
status=0
python3 cli.py two 3 >/dev/null 2>&1 || status=$?
test "$status" -eq 2
