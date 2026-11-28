from report import sales_report


def test_sales_header():
    assert sales_report([]).splitlines()[0] == "SALES"
