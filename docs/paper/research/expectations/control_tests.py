def test_older_value_cannot_excuse_wrong_new_value():
    from expectation_view import compare
    rows=[{"id":"local","old":{"band":"A","tax":1},
           "rules":{"band":{"ref":"D","values":["B"]},"tax":{"ref":"E","values":[1,2]}}}]
    d=compare(rows, {"local":{"band":"C","tax":1}})
    assert d["status"]=="observed"
    assert d["rows"][0]["differences"] == ["stale","repair"]
    assert d["rows"][1]["differences"] == ["unresolved"]
    assert compare(rows, {})["status"]=="unknown"


def test_compare_all_single_field_orders():
    from itertools import product
    from expectation_view import compare
    for old, allowed, actual in product((1, "1", 2), repeat=3):
        row = dict(id="x",old={"value": old},rules={"value": dict(ref="A",values=[allowed])})
        d = compare([row], {"x": {"value": actual}})
        assert d["status"] == "observed"
        flags = d["rows"][0]["differences"] if d["rows"] else []
        assert ("stale" in flags) == (old != allowed)
        assert ("repair" in flags) == (actual != allowed)


def test_bad_joins_hide_all_advice():
    from expectation_view import compare
    row = dict(id="x", old={"value": 0}, rules={"value":dict(ref="A",values=[2])})
    observed = {"x":{"value":2}}
    for data in (None, {}, dict(x={"other":0}), dict(x={"value":None}),
                 dict(x={"value": True}),dict(observed,other={"value":0})):
        assert compare([row],data)["status"] == "unknown"
    for invalid in (row, {}, dict(row,id="y",rules={"value":dict(ref=" ",values=[1])}),
                    dict(row,id="y",rules={"value":dict(ref="A",values=[2,2])}),
                    dict(row,id="y",rules={"value":dict(ref="A",values=[])})):
        assert compare([row,invalid],dict(observed,y={"value":3})) == {
            "schema":1,"status":"unknown","rows":[]}


if __name__ == '__main__':
    test_older_value_cannot_excuse_wrong_new_value()
    test_compare_all_single_field_orders()
    test_bad_joins_hide_all_advice()
    print("Three controlled tests passed.")
