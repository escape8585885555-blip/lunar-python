"""1972–2099. TT is kept separately from the civil time conversion."""
from bisect import bisect_right
from datetime import datetime, timedelta, timezone
from functools import lru_cache
from typing import NamedTuple

from .angles import solar_tt, moon_tt

_EPOCH = datetime(2000, 1, 1, 12)
_UTC8 = timezone(timedelta(hours=8))
_TERMS = "春分 清明 谷雨 立夏 小满 芒种 夏至 小暑 大暑 立秋 处暑 白露 秋分 寒露 霜降 立冬 小雪 大雪 冬至 小寒 大寒 立春 雨水 惊蛰".split()

# UTC effective date, TAI-UTC (seconds). USNO tai-utc.dat, post-1971 rows.
# Use the last announced value until the next IERS Bulletin C requires an update.
_STEPS = (
    ("1972-01-01", 10),
    ("1972-07-01", 11),
    ("1973-01-01", 12),
    ("1974-01-01", 13),
    ("1975-01-01", 14),
    ("1976-01-01", 15),
    ("1977-01-01", 16),
    ("1978-01-01", 17),
    ("1979-01-01", 18),
    ("1980-01-01", 19),
    ("1981-07-01", 20),
    ("1982-07-01", 21),
    ("1983-07-01", 22),
    ("1985-07-01", 23),
    ("1988-01-01", 24),
    ("1990-01-01", 25),
    ("1991-01-01", 26),
    ("1992-07-01", 27),
    ("1993-07-01", 28),
    ("1994-07-01", 29),
    ("1996-01-01", 30),
    ("1997-07-01", 31),
    ("1999-01-01", 32),
    ("2006-01-01", 33),
    ("2009-01-01", 34),
    ("2012-07-01", 35),
    ("2015-07-01", 36),
    ("2017-01-01", 37),
)
_TT_STEPS = tuple(datetime.fromisoformat(day) + timedelta(seconds=offset + 32, microseconds=184000)
                  for day, offset in _STEPS)


def _to_beijing(tt):
    """Use TT transition instants. datetime cannot represent 23:59:60."""
    j = bisect_right(_TT_STEPS, tt)
    if not j:
        raise ValueError("before the supported UTC era")
    if j < len(_STEPS):
        jump = _STEPS[j][1] - _STEPS[j-1][1]
        if jump > 0 and tt >= _TT_STEPS[j] - timedelta(seconds=jump):
            raise ValueError("event inside an inserted leap second")
    civil = tt + timedelta(hours=8, seconds=-_STEPS[j-1][1]-32, microseconds=-184000)
    return civil.replace(tzinfo=_UTC8)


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
    return Event(name, k, tt, _to_beijing(tt))


@lru_cache(maxsize=128)
def _year(year):
    first = 24 * (year - 2000) + 19
    # The Sun reaches 285 degrees at the first solar term in January.
    terms = [_event(_TERMS[k % 24], k, solar_tt(k)) for k in range(first, first + 24)]
    if any(e.beijing.year != year for e in terms):
        raise ArithmeticError("unexpected solar term outside the requested year")
    # The mean synodic month is used only for a search bracket.
    start = (datetime(year, 1, 1) - _EPOCH).days
    lower = int((start - 5.26) // 29.53058886) - 1
    for k in range(max(lower, -346), min(lower + 17, 1237)):
        moon = _event("朔", k, moon_tt(k))
        if moon.beijing.year == year:
            terms.append(moon)
    if len(terms) not in (36, 37):
        raise ArithmeticError("unexpected number of lunations")
    return tuple(sorted(terms, key=lambda e: e.tt))


def events(year):
    """Immutable events in civil year order. The input must be in 1972..2099."""
    if type(year) is not int or not 1972 <= year <= 2099:
        raise ValueError("year must be an integer in 1972..2099")
    return _year(year)
