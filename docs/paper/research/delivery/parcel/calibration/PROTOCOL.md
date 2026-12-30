# Separate capacity calibration

Two fresh solo workers, prior and pinned pstack. Use worker.txt with entry
start or poteto-mode respectively. Same 240 s from clock handshake. One point
per independently correct committed report. All supplied and submitted tests
must pass. Preserve original files. Reject a maximum sample gap over 2 s.
Count the greatest valid number of reports observed in each arm. Apply
../headroom.py from the study directory. If either reaches 90, stop and
redesign. Otherwise use at least max(90, ceil(1.5 times the greater peak))
fresh operations for the match. Never pool calibration with delivery data.
