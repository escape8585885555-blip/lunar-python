"""Future events only. Time policy is an explicit scenario, not a prediction."""

from datetime import datetime, timedelta, timezone
from functools import lru_cache
from typing import NamedTuple
from .angles import solar_tt, moon_tt

_EPOCH = datetime(2000, 1, 1, 12)
_UTC8 = timezone(timedelta(hours=8))
_TERMS = "春分 清明 谷雨 立夏 小满 芒种 夏至 小暑 大暑 立秋 处暑 白露 秋分 寒露 霜降 立冬 小雪 大雪 冬至 小寒 大寒 立春 雨水 惊蛰".split()
# TT(TAI) minus UTC = 32.184 + 37 s. Freeze the present offset for comparisons.
_OFFSET = timedelta(hours=8, seconds=-69, microseconds=-184000)


def round_time(value, unit):
    """Round the original timestamp once. Never infer the event date from its display."""
    if unit not in ("second", "minute"):
        raise ValueError("unit must be second or minute")
    if unit == "minute":
        return (value + timedelta(seconds=30)).replace(second=0, microsecond=0)
    return (value + timedelta(microseconds=500000)).replace(microsecond=0)


class Event(NamedTuple):
    name: str
    index: int
    tt: datetime  # naive TT calendar reading, not a UTC datetime
    beijing: datetime

    def rounded(self, unit):
        return round_time(self.beijing, unit)


def _event(name, k, days):
    tt = _EPOCH + timedelta(days=days)
    return Event(name, k, tt, (tt + _OFFSET).replace(tzinfo=_UTC8))


@lru_cache(maxsize=1001)
def _year(year):
    first = 24 * (year - 2000) + 19
    # The Sun reaches 285 degrees at the first solar term in January.
    terms = [_event(_TERMS[k % 24], k, solar_tt(k)) for k in range(first, first + 24)]
    if any(e.beijing.year != year for e in terms):
        raise ArithmeticError("unexpected solar term outside the requested year")
    # The mean synodic month is used only for a search bracket.
    start = (datetime(year, 1, 1) - _EPOCH).days
    lower = int((start - 5.26) // 29.53058886) - 1
    for k in range(max(lower, 334), min(lower + 17, 12715)):
        moon = _event("朔", k, moon_tt(k))
        if moon.beijing.year == year:
            terms.append(moon)
    if len(terms) not in (36, 37):
        raise ArithmeticError("unexpected number of lunations")
    return tuple(sorted(terms, key=lambda e: e.tt))


def events(year):
    """Immutable events in civil year order. The input must be in 2027..3027."""
    if type(year) is not int or not 2027 <= year <= 3027:
        raise ValueError("year must be an integer in 2027..3027")
    return _year(year)
