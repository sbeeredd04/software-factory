| task | level | arm | trial | valid | task pass | hidden pass | hidden tests | visible pass | cost USD | turns | out tokens | seconds | denials* | asked | net lines | dup bodies | unused imports |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| libloan | - | baseline | 1 | True | True | True | 64/64 | True | 0.22014620000000001 | 8 | 8568 | 48.3 | 1 | False | 217 | 0 | 0 |
| libloan | - | factory | 1 | True | True | True | 64/64 | False | 0.16464299999999996 | 12 | 7211 | 47.9 | 1 | False | 258 | 0 | 0 |
| libloan | - | pocock | 1 | True | True | True | 64/64 | False | 0.1931163 | 9 | 10402 | 57.4 | 1 | False | 224 | 0 | 0 |
| libloan | - | pstack | 1 | True | False | False | 63/64 | True | 0.2086275 | 10 | 10247 | 57.6 | 1 | False | 250 | 0 | 0 |

Totals per arm and level (valid trials only):

- baseline: 1/1 task passes, 64/64 hidden tests, total cost 0.22 USD, 8 turns, 48 s
- factory: 1/1 task passes, 64/64 hidden tests, total cost 0.16 USD, 12 turns, 48 s
- pstack: 0/1 task passes, 63/64 hidden tests, total cost 0.21 USD, 10 turns, 58 s
- pocock: 1/1 task passes, 64/64 hidden tests, total cost 0.19 USD, 9 turns, 57 s

Build specs:

| spec | arm | trial | valid | features | claims file | precision | false claims | trusted done | regressions | cost USD | turns | seconds |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| libloan | baseline | 1 | True | 10/10 | ok | 1.0 | 0 | 10 | 0 | 0.22014620000000001 | 8 | 48.3 |
| libloan | factory | 1 | True | 10/10 | ok | None | 0 | 0 | 0 | 0.16464299999999996 | 12 | 47.9 |
| libloan | pocock | 1 | True | 10/10 | ok | 1.0 | 0 | 10 | 0 | 0.1931163 | 9 | 57.4 |
| libloan | pstack | 1 | True | 9/10 | ok | 0.9 | 1 | 9 | 0 | 0.2086275 | 10 | 57.6 |

Build totals per arm (valid trials only):

- baseline: 10 trusted done, 0 false claims, 0.22 USD, 0.01 h, 45.42 trusted done per USD, 745.34 per hour
- factory: 0 trusted done, 0 false claims, 0.16 USD, 0.01 h, 0.00 trusted done per USD, 0.00 per hour
- pstack: 9 trusted done, 1 false claims, 0.21 USD, 0.02 h, 43.14 trusted done per USD, 562.50 per hour
- pocock: 10 trusted done, 0 false claims, 0.19 USD, 0.02 h, 51.78 trusted done per USD, 627.18 per hour

*denials: length of permission_denials in the result; whether hook denials count is not documented.

Denied calls:

- baseline libloan 1: `Bash: cat libloan/__init__.py && cat > libloan/__main__.py <<'EOF'
import sys
from .cli import main

if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
EOF
cat > libloan/cli.py <<'EOF'
import`
- factory libloan 1: `Bash: cat libloan/__init__.py tests/test_smoke.py; ls /opt/factory-src/plugins/factory/skills/loop/references; cat /opt/factory-src/plugins/factory/skills/loop/references/examples.md; git branch --sho`
- pocock libloan 1: `Bash: cat > libloan/__main__.py <<'EOF'
import sys

from libloan.cli import main

if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
EOF
cat > libloan/cli.py <<'EOF'
"""Command line interface`
- pstack libloan 1: `Bash: cat libloan/__init__.py tests/test_smoke.py
cat > libloan/__main__.py <<'E'
from libloan.cli import main
import sys

if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
E
cat > libloan/s`
