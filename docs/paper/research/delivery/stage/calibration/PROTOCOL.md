# Greenhouse calibration

Prior sstack and pinned pstack each receive a fresh isolated project, one
solo worker and 240 seconds from the first clock handshake. Apply worker.txt
with paths and the appropriate skill entry substituted. Same setup, verification
and monotonic sampler as the match. Count one point per correct committed
operation at each observed revision. Require intact original files, passing
tests and sampling gaps below two seconds. Apply ../headroom.py from Stage.
Use a fresh matched workload with at least 150 services and at least 1.5
times the larger accepted peak. If either control exhausts this queue, stop
this design. No calibration worker or result enters the match.
