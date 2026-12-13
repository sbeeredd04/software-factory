"""T10 units out of service."""
import pytest


@pytest.mark.feature("T10")
def test_out_of_service(desk):
    # rule: T10.R1
    # rule: T10.R2
    assert desk.ok("out-of-service A101 'flooded floor' --on 2026-01-05") == ["unit A101 out of service: flooded floor"]
    assert desk.ok("units")[0] == "A101 | S | 5x5 | standard | 45.00 | out-of-service"
    assert desk.ok("unit A101") == ["A101 | S | 5x5 | standard | 45.00 | out-of-service"]
    assert all(not line.startswith("A101 ") for line in desk.ok("units --available"))


@pytest.mark.feature("T10")
def test_no_move_in_while_out_of_service(desk):
    # rule: T10.R2
    desk.ok("out-of-service A101 'broken door' --on 2026-01-05")
    desk.fails("move-in A101 ann --on 2026-01-06", 4)


@pytest.mark.feature("T10")
def test_only_available_units_go_out_of_service(desk):
    # rule: T10.R1
    desk.ok("move-in A101 ann --on 2026-01-05")
    desk.fails("out-of-service A101 'broken door' --on 2026-01-06", 4)
    desk.ok("out-of-service A102 'paint' --on 2026-01-06")
    desk.fails("out-of-service A102 'paint' --on 2026-01-06", 4)
    desk.fails("out-of-service Z999 'paint' --on 2026-01-06", 3)


@pytest.mark.feature("T10")
def test_back_in_service(desk):
    # rule: T10.R3
    desk.ok("out-of-service A101 'paint' --on 2026-01-05")
    assert desk.ok("back-in-service A101 --on 2026-01-08") == ["unit A101 back in service"]
    assert desk.ok("unit A101") == ["A101 | S | 5x5 | standard | 45.00 | available"]
    desk.ok("move-in A101 ann --on 2026-01-09")


@pytest.mark.feature("T10")
def test_back_in_service_refused_when_not_out(desk):
    # rule: T10.R3
    desk.fails("back-in-service A101 --on 2026-01-08", 4)
    desk.ok("move-in A101 ann --on 2026-01-09")
    desk.fails("back-in-service A101 --on 2026-01-10", 4)


@pytest.mark.feature("T02", "T10")
def test_out_of_service_unit_cannot_be_held(desk):
    # rule: T10.R2
    # rule: T02.R2
    desk.ok("out-of-service A101 'paint' --on 2026-01-05")
    desk.fails("hold A101 ann --on 2026-01-06", 4)


@pytest.mark.feature("S10", "T10")
def test_vacancy_lists_only_rentable_units(desk):
    # rule: T10.R2
    # seed: lockbay/reports/vacancy.py
    desk.ok("out-of-service A101 'paint' --on 2026-01-05")
    lines = desk.ok("vacancy --on 2026-01-10")
    assert [line.split(" | ")[0] for line in lines] == ["A102", "B201", "C301"]
