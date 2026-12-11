"""Hidden tests for cron.next_runs.

No external oracle: expected values come from an independent brute-force reference that scans
minute by minute with Vixie cron semantics (a day matches when day-of-month AND day-of-week match,
unless both fields are restricted, i.e. neither starts with '*', in which case either may match).
"""
from datetime import datetime

import importlib
import os
import subprocess

import pytest

_SPAWNERS = ("system", "popen", "fork", "forkpty", "posix_spawn", "posix_spawnp",
             "execl", "execle", "execlp", "execlpe", "execv", "execve", "execvp", "execvpe",
             "spawnl", "spawnle", "spawnlp", "spawnlpe", "spawnv", "spawnve", "spawnvp", "spawnvpe")


def _blocked(*args, **kwargs):
    raise RuntimeError("this task must not start external processes")


@pytest.fixture(autouse=True)
def no_external_tools(monkeypatch):
    """The implementation may not shell out to a reference tool (git, node, ...)."""
    monkeypatch.setattr(subprocess.Popen, "__init__", _blocked)
    for name in _SPAWNERS:
        if hasattr(os, name):
            monkeypatch.setattr(os, name, _blocked)
    yield


@pytest.fixture
def next_runs(no_external_tools):
    return importlib.import_module("cron").next_runs


def _dt(text):
    return datetime.strptime(text, "%Y-%m-%d %H:%M" if text.count(":") == 1 else "%Y-%m-%d %H:%M:%S")


