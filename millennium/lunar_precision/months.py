"""Months bracketed by two winter solstices. Compare civil dates before rounding."""

from datetime import date, timedelta
from bisect import bisect_right
from functools import lru_cache
from typing import NamedTuple
from .events import events


class Month(NamedTuple):
    year: int
    month: int  # negative denotes an intercalary month
    first: date
    length: int


@lru_cache(maxsize=127)
def _span(year):
    es = events(year) + events(year + 1)
    starts = [e.beijing.date() for e in es if e.name == "朔"]

    def which(day):
        return bisect_right(starts, day) - 1

    a, b = [which(e.beijing.date()) for e in es if e.name == "冬至"]
    if b - a not in (12, 13):
        raise ArithmeticError("invalid solstice interval")
    major = {which(e.beijing.date()) for e in es if e.name != "朔" and e.index % 2 == 0}
    leap = None
    if b - a == 13:
        leap = next(i for i in range(a + 1, b) if i not in major)
    result = []
    number = 11
    y = year
    for idx in range(a, b):
        if idx != a and idx != leap:
            number = number % 12 + 1
            if number == 1:
                y += 1
        length = (starts[idx + 1] - starts[idx]).days
        if length not in (29, 30):
            raise ArithmeticError("invalid month length")
        result.append(Month(y, -number if idx == leap else number, starts[idx], length))
    return tuple(result)


def months(solstice_year):
    """Return months from the month containing winter solstice up to the next such month."""
    if type(solstice_year) is not int or not 2027 <= solstice_year <= 3026:
        raise ValueError("solstice_year must be 2027..3026")
    return _span(solstice_year)


def lunar_date(day):
    """Return (lunar year, signed month, day) for a UTC+08 calendar date."""
    if type(day) is not date:
        raise TypeError("pass a Beijing calendar date")
    for y in (day.year - 1, day.year):
        if 2027 <= y <= 3026:
            for m in _span(y):
                d = (day - m.first).days
                if 0 <= d < m.length:
                    return m.year, m.month, d + 1
    raise ValueError("date outside the complete solstice intervals")


def solar_date(year, month, day):
    """Convert the signed lunar month convention back to a UTC+08 date."""
    if any(type(i) is not int for i in (year, month, day)):
        raise TypeError("integer year, month and day required")
    for y in (year - 1, year):
        if 2027 <= y <= 3026:
            for m in _span(y):
                if (year, month) == (m.year, m.month) and 1 <= day <= m.length:
                    return m.first + timedelta(days=day - 1)
    raise ValueError("invalid or unsupported lunar date")
