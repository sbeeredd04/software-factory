# run: python3 -B -m pytest -q -p no:cacheprovider tests/test_priority_evidence.py
# at: tests/test_priority_evidence.py
def test_a_gain_can_mask_a_loss():
    from scripts.priority_evidence import compare
    plan = {"protect":["save"], "required":["restore"], "optional":["sort","theme"]}
    before = {"head":"a", "checks":{"save":True, "restore":True, "sort":False, "theme":False}}
    after = {"head":"b", "checks":{"save":True, "restore":False, "sort":True, "theme":True}}
    report = compare(plan, ("a","b"), before, after)
    assert report["lost"] == ["restore"]
    assert report["required_open"] == ["restore"]
    assert report["added"] == ["sort","theme"]
    assert compare(plan, ("a","merged"), before, after)["status"] == "unknown"


def test_compare_requires_the_same_complete_plan_and_verdicts():
    from scripts.priority_evidence import compare
    plan = dict(protect=["p"], required=["q"], optional=[])
    row = dict(head="a", checks={"p": False, "q": True})
    for invalid in (None, {}, dict(p=False), dict(p=True, q=1), dict(p=False, q=None),
                    dict(p=True, q="blocked"), dict(p=True, q=False, extra=True)):
        for pair in ((row, dict(row, checks=invalid)), (dict(row, checks=invalid), row)):
            assert compare(plan, ["a", "a"], *pair)["status"] == "unknown"
    for manifest in (None, {}, dict(plan, required=[]), dict(plan, optional=["p"]),
                     dict(plan, required="q"), dict(plan, required=["q", "q"])):
        assert compare(manifest, ["a", "a"], row, row)["status"] == "unknown"
    assert compare(plan, ["a", "a"], row, row)["protected_open"] == ["p"]