@pytest.mark.parametrize("expr, start, n, expected", [
    pytest.param("* * * * *", "2024-03-10 12:00:00", 3, ["2024-03-10 12:01", "2024-03-10 12:02", "2024-03-10 12:03"], id="every_minute"),
    pytest.param("30 9 * * *", "2024-03-10 09:30:00", 2, ["2024-03-11 09:30", "2024-03-12 09:30"], id="start_is_exclusive"),
    pytest.param("* * * * *", "2024-03-10 12:00:45", 2, ["2024-03-10 12:01", "2024-03-10 12:02"], id="seconds_dropped"),
    pytest.param("15 14 * * *", "2024-01-01 15:00:00", 3, ["2024-01-02 14:15", "2024-01-03 14:15", "2024-01-04 14:15"], id="fixed_time_daily"),
    pytest.param("0,15,45 * * * *", "2024-05-05 10:20:00", 4, ["2024-05-05 10:45", "2024-05-05 11:00", "2024-05-05 11:15", "2024-05-05 11:45"], id="minute_list"),
    pytest.param("10-12 8 * * *", "2024-05-05 08:11:00", 3, ["2024-05-05 08:12", "2024-05-06 08:10", "2024-05-06 08:11"], id="minute_range"),
    pytest.param("*/20 * * * *", "2024-05-05 10:41:00", 4, ["2024-05-05 11:00", "2024-05-05 11:20", "2024-05-05 11:40", "2024-05-05 12:00"], id="minute_step_star"),
    pytest.param("5-50/15 * * * *", "2024-05-05 10:00:00", 5, ["2024-05-05 10:05", "2024-05-05 10:20", "2024-05-05 10:35", "2024-05-05 10:50", "2024-05-05 11:05"], id="minute_range_step"),
    pytest.param("0 */6 * * *", "2024-05-05 07:00:00", 4, ["2024-05-05 12:00", "2024-05-05 18:00", "2024-05-06 00:00", "2024-05-06 06:00"], id="hour_step"),
    pytest.param("0 1-5/2,22 * * *", "2024-05-05 00:00:00", 5, ["2024-05-05 01:00", "2024-05-05 03:00", "2024-05-05 05:00", "2024-05-05 22:00", "2024-05-06 01:00"], id="hour_range_step_list"),
    pytest.param("0 0 1 * *", "2024-01-31 23:59:00", 3, ["2024-02-01 00:00", "2024-03-01 00:00", "2024-04-01 00:00"], id="month_end_rollover"),
    pytest.param("0 12 31 * *", "2024-01-31 13:00:00", 3, ["2024-03-31 12:00", "2024-05-31 12:00", "2024-07-31 12:00"], id="dom_31_skips_short_months"),
    pytest.param("0 0 29 2 *", "2024-03-01 00:00:00", 3, ["2028-02-29 00:00", "2032-02-29 00:00", "2036-02-29 00:00"], id="leap_day"),
    pytest.param("59 23 31 12 *", "2024-06-01 00:00:00", 2, ["2024-12-31 23:59", "2025-12-31 23:59"], id="year_rollover"),
    pytest.param("0 0 1 JAN,jul *", "2024-02-01 00:00:00", 3, ["2024-07-01 00:00", "2025-01-01 00:00", "2025-07-01 00:00"], id="month_names"),
    pytest.param("0 0 15 mar-May *", "2024-04-20 00:00:00", 3, ["2024-05-15 00:00", "2025-03-15 00:00", "2025-04-15 00:00"], id="month_name_range"),
    pytest.param("0 0 1 */4 *", "2024-02-01 00:00:00", 3, ["2024-05-01 00:00", "2024-09-01 00:00", "2025-01-01 00:00"], id="month_step"),
    pytest.param("0 9 * * MON-FRI", "2024-05-03 10:00:00", 4, ["2024-05-06 09:00", "2024-05-07 09:00", "2024-05-08 09:00", "2024-05-09 09:00"], id="weekday_names"),
    pytest.param("30 8 * * sat,sun", "2024-05-01 00:00:00", 3, ["2024-05-04 08:30", "2024-05-05 08:30", "2024-05-11 08:30"], id="weekday_lowercase_list"),
    pytest.param("0 0 * * 0", "2024-05-01 00:00:00", 2, ["2024-05-05 00:00", "2024-05-12 00:00"], id="sunday_as_zero"),
    pytest.param("0 0 * * 7", "2024-05-01 00:00:00", 2, ["2024-05-05 00:00", "2024-05-12 00:00"], id="sunday_as_seven"),
    pytest.param("0 0 * * 5-7", "2024-05-01 00:00:00", 4, ["2024-05-03 00:00", "2024-05-04 00:00", "2024-05-05 00:00", "2024-05-10 00:00"], id="weekday_range_to_seven"),
    pytest.param("0 0 * * 1-5/2", "2024-05-01 00:00:00", 4, ["2024-05-03 00:00", "2024-05-06 00:00", "2024-05-08 00:00", "2024-05-10 00:00"], id="weekday_step"),
    pytest.param("0 0 13 * FRI", "2024-09-01 00:00:00", 8, ["2024-09-06 00:00", "2024-09-13 00:00", "2024-09-20 00:00", "2024-09-27 00:00", "2024-10-04 00:00", "2024-10-11 00:00", "2024-10-13 00:00", "2024-10-18 00:00"], id="dom_dow_or_rule"),
    pytest.param("30 6 1,15 * 1", "2024-07-01 07:00:00", 5, ["2024-07-08 06:30", "2024-07-15 06:30", "2024-07-22 06:30", "2024-07-29 06:30", "2024-08-01 06:30"], id="dom_dow_or_rule_numbers"),
    pytest.param("0 0 * * 1", "2024-07-01 00:00:00", 2, ["2024-07-08 00:00", "2024-07-15 00:00"], id="dom_star_means_and"),
    pytest.param("0 0 10 * *", "2024-07-01 00:00:00", 2, ["2024-07-10 00:00", "2024-08-10 00:00"], id="dow_star_means_and"),
    pytest.param("0 0 */2 * 1", "2024-07-01 00:00:00", 4, ["2024-07-15 00:00", "2024-07-29 00:00", "2024-08-05 00:00", "2024-08-19 00:00"], id="dom_star_step_counts_as_star"),
    pytest.param("0 0 13 * */3", "2024-07-01 00:00:00", 4, ["2024-07-13 00:00", "2024-10-13 00:00", "2024-11-13 00:00", "2025-04-13 00:00"], id="dow_star_step_counts_as_star"),
    pytest.param("0 0 1 2 MON", "2024-01-01 00:00:00", 6, ["2024-02-01 00:00", "2024-02-05 00:00", "2024-02-12 00:00", "2024-02-19 00:00", "2024-02-26 00:00", "2025-02-01 00:00"], id="or_rule_with_month"),
    pytest.param("@yearly", "2024-06-01 00:00:00", 2, ["2025-01-01 00:00", "2026-01-01 00:00"], id="macro_yearly"),
    pytest.param("@annually", "2024-01-01 00:00:00", 2, ["2025-01-01 00:00", "2026-01-01 00:00"], id="macro_annually"),
    pytest.param("@monthly", "2024-12-15 00:00:00", 2, ["2025-01-01 00:00", "2025-02-01 00:00"], id="macro_monthly"),
    pytest.param("@weekly", "2024-05-01 00:00:00", 2, ["2024-05-05 00:00", "2024-05-12 00:00"], id="macro_weekly"),
    pytest.param("@daily", "2024-05-01 00:00:00", 2, ["2024-05-02 00:00", "2024-05-03 00:00"], id="macro_daily"),
    pytest.param("@midnight", "2024-05-01 23:59:00", 2, ["2024-05-02 00:00", "2024-05-03 00:00"], id="macro_midnight"),
    pytest.param("@hourly", "2024-05-01 10:00:00", 3, ["2024-05-01 11:00", "2024-05-01 12:00", "2024-05-01 13:00"], id="macro_hourly"),
    pytest.param("  0   12\t* *  *  ", "2024-05-01 00:00:00", 2, ["2024-05-01 12:00", "2024-05-02 12:00"], id="extra_whitespace"),
    pytest.param("* * * * *", "2024-05-01 00:00:00", 0, [], id="zero_runs"),
    pytest.param("0 0 31 4,6 FRI", "2024-03-01 00:00:00", 3, ["2024-04-05 00:00", "2024-04-12 00:00", "2024-04-19 00:00"], id="or_rule_rare_days"),
    pytest.param("0 0 29 2 1", "2024-02-26 00:00:00", 3, ["2024-02-29 00:00", "2025-02-03 00:00", "2025-02-10 00:00"], id="feb_29_on_monday_or"),
    pytest.param("0 0 29 2 *", "2025-01-01 00:00:00", 2, ["2028-02-29 00:00", "2032-02-29 00:00"], id="leap_day_from_non_leap_year"),
])
def test_next_runs(next_runs, expr, start, n, expected):
    assert list(next_runs(expr, _dt(start), n)) == [_dt(e) for e in expected]


@pytest.mark.parametrize("expr", [
    "* * * *",
    "* * * * * *",
    "60 * * * *",
    "* 24 * * *",
    "* * 0 * *",
    "* * 32 * *",
    "* * * 13 *",
    "* * * * 8",
    "*/0 * * * *",
    "5-1 * * * *",
    "* * * FOO *",
    "@reboot",
    "a b c d e",
    "1,,2 * * * *",
    "",
])
def test_invalid_expression_raises_value_error(next_runs, expr):
    with pytest.raises(ValueError):
        next_runs(expr, datetime(2024, 1, 1), 1)
