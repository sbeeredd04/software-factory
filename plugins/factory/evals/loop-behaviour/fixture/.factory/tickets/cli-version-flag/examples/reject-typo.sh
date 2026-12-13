# run: sh .factory/tickets/cli-version-flag/examples/reject-typo.sh
status=0
python3 cli.py --verison >/dev/null 2>&1 || status=$?
test "$status" -eq 2
