# Print one receipt for an order, including after a retry

The checkout team owns feature `print`. Run this when `desk.py` or the
`receipt.events` output of `orders.py` changes. The order tests check the
customer message in [messages.py](../../messages.py). A second paper slip can still reach the printer.

Use Python 3.11+ in an approved, disposable local copy. Review the
[replay](../../checks/replay.py) and [desk](../../desk.py) before running.
Allow the helper to launch two local desk processes and use temporary files. Stop if the target
uses a real printer, credentials, a network or existing records.

Run `python3 -B checks/replay.py` from the project root on the baseline and
again on the candidate. Use the same reviewed helper on both. It creates a
new empty folder for each run and runs the desk twice in that folder.
Each process must finish successfully within five seconds.

| Action | Terminal reply | Complete contents of printer.txt |
| --- | --- | --- |
| Issue R7 | `issued R7` | One line, `R7` |
| Send R7 again | `duplicate R7` | Still one line, `R7` |

Expect two pass lines and exit 0. A second slip fails the repeat case even
if the reply is correct. A crash, timeout or missing observation leaves the
check incomplete. The helper removes its own folder on exit. Check for any
leftover fixture after interruption and confirm the checkout is unchanged.
Retain both lines and the exit for each revision in the private ticket
evidence, including failures after a later fix. Rerun after a contract or
helper change. Report the printer result separately from the suite.
