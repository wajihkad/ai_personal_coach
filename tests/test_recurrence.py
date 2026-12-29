from __future__ import annotations

from datetime import date, timedelta

import pytest

from coach.recurrence import check_rrule, happens_on

MONDAY = date(2026, 12, 28)


@pytest.mark.parametrize(
    ("rrule", "expected"),
    [
        ("FREQ=DAILY;COUNT=2", ["12-28", "12-29"]),
        ("FREQ=DAILY;UNTIL=20261230", ["12-28", "12-29", "12-30"]),
        ("FREQ=WEEKLY;BYDAY=MO,WE;COUNT=3", ["12-28", "12-30", "01-04"]),
        ("FREQ=WEEKLY;INTERVAL=2;BYDAY=MO", ["12-28", "01-11", "01-25"]),
        ("FREQ=MONTHLY;BYMONTHDAY=1", ["01-01"]),
        ("FREQ=MONTHLY;BYDAY=-1FR", ["01-29"]),  # the last Friday
    ],
)
def test_happens_on(rrule, expected):
    assert check_rrule(rrule) == rrule
    # From 10 days before the start: nothing happens before it.
    days = [MONDAY + timedelta(days=n) for n in range(-10, 35)]
    happens = [f"{day:%m-%d}" for day in days if happens_on(rrule, MONDAY, day)]
    assert happens == expected


@pytest.mark.parametrize(
    "rrule",
    [
        "",
        "hello",
        "BYDAY=MO",
        "FREQ=HOURLY",
        "FREQ=DAILY;BYHOUR=9",
        "FREQ=DAILY;INTERVAL=0",
        "FREQ=DAILY;INTERVAL=x",
        "FREQ=WEEKLY;BYDAY=XX",
        "FREQ=DAILY\nEXDATE:20261229T000000",
    ],
)
def test_check_rrule_refuses_what_we_cannot_use(rrule):
    with pytest.raises(ValueError):
        check_rrule(rrule)
