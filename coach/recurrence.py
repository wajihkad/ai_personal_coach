from __future__ import annotations

# When a routine happens, written as an RRULE: the standard of calendar apps
# (iCalendar, RFC 5545). For example FREQ=WEEKLY;BYDAY=MO,WE.
from datetime import date, datetime, time

from dateutil.rrule import rrulestr

# Our tasks have a day but no time, so the rules about hours are refused.
_FREQUENCIES = {"DAILY", "WEEKLY", "MONTHLY", "YEARLY"}
_PARTS = {
    "FREQ",
    "INTERVAL",
    "COUNT",
    "UNTIL",
    "WKST",
    "BYDAY",
    "BYMONTHDAY",
    "BYYEARDAY",
    "BYWEEKNO",
    "BYMONTH",
    "BYSETPOS",
}


def check_rrule(rrule: str) -> str:
    """Give the rule back in capitals. Raises ValueError if we cannot use it."""
    rrule = rrule.strip().upper()
    parts = dict(part.partition("=")[::2] for part in rrule.split(";"))
    if unknown := parts.keys() - _PARTS:
        raise ValueError(f"not allowed in a rule: {', '.join(sorted(unknown))}")
    if parts.get("FREQ") not in _FREQUENCIES:
        raise ValueError("FREQ must be DAILY, WEEKLY, MONTHLY or YEARLY")
    if int(parts.get("INTERVAL", "1")) < 1:  # with 0, dateutil never stops
        raise ValueError("INTERVAL must be 1 or more")
    rrulestr(rrule, dtstart=datetime(2026, 1, 1))  # raises ValueError if it is wrong
    return rrule


def happens_on(rrule: str, starts_on: date, day: date) -> bool:
    midnight = time()
    rule = rrulestr(rrule, dtstart=datetime.combine(starts_on, midnight))
    return datetime.combine(day, midnight) in rule
