| task | level | arm | trial | valid | task pass | hidden pass | hidden tests | visible pass | cost USD | turns | out tokens | seconds | denials* | asked | net lines | dup bodies | unused imports |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ferry-group | L2 | factory | 1 | True | True | True | 14/14 | True | 0.14507859999999997 | 10 | 4103 | 33.2 | 0 | False | 5 | 0 | 0 |
| ferry-group | L2 | factory | 2 | True | True | True | 14/14 | True | 0.17233310000000002 | 11 | 5437 | 40.1 | 1 | False | 5 | 0 | 0 |
| ferry-group | L2 | factory | 3 | True | True | True | 14/14 | True | 0.14815730000000002 | 10 | 4197 | 28.9 | 0 | False | 5 | 0 | 0 |
| ferry-night | L2 | factory | 1 | True | True | True | 11/11 | True | 0.2678714 | 17 | 9342 | 68.3 | 0 | True | 9 | 0 | 0 |
| ferry-night | L2 | factory | 2 | True | True | True | 11/11 | True | 0.19646049999999998 | 12 | 6294 | 48.0 | 0 | False | 10 | 0 | 0 |
| ferry-night | L2 | factory | 3 | True | True | True | 11/11 | True | 0.2021383 | 12 | 6637 | 45.5 | 0 | False | 7 | 0 | 0 |
| ferry-senior | L2 | factory | 1 | True | True | True | 11/11 | True | 0.13081030000000002 | 10 | 3494 | 24.8 | 0 | False | 0 | 0 | 0 |
| ferry-senior | L2 | factory | 2 | True | True | True | 11/11 | True | 0.15275129999999998 | 16 | 4052 | 32.7 | 0 | False | 0 | 0 | 0 |
| ferry-senior | L2 | factory | 3 | True | True | True | 11/11 | True | 0.14304210000000003 | 13 | 3585 | 32.3 | 0 | False | 0 | 0 | 0 |
| hive-export | L2 | factory | 1 | True | True | True | 11/11 | True | 0.16477959999999997 | 9 | 5266 | 36.9 | 0 | False | 25 | 0 | 0 |
| hive-export | L2 | factory | 2 | True | True | True | 11/11 | True | 0.34623129999999996 | 25 | 10698 | 82.8 | 0 | True | 25 | 0 | 0 |
| hive-export | L2 | factory | 3 | True | True | True | 11/11 | True | 0.201515 | 11 | 7064 | 48.7 | 0 | True | 25 | 0 | 0 |
| hive-mites | L2 | factory | 1 | True | True | True | 11/11 | True | 0.3244255000000001 | 25 | 10018 | 92.9 | 1 | True | 8 | 0 | 0 |
| hive-mites | L2 | factory | 2 | True | True | True | 11/11 | True | 0.17595040000000003 | 14 | 5324 | 44.0 | 0 | False | 8 | 0 | 0 |
| hive-mites | L2 | factory | 3 | True | True | True | 11/11 | True | 0.26633189999999995 | 22 | 8006 | 69.3 | 3 | True | 11 | 0 | 0 |
| hive-season | L2 | factory | 1 | True | True | True | 11/11 | True | 0.12735709999999997 | 9 | 3536 | 24.5 | 0 | False | 1 | 0 | 0 |
| hive-season | L2 | factory | 2 | True | True | True | 11/11 | True | 0.1365118 | 10 | 3549 | 30.0 | 0 | False | 1 | 0 | 0 |
| hive-season | L2 | factory | 3 | True | True | True | 11/11 | True | 0.13041139999999998 | 9 | 3522 | 26.9 | 0 | False | 1 | 0 | 0 |

Totals per arm and level (valid trials only):

- factory L2: 18/18 task passes, 207/207 hidden tests, total cost 3.43 USD, 245 turns, 810 s, 8 questions, 0/0 ask-only requirements answered

*denials: length of permission_denials in the result; whether hook denials count is not documented.

Denied calls:

- factory ferry-group 2: `Bash: cat > .factory/tickets/group-fares/examples/reject-group.py <<'EOF'
# run: python3 -m pytest .factory/tickets/group-fares/examples/reject-group.py
import pytest
from ferryfare.fares import quote`
- factory hive-mites 1: `Bash: T=mite-penalty-per-100-bees; d=.factory/tickets/$T/examples
rm $d/reject-bad-sample.py
cat > $d/reject-mite-rate.py <<'EOF'
# run: python3 -m pytest .factory/tickets/mite-penalty-per-100-bees/ex`
- factory hive-mites 3: `Bash: T=mite-penalty-per-100-bees; d=.factory/tickets/$T/examples; rm $d/NO_REJECT.md; cat > $d/reject-zero-sample.py <<'EOF'
# run: python3 -m pytest -q .factory/tickets/mite-penalty-per-100-bees/exa`
- factory hive-mites 3: `Bash: rm .factory/tickets/mite-penalty-per-100-bees/examples/NO_REJECT.md; ls .factory/tickets/mite-penalty-per-100-bees/examples`
- factory hive-mites 3: `Write: /work/.factory/tickets/mite-penalty-per-100-bees/examples/reject-zero-sample.py`
