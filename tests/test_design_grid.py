"""Count the machine pairs independently and exercise the oracle on concrete traces."""

import json
from pathlib import Path
import runpy

STUDY = Path(__file__).resolve().parents[1] / "docs/paper/research/design_flow/grid.py"
grid = runpy.run_path(str(STUDY))


def test_grid_counts_by_observable_classes_and_replay():
    report = grid["experiment"]()
    # Fix the two first-event outputs. There are 64 machines with that row.
    # 28 always show that row, the others split into nine groups of four after
    # two events. After a third event all 36 of those machines are distinct.
    constant = 4 * 4 + 3 * 4
    pairs = 256 ** 2
    same_at_one = 4 * 64 ** 2
    same_at_two = 4 * (constant ** 2 + 9 * 4 ** 2)
    same_at_three = 4 * (constant ** 2 + 36)
    assert report["ordered_pairs"] == pairs
    assert report["words_per_machine"] == 2 + 4 + 8 + 16
    assert report["equivalent"] == same_at_three
    assert report["different"] == pairs - same_at_three
    assert report["shortest_length"] == {
        "1": pairs - same_at_one, "2": same_at_one - same_at_two,
        "3": same_at_two - same_at_three, "4": 0,
    }
    assert report["mismatches"] == 0
    assert json.dumps(report, indent=2, sort_keys=True) + "\n" == STUDY.with_suffix(".json").read_text()


def test_hidden_states_do_not_count_as_disagreements():
    values = grid["observations"]
    # Both always output zero, even though one toggles state after every event.
    result, ties = grid["expected"](values((0, 0, 0, 0)), values((2, 2, 0, 0)))
    assert result == ("equivalent", None, None, None)
    assert ties == 0


def test_multiple_three_step_witnesses_follow_declared_order_and_orientation():
    values = grid["observations"]
    # Each reaches state 1 only on z. The next event returns to 0 on the left
    # and stays in 1 on the right. Only the third event exposes this change.
    left, right = values((2, 0, 1, 1)), values((2, 0, 3, 3))
    result, ties = grid["expected"](left, right)
    assert result == ("different", ["z", "z", "z"], "0", "1")
    assert ties == 4
    assert grid["expected"](right, left)[0][2:] == ("1", "0")
